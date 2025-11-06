from langchain.tools import tool
from typing import List, Dict, Any, Optional
import sqlite3
import pandas as pd
import numpy as np
import logging
from app.config import DB_PATH
from datetime import datetime, timedelta

# Utility to load transactions - accepts db_path override
def _load_transactions(db_path: Optional[str] = None) -> pd.DataFrame:
    db = db_path or DB_PATH
    conn = sqlite3.connect(db)
    try:
        df = pd.read_sql_query("SELECT * FROM transactions;", conn, parse_dates=["date"])
        return df
    except Exception as e:
        logging.exception(f"Failed to load transactions: {e}")
        return pd.DataFrame()
    finally:
        conn.close()


# Rule-based detection accepts df or loads it
def rule_based_fraud(
    df: Optional[pd.DataFrame] = None,
    min_amount: float = 10000.0,
    suspicious_categories: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Rule-based fraud detector.
    Flags transactions with large outgoing amounts or belonging to suspicious categories.
    Ignores negative (inflow) transactions like salary or refunds.
    """
    suspicious_categories = suspicious_categories or []
    SAFE_INFLOW_CATEGORIES = {"salary", "refund", "reimbursement", "transfer_in"}

    if df is None:
        df = _load_transactions()

    if df.empty:
        return {"count": 0, "items": []}

    # --- Rule logic ---
    # Only consider POSITIVE (outflow) transactions for high-amount detection
    cond_high = (df["amount"] >= min_amount) & (
        ~df["category"].str.lower().isin(SAFE_INFLOW_CATEGORIES)
    )

    # Flag suspicious categories regardless of amount
    cond_cat = df["category"].isin(suspicious_categories)

    # Combine both conditions
    cond_any = cond_high | cond_cat
    flagged = df.loc[cond_any].copy()

    # --- Annotate reasons and severity ---
    def get_reasons(row):
        reasons = []
        if (row["amount"] >= min_amount) and (
            row["category"].lower() not in SAFE_INFLOW_CATEGORIES
        ):
            reasons.append("high_amount")
        if row["category"] in suspicious_categories:
            reasons.append("suspicious_category")
        return ", ".join(reasons)

    flagged["reason"] = flagged.apply(get_reasons, axis=1)
    flagged["severity"] = flagged["reason"].apply(
        lambda r: "critical" if "high_amount" in r else "medium"
    )

    return {"count": len(flagged), "items": flagged.to_dict(orient="records")}


def zscore_fraud(df: Optional[pd.DataFrame] = None, z_thresh: float = 3.0) -> Dict[str, Any]:
    if df is None:
        df = _load_transactions()

    if df.empty:
        return {"count": 0, "items": []}

    df = df.sort_values("date").copy()
    df["abs_amount"] = df["amount"].abs()

    stats = df.groupby("user_id")["abs_amount"].agg(["mean", "std"]).reset_index()
    df = df.merge(stats, on="user_id", how="left")
    df["std"] = df["std"].replace(0, 1.0)

    df["zscore"] = (df["abs_amount"] - df["mean"]) / df["std"]
    flagged = df.loc[df["zscore"].abs() >= z_thresh].copy()

    flagged["reason"] = flagged["zscore"].apply(lambda z: f"zscore>{z_thresh}" if z > 0 else f"zscore<-{z_thresh}")
    flagged["severity"] = flagged["zscore"].apply(
        lambda z: "critical" if abs(z) >= z_thresh + 1 else "medium"
    )

    return {"count": len(flagged), "items": flagged.to_dict(orient="records")}


def iqr_fraud(df: Optional[pd.DataFrame] = None, iqr_multiplier: float = 1.5) -> Dict[str, Any]:
    if df is None:
        df = _load_transactions()

    if df.empty:
        return {"count": 0, "items": []}

    df["abs_amount"] = df["amount"].abs()
    flagged_records = []

    for user_id, group in df.groupby("user_id"):
        if len(group) < 5:
            continue

        q1, q3 = group["abs_amount"].quantile([0.25, 0.75])
        iqr = q3 - q1
        lower, upper = q1 - iqr_multiplier * iqr, q3 + iqr_multiplier * iqr

        anomalies = group[(group["abs_amount"] < lower) | (group["abs_amount"] > upper)].copy()
        anomalies["reason"] = f"IQR outlier (>{iqr_multiplier}×IQR)"
        anomalies["severity"] = np.where(anomalies["abs_amount"] > upper, "critical", "medium")

        flagged_records.extend(anomalies.to_dict(orient="records"))

    return {"count": len(flagged_records), "items": flagged_records}


@tool
def combined_fraud_detector(
    min_amount: Optional[float] = 10000.0,
    suspicious_categories: Optional[List[str]] = None,
    z_thresh: Optional[float] = 3.0,
    iqr_multiplier: Optional[float] = 1.5,
    days_window: Optional[int] = 30,
    db_path: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Run rule-based, zscore, and iqr detectors on the recent window.
    Loads transactions once and passes df into detectors.
    """
    logging.info("Running combined fraud detector...")
    db = db_path or DB_PATH
    suspicious_categories = suspicious_categories or ["gambling", "luxury", "investment"]
    df_all = _load_transactions(db)

    if df_all.empty:
        return {
            "count": 0,
            "items": [],
            "summary": {"message": "No transactions found."},
        }

    cutoff_date = datetime.now() - timedelta(days=days_window)
    df_recent = df_all[df_all["date"] >= cutoff_date].copy()

    # Run detectors passing the same df_recent
    rb = rule_based_fraud(df_recent, min_amount=min_amount, suspicious_categories=suspicious_categories)["items"]
    zs = zscore_fraud(df_recent, z_thresh=z_thresh)["items"]
    iq = iqr_fraud(df_recent, iqr_multiplier=iqr_multiplier)["items"]

    results = rb + zs + iq
    if not results:
        return {
            "count": 0,
            "items": [],
            "summary": {
                "message": f"No suspicious activity detected in the past {days_window} days.",
                "time_window_days": days_window,
            },
        }

    df = pd.DataFrame(results)
    if "transaction_id" in df.columns:
        df = df.drop_duplicates(subset=["transaction_id"], keep="first")
    elif "id" in df.columns:
        df = df.drop_duplicates(subset=["id"], keep="first")

    severity_counts = df["severity"].value_counts().to_dict() if "severity" in df else {}
    reason_counts = df["reason"].value_counts().to_dict() if "reason" in df else {}
    top_reasons = dict(sorted(reason_counts.items(), key=lambda x: x[1], reverse=True)[:3])

    top_users = (
        df.groupby("user_id").size().reset_index(name="flagged_count").sort_values("flagged_count", ascending=False).head(5).to_dict(orient="records")
    ) if "user_id" in df.columns else []

    if "category" in df.columns:
        df = df.loc[:, ~df.columns.duplicated()]
        top_categories = (
            df["category"]
            .value_counts()
            .head(5)
            .reset_index(name="count")
            .rename(columns={"index": "category"})
            .to_dict(orient="records")
        )
    else:
        top_categories = []

    human_readable_analysis = (
        f"The fraud detection system flagged {len(df)} suspicious transactions within "
        f"the last {days_window} days. Common reasons include: "
        f"{', '.join(top_reasons.keys()) if top_reasons else 'none'}. "
        f"Severity breakdown: {severity_counts}. "
        f"Top flagged users: {[u['user_id'] for u in top_users] if top_users else 'N/A'}."
    )

    summary = {
        "total_flagged_transactions": len(df),
        "time_window_days": days_window,
        "severity_distribution": severity_counts,
        "top_reasons": top_reasons,
        "top_flagged_users": top_users,
        "top_categories": top_categories,
        "human_readable_analysis": human_readable_analysis,
    }

    return {
        "count": len(df),
        "items": df.to_dict(orient="records"),
        "summary": summary,
    }
