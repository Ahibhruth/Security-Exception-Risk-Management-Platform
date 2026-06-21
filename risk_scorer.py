"""
risk_scorer.py
==============
Builds the risk scoring engine:
  1. Rule-based anomaly detection (deterministic, fully explainable)
  2. ML model (Random Forest) trained on engineered features
  3. Ensemble: combines rule score + ML probability
  4. Self-evaluation against ground-truth labels

Run standalone:
    python risk_scorer.py
"""

import pandas as pd
import numpy as np
from datetime import datetime
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score
from sklearn.pipeline import Pipeline
import warnings
warnings.filterwarnings("ignore")

from preprocessing import load_and_clean

TODAY = datetime(2026, 4, 15)

# ── Feature columns used by ML model ─────────────────────────────────────────
ML_FEATURES = [
    "type_risk_weight",
    "status_risk_weight",
    "risk_level_encoded",
    "duration_days",
    "renewal_count",
    "days_since_expiry",
    "days_since_review",
    "is_overdue",
    "is_long_running",
    "stale_review",
    "stalled_pending",
    "multi_renewal",
    "requester_active_count",
    "vague_justification",
    "expiring_soon",
]

# ── Rule weights for composite risk score (0–100) ────────────────────────────
# Each rule contributes a fixed number of points
RULE_WEIGHTS = {
    "is_overdue":          30,   # Past end_date but still active — high risk
    "critical_type":       20,   # admin_access or encryption_waiver
    "is_long_running":     15,   # >180 days
    "stale_review":        15,   # No review in 90+ days
    "stalled_pending":     10,   # Stuck in PENDING_REVIEW >30 days
    "multi_renewal":       10,   # Renewed 3+ times
    "high_risk_level":     10,   # risk_level is HIGH or CRITICAL
    "vague_justification":  5,   # Justification very short
    "requester_multi_exc":  5,   # Requester has 3+ active exceptions
}

CRITICAL_TYPES = {"admin_access", "encryption_waiver", "data_access_exception"}


def compute_rule_score(row: pd.Series) -> tuple[int, list[str], list[str]]:
    """
    Returns (score 0-100, list of triggered alerts, recommendation).
    Fully deterministic and explainable.
    """
    score   = 0
    alerts  = []

    # Rule 1: Overdue
    if row["is_overdue"]:
        score += RULE_WEIGHTS["is_overdue"]
        days_over = int(row["days_since_expiry"])
        alerts.append(f"EXPIRED_NOT_REVOKED: End date {row['end_date'].date()} passed "
                      f"{days_over} days ago; still marked {row['status']}")

    # Rule 2: Critical type
    if row["type"] in CRITICAL_TYPES:
        score += RULE_WEIGHTS["critical_type"]
        alerts.append(f"ELEVATED_PRIVILEGE: {row['type'].replace('_',' ').title()} "
                      f"requires strict time-boxing")

    # Rule 3: Long running
    if row["is_long_running"]:
        score += RULE_WEIGHTS["is_long_running"]
        alerts.append(f"LONG_RUNNING: Exception active {int(row['duration_days'])} days "
                      f"(threshold: 180 days)")

    # Rule 4: Stale review
    if row["stale_review"]:
        score += RULE_WEIGHTS["stale_review"]
        alerts.append(f"OVERDUE_RENEWAL: No review for {int(row['days_since_review'])} days "
                      f"(threshold: 90 days)")

    # Rule 5: Stalled pending
    if row["stalled_pending"]:
        score += RULE_WEIGHTS["stalled_pending"]
        alerts.append(f"STALLED_REVIEW: In PENDING_REVIEW for "
                      f"{int(row['days_since_review'])} days (threshold: 30 days)")

    # Rule 6: Multi renewal
    if row["multi_renewal"]:
        score += RULE_WEIGHTS["multi_renewal"]
        alerts.append(f"MULTI_RENEWAL: Exception renewed {int(row['renewal_count'])} times — "
                      f"may indicate permanent workaround")

    # Rule 7: High/Critical risk level
    if row["risk_level"] in ("HIGH", "CRITICAL"):
        score += RULE_WEIGHTS["high_risk_level"]
        alerts.append(f"HIGH_BASE_RISK: Exception categorised as {row['risk_level']} risk")

    # Rule 8: Vague justification
    if row["vague_justification"]:
        score += RULE_WEIGHTS["vague_justification"]
        alerts.append("VAGUE_JUSTIFICATION: Justification text is insufficient")

    # Rule 9: Requester has many active exceptions
    if row["requester_active_count"] >= 3:
        score += RULE_WEIGHTS["requester_multi_exc"]
        alerts.append(f"MULTI_EXCEPTION_REQUESTER: {row['requester']} has "
                      f"{int(row['requester_active_count'])} active exceptions")

    # Cap at 100
    score = min(score, 100)

    # ── Recommendation ────────────────────────────────────────────────────────
    if score >= 70:
        rec = f"REVOKE IMMEDIATELY — score {score}/100, {len(alerts)} risk flags"
    elif score >= 45:
        rec = f"REVIEW REQUIRED within 7 days — score {score}/100"
    elif score >= 20:
        rec = f"MONITOR CLOSELY — schedule review within 30 days — score {score}/100"
    else:
        rec = f"COMPLIANT — routine monitoring — score {score}/100"

    return score, alerts, rec


