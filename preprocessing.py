"""
preprocessing.py
================
Loads, cleans, and feature-engineers both CSVs.
Returns a single merged DataFrame ready for the risk scoring model.

Run standalone to verify:
    python preprocessing.py
"""

import pandas as pd
import numpy as np
from datetime import datetime

TODAY = datetime(2026, 4, 15)

# ── Risk weight maps ──────────────────────────────────────────────────────────
TYPE_RISK_WEIGHT = {
    "admin_access":             4,
    "encryption_waiver":        4,
    "data_access_exception":    3,
    "firewall_rule_open":       3,
    "password_policy_waiver":   2,
    "network_access_exception": 2,
    "dev_environment_access":   1,
}

STATUS_RISK_WEIGHT = {
    "ACTIVE":             2,
    "RENEWAL_REQUESTED":  3,
    "PENDING_REVIEW":     3,
    "EXPIRED":            1,
    "REVOKED":            0,
}

RISK_LEVEL_MAP = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}


def load_and_clean(registry_path: str, labels_path: str) -> pd.DataFrame:
    """
    Loads, validates, cleans, merges, and feature-engineers both CSVs.
    Returns a single clean DataFrame with all features + labels.
    """
    # ── 1. Load ───────────────────────────────────────────────────────────────
    reg = pd.read_csv(registry_path)
    lbl = pd.read_csv(labels_path)
    print("\n===== DEBUG =====")
    print("Registry Path:", registry_path)
    print("Labels Path:", labels_path)

    print("\nRegistry Columns:")
    print(reg.columns.tolist())

    print("\nLabels Columns:")
    print(lbl.columns.tolist())

    print("=================\n")

    # ── 2. Basic validation ───────────────────────────────────────────────────
    assert reg.shape[0] >= 600, f"Registry rows unexpectedly low: {reg.shape[0]}"
    assert lbl.shape[0] >= 600, f"Label rows unexpectedly low: {lbl.shape[0]}"

    assert reg["exception_id"].nunique() == reg.shape[0], \
    "Duplicate exception_ids in registry"

    assert lbl["exception_id"].nunique() == lbl.shape[0], \
    "Duplicate exception_ids in labels"

    # ── 3. Column normalisation ───────────────────────────────────────────────
    reg.columns = reg.columns.str.strip().str.lower()
    lbl.columns = lbl.columns.str.strip().str.lower()

    # Strip whitespace from string cols
    str_cols_reg = ["exception_id","type","requester","approver","department",
                    "justification","related_policy","business_context","status","risk_level"]
    for c in str_cols_reg:
        reg[c] = reg[c].astype(str).str.strip()

    str_cols_lbl = ["exception_id","anomaly_type","severity","explanation"]
    for c in str_cols_lbl:
        lbl[c] = lbl[c].astype(str).str.strip()

    # ── 4. Date parsing & validation ──────────────────────────────────────────
    for col in ["start_date", "end_date", "last_review_date"]:
        reg[col] = pd.to_datetime(reg[col], errors="coerce")

    # Drop rows where critical dates are NaT (none expected, but safety net)
    before = len(reg)
    reg = reg.dropna(subset=["start_date", "end_date"])
    if len(reg) < before:
        print(f"[WARNING] Dropped {before - len(reg)} rows with unparseable dates")

    # Fix illogical dates: end_date before start_date → swap
    bad_dates = reg["end_date"] < reg["start_date"]
    if bad_dates.sum() > 0:
        print(f"[FIX] Swapping {bad_dates.sum()} rows where end_date < start_date")
        reg.loc[bad_dates, ["start_date","end_date"]] = \
            reg.loc[bad_dates, ["end_date","start_date"]].values

    # ── 5. Type coercion ──────────────────────────────────────────────────────
    reg["renewal_count"] = pd.to_numeric(reg["renewal_count"], errors="coerce").fillna(0).astype(int)
    reg["duration_days"] = pd.to_numeric(reg["duration_days"], errors="coerce").fillna(0).astype(int)
    lbl["is_anomaly"]    = pd.to_numeric(lbl["is_anomaly"],    errors="coerce").fillna(0).astype(int)

    # ── 6. Recalculate duration_days from actual dates (source of truth) ──────
    reg["duration_days"] = (reg["end_date"] - reg["start_date"]).dt.days

    # ── 7. Derived features ───────────────────────────────────────────────────

    # Days since expiry (positive = overdue, negative = not yet expired)
    reg["days_since_expiry"] = (TODAY - reg["end_date"]).dt.days

    # Days since last review
    reg["days_since_review"] = (TODAY - reg["last_review_date"]).dt.days.fillna(9999).astype(int)

    # Is the exception currently overdue (end_date passed but still ACTIVE)?
    reg["is_overdue"] = (
        (reg["days_since_expiry"] > 0) &
        (reg["status"].isin(["ACTIVE", "RENEWAL_REQUESTED"]))
    ).astype(int)

    # Expiring soon (within 30 days from TODAY, still active)
    reg["expiring_soon"] = (
        (reg["days_since_expiry"] < 0) &
        (reg["days_since_expiry"] > -30) &
        (reg["status"] == "ACTIVE")
    ).astype(int)

    # Long-running flag (>180 days total duration)
    reg["is_long_running"] = (reg["duration_days"] > 180).astype(int)

    # Stale review (no review in >90 days, still active/pending)
    reg["stale_review"] = (
        (reg["days_since_review"] > 90) &
        (reg["status"].isin(["ACTIVE", "PENDING_REVIEW", "RENEWAL_REQUESTED"]))
    ).astype(int)

    # Stalled in PENDING_REVIEW >30 days
    reg["stalled_pending"] = (
        (reg["status"] == "PENDING_REVIEW") &
        (reg["days_since_review"] > 30)
    ).astype(int)

    # Multi-renewal abuse flag
    reg["multi_renewal"] = (reg["renewal_count"] >= 3).astype(int)

    # Type risk weight
    reg["type_risk_weight"] = reg["type"].map(TYPE_RISK_WEIGHT).fillna(2).astype(int)

    # Status risk weight
    reg["status_risk_weight"] = reg["status"].map(STATUS_RISK_WEIGHT).fillna(1).astype(int)

    # Encoded risk level (ordinal)
    reg["risk_level_encoded"] = reg["risk_level"].map(RISK_LEVEL_MAP).fillna(1).astype(int)

    # Per-requester exception count (a person with many active exceptions = elevated risk)
    active_counts = reg[reg["status"] == "ACTIVE"].groupby("requester").size()
    reg["requester_active_count"] = reg["requester"].map(active_counts).fillna(0).astype(int)

    # Justification vagueness flag (short justification = vague)
    reg["justification_length"] = reg["justification"].str.len()
    reg["vague_justification"]  = (reg["justification_length"] < 30).astype(int)

   # ── 8. Merge with labels ──────────────────────────────────────────────────

