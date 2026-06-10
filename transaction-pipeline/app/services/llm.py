"""
LLM service using Google Gemini 1.5 Flash.

Provides two public functions:
  classify_transactions(df) → updated DataFrame with llm_category filled
  generate_summary(stats_dict) → dict matching job_summaries schema

Both use batched calls (up to 20 transactions per call) with tenacity retry
(3 attempts, exponential backoff: 2s, 4s, 8s).
"""
import json
import logging
import time
from typing import Any, Dict, List

import pandas as pd

from app.config import settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Gemini client setup
# ---------------------------------------------------------------------------
try:
    import google.generativeai as genai

    genai.configure(api_key=settings.GEMINI_API_KEY)
    _model = genai.GenerativeModel("gemini-2.5-flash")
    _GEMINI_AVAILABLE = True
except Exception as _init_err:
    logger.error("Could not initialise Gemini client: %s", _init_err)
    _GEMINI_AVAILABLE = False
    _model = None

VALID_CATEGORIES = {
    "Food", "Shopping", "Travel", "Transport",
    "Utilities", "Cash Withdrawal", "Entertainment", "Other",
}

MAX_RETRIES = 3
BACKOFF_BASE = 2  # seconds


# ---------------------------------------------------------------------------
# Low-level helpers
# ---------------------------------------------------------------------------

def _call_llm_with_retry(prompt: str) -> str:
    """
    Call Gemini with exponential backoff retries.
    Returns the stripped text response.
    Raises RuntimeError if all attempts fail.
    """
    last_error = None
    for attempt in range(MAX_RETRIES):
        try:
            response = _model.generate_content(prompt)
            return response.text.strip()
        except Exception as exc:
            last_error = exc
            wait = BACKOFF_BASE ** (attempt + 1)
            logger.warning(
                "Gemini call failed (attempt %d/%d): %s — retrying in %ds",
                attempt + 1, MAX_RETRIES, exc, wait,
            )
            time.sleep(wait)
    raise RuntimeError(f"All {MAX_RETRIES} LLM attempts failed: {last_error}")


def _strip_markdown(text: str) -> str:
    """Remove markdown code fences from an LLM response."""
    text = text.replace("```json", "").replace("```", "").strip()
    return text


def _parse_json_safely(raw: str) -> Any:
    """Parse JSON from LLM output, raising ValueError on failure."""
    clean = _strip_markdown(raw)
    return json.loads(clean)


# ---------------------------------------------------------------------------
# Transaction classification
# ---------------------------------------------------------------------------

CLASSIFY_PROMPT_TEMPLATE = """\
You are a financial transaction classifier. Classify each transaction into EXACTLY ONE of these categories:
Food, Shopping, Travel, Transport, Utilities, Cash Withdrawal, Entertainment, Other

Respond ONLY with a JSON array. Each item must have "txn_id" and "category". No extra text.

Transactions to classify:
{transactions_json}
"""


def classify_transactions(df: pd.DataFrame) -> pd.DataFrame:
    """
    Classify transactions where category == 'Uncategorised'.
    Uses batches of up to 20. Marks llm_failed=True for rows that could not be classified.

    Returns the updated DataFrame.
    """
    if not _GEMINI_AVAILABLE:
        logger.error("Gemini not available — skipping classification")
        df.loc[df["category"] == "Uncategorised", "llm_failed"] = True
        return df

    # Initialise LLM columns if not present
    if "llm_category" not in df.columns:
        df["llm_category"] = None
    if "llm_raw_response" not in df.columns:
        df["llm_raw_response"] = None
    if "llm_failed" not in df.columns:
        df["llm_failed"] = False

    uncategorised_mask = df["category"] == "Uncategorised"
    uncategorised_df = df[uncategorised_mask].copy()

    if uncategorised_df.empty:
        logger.info("No uncategorised transactions — skipping LLM classification")
        return df

    logger.info("Classifying %d uncategorised transactions via LLM", len(uncategorised_df))

    # Build a list of transaction dicts to classify
    # Use index as a temporary key when txn_id is null
    txn_records = []
    index_to_key: Dict[int, str] = {}

    for idx, row in uncategorised_df.iterrows():
        key = str(row["txn_id"]) if row["txn_id"] else f"__idx_{idx}__"
        index_to_key[idx] = key
        txn_records.append({
            "txn_id": key,
            "merchant": row.get("merchant", ""),
            "amount": row.get("amount"),
            "currency": row.get("currency", ""),
        })

    BATCH_SIZE = 20
    batches = [txn_records[i: i + BATCH_SIZE] for i in range(0, len(txn_records), BATCH_SIZE)]

    # Map key → category from LLM responses
    key_to_category: Dict[str, str] = {}
    key_to_raw: Dict[str, str] = {}
    failed_keys: set = set()

    for batch_idx, batch in enumerate(batches):
        prompt = CLASSIFY_PROMPT_TEMPLATE.format(
            transactions_json=json.dumps(batch, indent=2, default=str)
        )
        try:
            raw = _call_llm_with_retry(prompt)
            parsed = _parse_json_safely(raw)
            if not isinstance(parsed, list):
                raise ValueError(f"Expected list, got {type(parsed)}")
            for item in parsed:
                k = str(item.get("txn_id", ""))
                cat = str(item.get("category", "")).strip()
                if cat not in VALID_CATEGORIES:
                    cat = "Other"
                key_to_category[k] = cat
                key_to_raw[k] = raw
        except Exception as exc:
            logger.error("Batch %d classification failed: %s", batch_idx, exc)
            for item in batch:
                failed_keys.add(item["txn_id"])

    # Write back to the original DataFrame
    for idx, row in uncategorised_df.iterrows():
        key = index_to_key[idx]
        if key in failed_keys:
            df.at[idx, "llm_failed"] = True
        elif key in key_to_category:
            df.at[idx, "llm_category"] = key_to_category[key]
            df.at[idx, "llm_raw_response"] = key_to_raw.get(key)
        else:
            df.at[idx, "llm_failed"] = True

    classified = (df["llm_category"].notna() & (df["llm_category"] != "")).sum()
    logger.info("LLM classified %d transactions, %d failed", classified, df["llm_failed"].sum())
    return df