def score_to_priority(score: int) -> str:
    if score >= 70: return "CRITICAL"
    if score >= 45: return "HIGH"
    if score >= 20: return "MEDIUM"
    return "LOW"


def run_scoring(df: pd.DataFrame) -> pd.DataFrame:
    """Apply rule-based scoring to all records."""

    # Remove old scoring columns if they already exist
    old_cols = [
        "rule_score",
        "alerts",
        "recommendation",
        "predicted_priority",
        "predicted_anomaly",
        "ml_prob",
        "ensemble_score",
        "final_priority",
        "final_predicted",
    ]

    df = df.drop(
        columns=[c for c in old_cols if c in df.columns],
        errors="ignore"
    )

    results = df.apply(
        compute_rule_score,
        axis=1,
        result_type="expand"
    )

    results.columns = [
        "rule_score",
        "alerts",
        "recommendation"
    ]

    df = pd.concat(
        [df, results],
        axis=1
    )

    df["predicted_priority"] = (
        df["rule_score"]
        .apply(score_to_priority)
    )

    df["predicted_anomaly"] = (
        df["rule_score"] >= 20
    ).astype(int)

    return df


def train_ml_model(df: pd.DataFrame) -> tuple:
    """
    Train Random Forest on engineered features.
    Returns (trained_model, scaler, feature_importances_df).
    """
    df["is_anomaly"] = (
    pd.to_numeric(
        df["is_anomaly"],
        errors="coerce"
    )
    .fillna(0)
    .astype(int)
)
    X = df[ML_FEATURES].copy()
    y = df["is_anomaly"].copy()

    # Clip extreme values
    X["days_since_expiry"]  = X["days_since_expiry"].clip(-9999, 9999)
    X["days_since_review"]  = X["days_since_review"].clip(0, 9999)

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=8,
        min_samples_leaf=5,
        class_weight="balanced",   # handles 63/37 imbalance
        random_state=42,
        n_jobs=-1,
    )

    # ── Cross-validation ──────────────────────────────────────────────────────
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_scores = cross_val_score(model, X_scaled, y, cv=cv, scoring="f1")
    print(f"\n[ML] 5-fold CV F1 scores: {cv_scores.round(3)}")
    print(f"[ML] Mean CV F1: {cv_scores.mean():.3f} ± {cv_scores.std():.3f}")

    cv_roc = cross_val_score(model, X_scaled, y, cv=cv, scoring="roc_auc")
    print(f"[ML] Mean CV ROC-AUC: {cv_roc.mean():.3f}")

    # ── Fit on full data ──────────────────────────────────────────────────────
    model.fit(X_scaled, y)

    # Feature importances
    fi = pd.DataFrame({
        "feature":   ML_FEATURES,
        "importance": model.feature_importances_,
    }).sort_values("importance", ascending=False).reset_index(drop=True)

    return model, scaler, fi