# If anomaly columns already exist in registry,
# no need to merge labels again.
    if all(
        col in reg.columns
        for col in [
            "is_anomaly",
            "anomaly_type",
            "severity",
            "explanation"
        ]
    ):
        df = reg.copy()
    else:
        df = reg.merge(
            lbl,
            on="exception_id",
            how="left"
        )

    # ── 9. Final null check ───────────────────────────────────────────────────
    critical_cols = ["exception_id","type","status","risk_level","start_date",
                     "end_date","is_anomaly","anomaly_type","severity"]
    null_counts = df[critical_cols].isnull().sum()
    if null_counts.sum() > 0:
        print("[WARNING] Nulls found in critical columns:")
        print(null_counts[null_counts > 0])

    print(f"[OK] Preprocessing complete. Shape: {df.shape}")
    print(f"     Active exceptions : {(df['status']=='ACTIVE').sum()}")
    print(f"     Overdue (unflagged): {df['is_overdue'].sum()}")
    print(f"     Expiring soon      : {df['expiring_soon'].sum()}")
    print(f"     Anomalous          : {df['is_anomaly'].sum()} ({df['is_anomaly'].mean()*100:.1f}%)")

    return df


if __name__ == "__main__":
    df = load_and_clean(
        "sample_data/exception_registry.csv",
        "sample_data/exception_labels.csv"
    )
    print("\nFeature columns added:")
    new_cols = ["days_since_expiry","days_since_review","is_overdue","expiring_soon",
                "is_long_running","stale_review","stalled_pending","multi_renewal",
                "type_risk_weight","status_risk_weight","risk_level_encoded",
                "requester_active_count","vague_justification"]
    for c in new_cols:
        print(f"  {c}: {df[c].dtype} | sample={df[c].head(3).tolist()}")
