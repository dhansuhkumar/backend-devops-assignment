"""
Anomaly detection service.

Rule 1: Statistical outlier — amount > 3x account_id median
Rule 2: Currency/merchant mismatch — USD + domestic-only merchant

Transactions may be flagged by both rules; reasons are concatenated with ' | '.
"""
import logging

import pandas as pd

logger = logging.getLogger(__name__)

# Domestic-only merchants (case-insensitive match)
DOMESTIC_ONLY_MERCHANTS = {
    "swiggy",
    "ola",
    "irctc",
    "zomato",
    "jio recharge",
    "bookmyshow",
    "hdfc atm",
    "flipkart",
    "amazon",
}


def detect_anomalies(df: pd.DataFrame) -> pd.DataFrame:
    """
    Apply anomaly detection rules to the cleaned DataFrame in-place.

    Columns modified: is_anomaly (bool), anomaly_reason (str | None)

    Returns the modified DataFrame.
    """
    df = df.copy()

    # Ensure anomaly columns exist (they should from cleaner.py)
    if "is_anomaly" not in df.columns:
        df["is_anomaly"] = False
    if "anomaly_reason" not in df.columns:
        df["anomaly_reason"] = None

    # -----------------------------------------------------------------------
    # Rule 1 — Statistical outlier (3x account median)
    # -----------------------------------------------------------------------
    # Work only on rows with a non-null numeric amount and valid account_id
    has_amount = df["amount"].notna()
    has_account = df["account_id"].notna() & (df["account_id"].astype(str).str.strip() != "")

    if has_amount.any() and has_account.any():
        # Compute median per account_id
        account_medians = (
            df[has_amount & has_account]
            .groupby("account_id")["amount"]
            .median()
        )

        def _is_outlier(row):
            if not has_amount[row.name] or not has_account[row.name]:
                return False
            acc_id = str(row["account_id"]).strip()
            median = account_medians.get(acc_id)
            if median is None or median == 0:
                return False
            return float(row["amount"]) > 3 * float(median)

        outlier_mask = df.apply(_is_outlier, axis=1)
        reason_text = "Amount exceeds 3x account median"

        df.loc[outlier_mask, "is_anomaly"] = True
        df.loc[outlier_mask, "anomaly_reason"] = df.loc[outlier_mask, "anomaly_reason"].apply(
            lambda r: reason_text if (r is None or r == "" or pd.isna(r)) else r + " | " + reason_text
        )
        logger.info("Rule 1: flagged %d statistical outlier(s)", outlier_mask.sum())

    # -----------------------------------------------------------------------
    # Rule 2 — USD + domestic-only merchant
    # -----------------------------------------------------------------------
    def _is_mismatch(row):
        currency = row.get("currency")
        merchant = row.get("merchant")
        if not isinstance(currency, str) or currency.strip().upper() != "USD":
            return False
        if not isinstance(merchant, str):
            return False
        return merchant.strip().lower() in DOMESTIC_ONLY_MERCHANTS

    mismatch_mask = df.apply(_is_mismatch, axis=1)
    reason_text2 = "USD currency for domestic-only merchant"

    df.loc[mismatch_mask, "is_anomaly"] = True
    df.loc[mismatch_mask, "anomaly_reason"] = df.loc[mismatch_mask, "anomaly_reason"].apply(
        lambda r: reason_text2 if (r is None or r == "" or pd.isna(r)) else r + " | " + reason_text2
    )
    logger.info("Rule 2: flagged %d currency/merchant mismatch(es)", mismatch_mask.sum())

    return df