# ---------------------------------------------------------------------------
# Narrative summary generation
# ---------------------------------------------------------------------------

SUMMARY_PROMPT_TEMPLATE = """\
You are a financial analyst. Analyze these transaction statistics and generate a JSON report.
Respond ONLY with valid JSON. No markdown, no extra text.

Statistics:
- Total transactions: {n}
- Total spend INR: {total_inr}
- Total spend USD: {total_usd}
- Category breakdown: {category_json}
- Anomaly count: {anomaly_count}
- Top merchants by total spend: {top_merchants_json}

Return exactly this JSON structure:
{{
  "total_spend_inr": <number>,
  "total_spend_usd": <number>,
  "top_merchants": [{{"merchant": "...", "total": <number>}}, ...],
  "anomaly_count": <integer>,
  "narrative": "<2-3 sentence summary of spending patterns and risk>",
  "risk_level": "<low|medium|high>"
}}

Risk level logic: high if anomaly_count > 5 or any transaction > 100000 INR, medium if anomaly_count 2-5, low otherwise.
"""


def generate_summary(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Generate a narrative summary and aggregate statistics using Gemini.

    Returns a dict compatible with the job_summaries table:
      total_spend_inr, total_spend_usd, top_merchants, anomaly_count,
      narrative, risk_level
    """
    # Compute stats locally (for fallback and as prompt input)
    inr_txns = df[df["currency"] == "INR"]["amount"].dropna()
    usd_txns = df[df["currency"] == "USD"]["amount"].dropna()
    total_inr = float(inr_txns.sum()) if not inr_txns.empty else 0.0
    total_usd = float(usd_txns.sum()) if not usd_txns.empty else 0.0
    anomaly_count = int(df["is_anomaly"].sum())
    n = len(df)

    # Category breakdown (INR only for spend)
    cat_breakdown = {}
    for cat, grp in df[df["currency"] == "INR"].groupby("category"):
        cat_breakdown[str(cat)] = float(grp["amount"].dropna().sum())

    # Top merchants by total INR spend
    merchant_spend = (
        df[df["currency"] == "INR"]
        .groupby("merchant")["amount"]
        .sum()
        .dropna()
        .sort_values(ascending=False)
        .head(3)
    )
    top_merchants = [
        {"merchant": m, "total": round(float(v), 2)}
        for m, v in merchant_spend.items()
    ]

    # Fallback result in case LLM fails
    inr_mask = df["currency"] == "INR"
    any_huge = bool((df.loc[inr_mask, "amount"].dropna() > 100000).any())
    if anomaly_count > 5 or any_huge:
        fallback_risk = "high"
    elif 2 <= anomaly_count <= 5:
        fallback_risk = "medium"
    else:
        fallback_risk = "low"

    fallback = {
        "total_spend_inr": round(total_inr, 2),
        "total_spend_usd": round(total_usd, 2),
        "top_merchants": top_merchants,
        "anomaly_count": anomaly_count,
        "narrative": "Summary generation failed.",
        "risk_level": "unknown",
    }

    if not _GEMINI_AVAILABLE:
        logger.error("Gemini not available — returning fallback summary")
        fallback["risk_level"] = fallback_risk
        return fallback

    prompt = SUMMARY_PROMPT_TEMPLATE.format(
        n=n,
        total_inr=round(total_inr, 2),
        total_usd=round(total_usd, 2),
        category_json=json.dumps(cat_breakdown, indent=2),
        anomaly_count=anomaly_count,
        top_merchants_json=json.dumps(top_merchants, indent=2),
    )

    try:
        raw = _call_llm_with_retry(prompt)
        parsed = _parse_json_safely(raw)

        # Validate and sanitise
        result = {
            "total_spend_inr": float(parsed.get("total_spend_inr", total_inr)),
            "total_spend_usd": float(parsed.get("total_spend_usd", total_usd)),
            "top_merchants": parsed.get("top_merchants", top_merchants),
            "anomaly_count": int(parsed.get("anomaly_count", anomaly_count)),
            "narrative": str(parsed.get("narrative", "No narrative generated.")),
            "risk_level": str(parsed.get("risk_level", fallback_risk)).lower(),
        }

        # Sanity-check risk_level
        if result["risk_level"] not in {"low", "medium", "high"}:
            result["risk_level"] = fallback_risk

        logger.info("Summary generated successfully. Risk: %s", result["risk_level"])
        return result

    except Exception as exc:
        logger.error("Summary generation failed: %s", exc)
        fallback["risk_level"] = fallback_risk
        return fallback