def ensemble_predict(df: pd.DataFrame, model, scaler) -> pd.DataFrame:
    """Blend rule score (60%) + ML probability (40%) for final score."""
    X = df[ML_FEATURES].clip(-9999, 9999)
    X_scaled = scaler.transform(X)
    ml_prob = model.predict_proba(X_scaled)[:, 1]  # P(anomaly)

    # Normalise rule score to 0-1
    rule_norm = df["rule_score"] / 100.0

    # Ensemble
    df["ml_prob"]       = ml_prob
    df["ensemble_score"] = (0.60 * rule_norm + 0.40 * ml_prob) * 100
    df["ensemble_score"] = df["ensemble_score"].clip(0, 100).round(1)
    df["final_priority"]  = df["ensemble_score"].apply(score_to_priority)
    df["final_predicted"] = (df["ensemble_score"] >= 20).astype(int)
    return df


def evaluate(df: pd.DataFrame):
    """Print classification report against ground truth."""
    print("\n" + "="*60)
    print("SELF-EVALUATION REPORT")
    print("="*60)

    y_true = df["is_anomaly"]
    y_pred = df["final_predicted"]

    print("\n── Rule-based + ML Ensemble ──")
    print(classification_report(
        y_true, y_pred,
        target_names=["Compliant", "At-Risk Exception"],
        digits=3
    ))

    # Critical exception catch rate (from challenge spec)
    crit_mask = df["severity"] == "CRITICAL"
    if crit_mask.sum() > 0:
        crit_caught = df.loc[crit_mask, "final_predicted"].sum()
        print(f"Critical exception detection rate: "
              f"{crit_caught}/{crit_mask.sum()} = {crit_caught/crit_mask.sum()*100:.1f}%")

    # Per anomaly type breakdown
    print("\n── Detection by anomaly type ──")
    for atype in df[df["is_anomaly"]==1]["anomaly_type"].unique():
        mask = df["anomaly_type"] == atype
        caught = df.loc[mask, "final_predicted"].sum()
        total  = mask.sum()
        print(f"  {atype:<35} {caught}/{total} = {caught/total*100:.0f}%")

    print("\n── Confusion Matrix ──")
    cm = confusion_matrix(y_true, y_pred)
    print(f"  TN={cm[0,0]}  FP={cm[0,1]}")
    print(f"  FN={cm[1,0]}  TP={cm[1,1]}")

    try:
        roc = roc_auc_score(y_true, df["ensemble_score"] / 100)
        print(f"\nROC-AUC (ensemble score): {roc:.3f}")
    except Exception:
        pass


if __name__ == "__main__":
    # Load & preprocess
    df = load_and_clean(
        "sample_data/exception_registry.csv",
        "sample_data/exception_labels.csv"
    )

    # Rule-based scoring
    df = run_scoring(df)
    print(f"\n[Rules] Score distribution:\n{df['predicted_priority'].value_counts()}")

    # ML model
    model, scaler, fi = train_ml_model(df)
    print(f"\n[ML] Top-5 feature importances:\n{fi.head()}")

    # Ensemble
    df = ensemble_predict(df, model, scaler)

    # Evaluate
    evaluate(df)

    # Save scored output
    score_cols = ["exception_id","type","status","risk_level","rule_score",
                  "ml_prob","ensemble_score","final_priority","final_predicted",
                  "alerts","recommendation","is_anomaly","anomaly_type","severity"]
    df[score_cols].to_csv("sample_data/scored_exceptions.csv", index=False)
    print("\n[OK] Scored output saved to sample_data/scored_exceptions.csv")
