"""
Pydantic schemas for all API request/response models.
"""
import uuid
from datetime import date as PyDate
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict


# ---------------------------------------------------------------------------
# Job Upload
# ---------------------------------------------------------------------------
class UploadResponse(BaseModel):
    job_id: uuid.UUID
    status: str
    message: str


# ---------------------------------------------------------------------------
# Job Status
# ---------------------------------------------------------------------------
class StatusSummary(BaseModel):
    row_count_raw: Optional[int] = None
    row_count_clean: Optional[int] = None
    anomaly_count: Optional[int] = None
    risk_level: Optional[str] = None
    narrative: Optional[str] = None


class JobStatusResponse(BaseModel):
    job_id: uuid.UUID
    status: str
    created_at: datetime
    completed_at: Optional[datetime] = None
    summary: Optional[StatusSummary] = None

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Job List
# ---------------------------------------------------------------------------
class JobListItem(BaseModel):
    job_id: uuid.UUID
    filename: str
    status: str
    row_count_raw: Optional[int] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Results
# ---------------------------------------------------------------------------
class TransactionOut(BaseModel):
    txn_id: Optional[str] = None
    date: Optional[PyDate] = None
    merchant: Optional[str] = None
    amount: Optional[Decimal] = None
    currency: Optional[str] = None
    status: Optional[str] = None
    category: Optional[str] = None
    account_id: Optional[str] = None
    is_anomaly: bool
    anomaly_reason: Optional[str] = None
    llm_category: Optional[str] = None
    llm_failed: bool

    model_config = ConfigDict(from_attributes=True)


class AnomalyOut(BaseModel):
    txn_id: Optional[str] = None
    merchant: Optional[str] = None
    amount: Optional[Decimal] = None
    currency: Optional[str] = None
    anomaly_reason: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class MerchantTotal(BaseModel):
    merchant: str
    total: Decimal


class SummaryOut(BaseModel):
    total_spend_inr: Optional[Decimal] = None
    total_spend_usd: Optional[Decimal] = None
    top_merchants: Optional[List[MerchantTotal]] = None
    anomaly_count: int = 0
    narrative: Optional[str] = None
    risk_level: Optional[str] = None


class JobResultsResponse(BaseModel):
    job_id: uuid.UUID
    status: str
    row_count_raw: Optional[int] = None
    row_count_clean: Optional[int] = None
    transactions: List[TransactionOut]
    anomalies: List[AnomalyOut]
    category_spend: Dict[str, Decimal]
    summary: SummaryOut

    model_config = ConfigDict(from_attributes=True)
