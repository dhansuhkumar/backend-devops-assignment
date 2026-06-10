"""
Main Celery processing task: process_csv_job

Pipeline (in order):
  Step 0 — Mark job as processing
  Step 1 — Clean CSV (cleaner.py)
  Step 2 — Detect anomalies (anomaly.py)
  Step 3 — LLM classify uncategorised transactions (llm.py)
  Step 4 — LLM narrative summary (llm.py)
  Step 5 — Persist all results to PostgreSQL

On any unhandled exception: mark job as failed, store error_message, re-raise.

NOTE: The Celery worker runs synchronously (no asyncio event loop).
      We use SQLAlchemy *synchronous* sessions inside the task via psycopg2.
      The synchronous DSN is derived from the async DSN by replacing the driver.
"""
import logging
import os
import uuid
from datetime import datetime, timezone
from decimal import Decimal

import pandas as pd

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings
from app.services.anomaly import detect_anomalies
from app.services.cleaner import clean_csv
from app.services.llm import classify_transactions, generate_summary
from app.worker.celery_app import celery_app

logger = logging.getLogger(__name__)


def _is_null(val) -> bool:
    """Return True if val is None, NaN, NaT, or pandas NA."""
    if val is None:
        return True
    try:
        return bool(pd.isna(val))
    except (TypeError, ValueError):
        return False


# ---------------------------------------------------------------------------
# Synchronous SQLAlchemy engine for the Celery worker
# Replace asyncpg driver with psycopg2
# ---------------------------------------------------------------------------
_SYNC_DB_URL = settings.DATABASE_URL
if "://" in _SYNC_DB_URL:
    scheme, rest = _SYNC_DB_URL.split("://", 1)
    if scheme in ("postgres", "postgresql", "postgresql+asyncpg", "postgresql+psycopg2"):
        _SYNC_DB_URL = f"postgresql+psycopg2://{rest}"

_sync_engine = create_engine(_SYNC_DB_URL, pool_pre_ping=True)
SyncSession = sessionmaker(bind=_sync_engine, autocommit=False, autoflush=False)



def _get_session() -> Session:
    return SyncSession()


# ---------------------------------------------------------------------------
# Helper: update job status
# ---------------------------------------------------------------------------
def _update_job(session: Session, job_id: str, **kwargs):
    from app.models.models import Job

    job = session.get(Job, uuid.UUID(job_id))
    if job:
        for k, v in kwargs.items():
            setattr(job, k, v)
        session.commit()


# ---------------------------------------------------------------------------
# Task
# ---------------------------------------------------------------------------
@celery_app.task(name="process_csv_job", bind=True, max_retries=0)
def process_csv_job(self, job_id: str, file_path: str):
    """
    End-to-end processing pipeline for a single CSV upload.
    """
    from app.models.models import Job, JobSummary, Transaction

    session = _get_session()

    try:
        # -------------------------------------------------------------------
        # Step 0 — Mark as processing
        # -------------------------------------------------------------------
        logger.info("[%s] Step 0: marking job as processing", job_id)
        _update_job(session, job_id, status="processing")

        # -------------------------------------------------------------------
        # Step 1 — Data Cleaning
        # -------------------------------------------------------------------
        logger.info("[%s] Step 1: cleaning CSV at %s", job_id, file_path)
        df, row_count_raw, row_count_clean = clean_csv(file_path)
        _update_job(
            session,
            job_id,
            row_count_raw=row_count_raw,
            row_count_clean=row_count_clean,
        )

        # -------------------------------------------------------------------
        # Step 2 — Anomaly Detection
        # -------------------------------------------------------------------
        logger.info("[%s] Step 2: detecting anomalies", job_id)
        df = detect_anomalies(df)

        # -------------------------------------------------------------------
        # Step 3 — LLM Classification
        # -------------------------------------------------------------------
        logger.info("[%s] Step 3: LLM classification", job_id)
        df = classify_transactions(df)

        # -------------------------------------------------------------------
        # Step 4 — LLM Narrative Summary
        # -------------------------------------------------------------------
        logger.info("[%s] Step 4: generating narrative summary", job_id)
        summary_data = generate_summary(df)

        # -------------------------------------------------------------------
        # Step 5 — Persist Results
        # -------------------------------------------------------------------
        logger.info("[%s] Step 5: persisting %d transaction(s)", job_id, len(df))

        job_uuid = uuid.UUID(job_id)

        # Bulk-insert transactions
        txn_rows = []
        for _, row in df.iterrows():
            # Resolve effective category
            effective_cat = row.get("category")
            llm_cat = row.get("llm_category")

            # Convert date — handle pandas NaT explicitly
            date_val = row.get("date")
            if _is_null(date_val):
                date_val = None
            elif hasattr(date_val, "date"):
                date_val = date_val.date()

            # Convert amount
            amount_val = row.get("amount")
            if _is_null(amount_val):
                amount_val = None
            else:
                try:
                    amount_val = Decimal(str(amount_val))
                except Exception:
                    amount_val = None

            # Safely convert anomaly_reason (may be pandas NA)
            anomaly_reason_val = row.get("anomaly_reason")
            if _is_null(anomaly_reason_val):
                anomaly_reason_val = None

            # Safely convert llm fields
            llm_cat_val = row.get("llm_category")
            if _is_null(llm_cat_val) or str(llm_cat_val) in ("nan", "None", ""):
                llm_cat_val = None

            llm_raw_val = row.get("llm_raw_response")
            if _is_null(llm_raw_val) or str(llm_raw_val) in ("nan", "None", ""):
                llm_raw_val = None

            txn = Transaction(
                id=uuid.uuid4(),
                job_id=job_uuid,
                txn_id=row.get("txn_id") or None,
                date=date_val,
                merchant=str(row["merchant"]) if row.get("merchant") and str(row.get("merchant")) not in ("nan", "None", "") else None,
                amount=amount_val,
                currency=row.get("currency") or None,
                status=row.get("status") or None,
                category=effective_cat,
                account_id=row.get("account_id") or None,
                is_anomaly=bool(row.get("is_anomaly", False)),
                anomaly_reason=anomaly_reason_val,
                llm_category=llm_cat_val,
                llm_raw_response=llm_raw_val,
                llm_failed=bool(row.get("llm_failed", False)),
            )
            txn_rows.append(txn)

        session.add_all(txn_rows)
        session.flush()

        # Insert job summary
        top_merchants = summary_data.get("top_merchants", [])
        job_summary = JobSummary(
            id=uuid.uuid4(),
            job_id=job_uuid,
            total_spend_inr=Decimal(str(summary_data.get("total_spend_inr", 0))),
            total_spend_usd=Decimal(str(summary_data.get("total_spend_usd", 0))),
            top_merchants=top_merchants,
            anomaly_count=int(summary_data.get("anomaly_count", 0)),
            narrative=summary_data.get("narrative", ""),
            risk_level=summary_data.get("risk_level", "unknown"),
        )
        session.add(job_summary)

        # Mark job as completed
        job = session.get(Job, job_uuid)
        if job:
            job.status = "completed"
            job.completed_at = datetime.now(tz=timezone.utc)

        session.commit()
        logger.info("[%s] Pipeline complete — status: completed", job_id)

    except Exception as exc:
        logger.exception("[%s] Pipeline failed: %s", job_id, exc)
        try:
            _update_job(session, job_id, status="failed", error_message=str(exc))
        except Exception:
            pass
        raise

    finally:
        session.close()
        # Clean up temp file
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
        except Exception:
            pass
