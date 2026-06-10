"""
All 4 API route handlers under the /jobs prefix.
"""
import uuid
from decimal import Decimal
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.models import Job, JobSummary, Transaction
from app.schemas.schemas import (
    AnomalyOut,
    JobListItem,
    JobResultsResponse,
    JobStatusResponse,
    MerchantTotal,
    StatusSummary,
    SummaryOut,
    TransactionOut,
    UploadResponse,
)

router = APIRouter(prefix="/jobs", tags=["jobs"])


# ---------------------------------------------------------------------------
# 1. POST /jobs/upload
# ---------------------------------------------------------------------------
@router.post("/upload", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_csv(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    # Validate MIME type and extension
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted.")
    if file.content_type not in ("text/csv", "application/csv", "application/octet-stream", "text/plain"):
        # Be permissive — some clients send application/octet-stream
        # We already checked extension above; we allow all MIME types with .csv extension
        pass

    # Read content and check it's non-empty
    contents = await file.read()
    if not contents:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    # Create job record
    job_id = uuid.uuid4()
    temp_path = f"/tmp/{job_id}.csv"

    # Save file temporarily (inside the container)
    with open(temp_path, "wb") as f:
        f.write(contents)

    job = Job(
        id=job_id,
        filename=file.filename,
        status="pending",
    )
    db.add(job)
    await db.commit()

    # Enqueue Celery task (import here to avoid circular at module load)
    from app.worker.tasks import process_csv_job

    process_csv_job.delay(str(job_id), temp_path)

    return UploadResponse(
        job_id=job_id,
        status="pending",
        message="Job created and queued for processing.",
    )


# ---------------------------------------------------------------------------
# 2. GET /jobs/{job_id}/status
# ---------------------------------------------------------------------------
@router.get("/{job_id}/status", response_model=JobStatusResponse)
async def get_job_status(job_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Job).options(selectinload(Job.summary)).where(Job.id == job_id)
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    summary = None
    if job.status == "completed" and job.summary:
        summary = StatusSummary(
            row_count_raw=job.row_count_raw,
            row_count_clean=job.row_count_clean,
            anomaly_count=job.summary.anomaly_count,
            risk_level=job.summary.risk_level,
            narrative=job.summary.narrative,
        )

    return JobStatusResponse(
        job_id=job.id,
        status=job.status,
        created_at=job.created_at,
        completed_at=job.completed_at,
        summary=summary,
    )


# ---------------------------------------------------------------------------
# 3. GET /jobs/{job_id}/results
# ---------------------------------------------------------------------------
@router.get("/{job_id}/results", response_model=JobResultsResponse)
async def get_job_results(job_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Job)
        .options(selectinload(Job.transactions), selectinload(Job.summary))
        .where(Job.id == job_id)
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    if job.status != "completed":
        raise HTTPException(status_code=400, detail="Job not yet completed.")

    txns = job.transactions
    anomalies = [
        AnomalyOut(
            txn_id=t.txn_id,
            merchant=t.merchant,
            amount=t.amount,
            currency=t.currency,
            anomaly_reason=t.anomaly_reason,
        )
        for t in txns
        if t.is_anomaly
    ]

    # Build category_spend dict
    category_spend: Dict[str, Decimal] = {}
    for t in txns:
        if t.amount is not None and t.currency == "INR":
            cat = t.category or "Uncategorised"
            category_spend[cat] = category_spend.get(cat, Decimal("0")) + t.amount

    # Build summary
    s = job.summary
    summary = SummaryOut(
        total_spend_inr=s.total_spend_inr if s else None,
        total_spend_usd=s.total_spend_usd if s else None,
        top_merchants=(
            [MerchantTotal(merchant=m["merchant"], total=Decimal(str(m["total"]))) for m in s.top_merchants]
            if s and s.top_merchants
            else []
        ),
        anomaly_count=s.anomaly_count if s else 0,
        narrative=s.narrative if s else None,
        risk_level=s.risk_level if s else None,
    )

    return JobResultsResponse(
        job_id=job.id,
        status=job.status,
        row_count_raw=job.row_count_raw,
        row_count_clean=job.row_count_clean,
        transactions=[TransactionOut.model_validate(t) for t in txns],
        anomalies=anomalies,
        category_spend=category_spend,
        summary=summary,
    )


# ---------------------------------------------------------------------------
# 4. GET /jobs
# ---------------------------------------------------------------------------
@router.get("", response_model=List[JobListItem])
async def list_jobs(
    status: Optional[str] = Query(default=None, description="Filter by job status"),
    db: AsyncSession = Depends(get_db),
):
    query = select(Job).order_by(Job.created_at.desc())
    if status:
        query = query.where(Job.status == status)
    result = await db.execute(query)
    jobs = result.scalars().all()

    return [
        JobListItem(
            job_id=j.id,
            filename=j.filename,
            status=j.status,
            row_count_raw=j.row_count_raw,
            created_at=j.created_at,
        )
        for j in jobs
    ]
