"""
Data cleaning service for CSV transaction files.

Handles all known dirty patterns found in transactions.csv:
  - 3 date formats: DD-MM-YYYY, YYYY/MM/DD, YYYY-MM-DD
  - Dollar-prefixed amounts: $11325.79
  - Lowercase currency/status: inr → INR, success → SUCCESS
  - Blank category → 'Uncategorised'
  - Blank txn_id → null
  - Exact duplicate rows
  - Duplicate txn_id (non-null, appears more than once) → anomaly flag
"""
import logging
import re
from typing import Tuple

import pandas as pd

logger = logging.getLogger(__name__)


def _parse_date(value: str) -> pd.Timestamp | None:
    """
    Try to parse a date string using the three known formats.
    Returns a pd.Timestamp or pd.NaT.
    """
    if pd.isna(value) or str(value).strip() == "":
        return pd.NaT

    s = str(value).strip()

    # Format 1: DD-MM-YYYY  (e.g. 04-09-2024)
    try:
        return pd.to_datetime(s, format="%d-%m-%Y")
    except (ValueError, TypeError):
        pass

    # Format 2: YYYY/MM/DD  (e.g. 2024/02/05)  — also handles leap year 2024/02/29
    try:
        return pd.to_datetime(s, format="%Y/%m/%d")
    except (ValueError, TypeError):
        pass

    # Format 3: YYYY-MM-DD  (e.g. 2024-07-15)
    try:
        return pd.to_datetime(s, format="%Y-%m-%d")
    except (ValueError, TypeError):
        pass

    logger.warning("Could not parse date: %r", s)
    return pd.NaT


def _clean_amount(value) -> float | None:
    """Strip currency symbols and cast to float; return None on failure."""
    if pd.isna(value):
        return None
    s = str(value).strip()
    # Remove any leading non-numeric characters (e.g. $)
    s = re.sub(r"^[^\d\-\.]+", "", s)
    try:
        return float(s)
    except (ValueError, TypeError):
        logger.warning("Could not parse amount: %r", value)
        return None


def clean_csv(file_path: str) -> Tuple[pd.DataFrame, int, int]:
    """
    Load and clean the CSV.

    Returns:
        (cleaned_df, row_count_raw, row_count_clean)

    The returned DataFrame has columns:
        txn_id, date, merchant, amount, currency, status, category,
        account_id, notes, is_anomaly, anomaly_reason
    """
    df = pd.read_csv(file_path, dtype=str, keep_default_na=False)
    row_count_raw = len(df)

    logger.info("Loaded %d raw rows from %s", row_count_raw, file_path)

    # -----------------------------------------------------------------------
    # a) Date normalisation
    # -----------------------------------------------------------------------
    df["date"] = df["date"].apply(_parse_date)

    # -----------------------------------------------------------------------
    # b) Amount cleaning
    # -----------------------------------------------------------------------
    df["amount"] = df["amount"].apply(_clean_amount)

    # -----------------------------------------------------------------------
    # c) Currency normalisation
    # -----------------------------------------------------------------------
    df["currency"] = df["currency"].apply(
        lambda x: x.strip().upper() if isinstance(x, str) and x.strip() != "" else None
    )

    # -----------------------------------------------------------------------
    # d) Status normalisation
    # -----------------------------------------------------------------------
    df["status"] = df["status"].apply(
        lambda x: x.strip().upper() if isinstance(x, str) and x.strip() != "" else None
    )

    # -----------------------------------------------------------------------
    # e) Category fill
    # -----------------------------------------------------------------------
    df["category"] = df["category"].apply(
        lambda x: x.strip() if isinstance(x, str) and x.strip() != "" else "Uncategorised"
    )

    # -----------------------------------------------------------------------
    # f) txn_id fill — blank → None
    # -----------------------------------------------------------------------
    df["txn_id"] = df["txn_id"].apply(
        lambda x: x.strip() if isinstance(x, str) and x.strip() != "" else None
    )

    # -----------------------------------------------------------------------
    # g) Duplicate removal — exact rows
    # -----------------------------------------------------------------------
    before_dedup = len(df)
    df = df.drop_duplicates()
    after_dedup = len(df)
    logger.info("Removed %d exact duplicate rows", before_dedup - after_dedup)

    row_count_clean = len(df)

    # -----------------------------------------------------------------------
    # Initialise anomaly columns
    # -----------------------------------------------------------------------
    df["is_anomaly"] = False
    df["anomaly_reason"] = None

    # -----------------------------------------------------------------------
    # Flag duplicate txn_ids (non-null txn_id appearing more than once after dedup)
    # -----------------------------------------------------------------------
    non_null_txn = df[df["txn_id"].notna() & (df["txn_id"] != "")]
    dup_txn_ids = non_null_txn["txn_id"][non_null_txn["txn_id"].duplicated(keep=False)].unique()

    if len(dup_txn_ids) > 0:
        mask = df["txn_id"].isin(dup_txn_ids)
        df.loc[mask, "is_anomaly"] = True
        df.loc[mask, "anomaly_reason"] = df.loc[mask, "anomaly_reason"].apply(
            lambda r: "Duplicate txn_id" if not r else r + " | Duplicate txn_id"
        )
        logger.info("Flagged %d rows with duplicate txn_ids", mask.sum())

    logger.info("Clean row count: %d", row_count_clean)
    return df.reset_index(drop=True), row_count_raw, row_count_clean
