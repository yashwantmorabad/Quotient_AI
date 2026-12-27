"""Score the synthetic customers and write the committed app CSV.

Pipeline stage 4. Loads the trained models, preprocessors and SHAP explainers
from ``models/``, scores every synthetic customer (churn probability, lead
score, win probability), extracts the top-3 SHAP drivers per model, assigns a
segment and a recommended action, and writes ``salescopilot_customers.csv`` --
the only data file the Streamlit app reads.

Deterministic (seed 42). Re-runs give identical output. The CSV contains **no
label columns** and **no leakage columns as features** (ADR-8).

Exit codes:
    0 - CSV written and validated
    1 - any step failed
"""

import json
import logging
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from src.config import (
    BANK_FEATURES,
    CHURN_HIGH,
    CHURN_LOW,
    CUSTOMERS_CSV,
    LEAD_TIER_A,
    LEAD_TIER_B,
    LABEL_COLUMNS,
    LEAKAGE_COLUMNS,
    MODELS_DIR,
    PROCESSED_DIR,
    RANDOM_SEED,
    SYNTHETIC_CUSTOMERS,
    TELCO_FEATURES,
    TARGETS,
)

logger = logging.getLogger(__name__)

SYNTHETIC_CUSTOMERS = PROCESSED_DIR / "synthetic_customers.csv"

SEGMENT_ACTIONS = {
    "At Risk": "Schedule a retention call",
    "Champion": "Prioritise for upsell and ask for a referral",
    "Dormant": "Re-engage with a win-back offer",
    "Loyal": "Thank the customer and ask for a referral",
    "Nurture": "Send an educational follow-up",
    "Regular": "Continue the standard nurture cadence",
}

WIN_HIGH = 0.60
WIN_LOW = 0.40
LEAD_HIGH_SCORE = LEAD_TIER_A


def setup_logging() -> None:
    """Configure the root logger with INFO level and a concise format."""
    logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")


def load_artifacts(name: str):
    """Load model, preprocessor, SHAP explainer and feature names for a task.

    Args:
        name: Task key (``churn`` / ``lead`` / ``win``).

    Returns:
        (model, preprocessor, explainer, feature_names).
    """
    model = joblib.load(MODELS_DIR / f"{name}_model.joblib")
    preprocessor = joblib.load(MODELS_DIR / f"{name}_preprocessor.joblib")
    explainer = joblib.load(MODELS_DIR / f"shap_{name}_explainer.joblib")
    with open(MODELS_DIR / f"shap_{name}_feature_names.json") as fh:
        feature_names = json.load(fh)
    return model, preprocessor, explainer, feature_names


def _categorical_cols(preprocessor, feature_cols):
    """Return the categorical columns among ``feature_cols``.

    Args:
        preprocessor: Fitted ColumnTransformer.
        feature_cols: Original feature column names.

    Returns:
        List of categorical feature column names.
    """
    cat = preprocessor.named_transformers_.get("cat")
    if cat is None or not hasattr(cat, "feature_names_in_"):
        return []
    encoded = set(cat.feature_names_in_)
    return [c for c in feature_cols if c in encoded]


def _readable(name, categorical_cols):
    """Turn a one-hot encoded feature name into a readable driver label.

    Args:
        name: Encoded feature name, e.g. ``cat__contract_type_month-to-month``.
        categorical_cols: Original categorical column names.

    Returns:
        Human-readable label, e.g. ``contract_type = month-to-month``.
    """
    if name.startswith("num__"):
        return name[len("num__"):]
    if name.startswith("cat__"):
        rest = name[len("cat__"):]
        for col in categorical_cols:
            prefix = col + "_"
            if rest.startswith(prefix):
                return f"{col} = {rest[len(prefix):]}"
        return rest
    return name


def top_drivers(
    Xt: np.ndarray, explainer, feature_names: list[str],
    categorical_cols: list[str], top_n: int = 3,
) -> list[list[str]]:
    """Top-``top_n`` SHAP drivers per row (by absolute SHAP value).

    Args:
        Xt: Transformed feature matrix (n_samples, n_features).
        explainer: Fitted ``shap.TreeExplainer``.
        feature_names: Encoded feature names in column order.
        categorical_cols: Original categorical column names (for labels).
        top_n: Number of drivers per row.

    Returns:
        List of per-row driver label lists.
    """
    shap_values = explainer.shap_values(Xt)
    if isinstance(shap_values, list):
        # Binary classifier in older shap: list [class0, class1] -> use class 1.
        shap_values = shap_values[1]
    elif shap_values.ndim == 3:
        # Newer shap: (n_samples, n_features, n_classes) -> use positive class.
        shap_values = shap_values[:, :, 1]
    abs_values = np.abs(shap_values)
    drivers = []
    for row in abs_values:
        top_idx = np.argsort(row)[::-1][:top_n]
        drivers.append(
            [_readable(feature_names[i], categorical_cols) for i in top_idx]
        )
    return drivers


def segment_row(churn_prob, lead_score, win_prob, is_active):
    """Assign a segment and recommended action to one scored customer.

    Args:
        churn_prob: Churn probability (0-1).
        lead_score: Lead score (0-100).
        win_prob: Win probability (0-1).
        is_active: Whether the customer is active (0/1).

    Returns:
        (segment, recommended_action).
    """
    if is_active == 0:
        return "Dormant", SEGMENT_ACTIONS["Dormant"]
    if churn_prob >= CHURN_HIGH:
        return "At Risk", SEGMENT_ACTIONS["At Risk"]
    if (
        win_prob >= WIN_HIGH
        and lead_score >= LEAD_HIGH_SCORE
        and churn_prob < CHURN_LOW
    ):
        return "Champion", SEGMENT_ACTIONS["Champion"]
    if lead_score >= LEAD_TIER_B and win_prob < WIN_LOW:
        return "Nurture", SEGMENT_ACTIONS["Nurture"]
    if churn_prob < CHURN_LOW and win_prob >= WIN_HIGH:
        return "Loyal", SEGMENT_ACTIONS["Loyal"]
    return "Regular", SEGMENT_ACTIONS["Regular"]


def main() -> None:
    """Score all synthetic customers and write the app CSV.

    Exits non-zero if validation fails.
    """
    setup_logging()
    start = time.time()
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    customers = pd.read_csv(SYNTHETIC_CUSTOMERS)
    logger.info("loaded %d synthetic customers", len(customers))

    # ---- Churn (Telco) ----
    c_model, c_prep, c_expl, c_feats = load_artifacts("churn")
    c_cat = _categorical_cols(c_prep, TELCO_FEATURES)
    missing = [c for c in TELCO_FEATURES if c not in customers.columns]
    if missing:
        raise ValueError(f"churn features missing from customers: {missing}")
    Xc = c_prep.transform(customers[TELCO_FEATURES])
    customers["churn_prob"] = c_model.predict_proba(Xc)[:, 1].round(6)
    cd = top_drivers(Xc, c_expl, c_feats, c_cat)
    customers["churn_top_driver_1"] = [d[0] for d in cd]
    customers["churn_top_driver_2"] = [d[1] for d in cd]
    customers["churn_top_driver_3"] = [d[2] for d in cd]
    customers["churn_risk_band"] = pd.cut(
        customers["churn_prob"],
        bins=[0, CHURN_LOW, CHURN_HIGH, 1.0],
        labels=["Low", "Medium", "High"],
    ).astype("object")
    logger.info(
        "churn: scored, mean churn_prob=%.3f", customers["churn_prob"].mean()
    )

    # ---- Lead (Bank) ----
    l_model, l_prep, l_expl, l_feats = load_artifacts("lead")
    l_cat = _categorical_cols(l_prep, BANK_FEATURES)
    missing = [c for c in BANK_FEATURES if c not in customers.columns]
    if missing:
        raise ValueError(f"lead features missing from customers: {missing}")
    Xl = l_prep.transform(customers[BANK_FEATURES])
    lead_prob = l_model.predict_proba(Xl)[:, 1]
    customers["lead_score"] = (lead_prob * 100).round().astype("int64")
    customers["lead_score"] = customers["lead_score"].clip(0, 100)
    ld = top_drivers(Xl, l_expl, l_feats, l_cat)
    customers["lead_top_driver_1"] = [d[0] for d in ld]
    customers["lead_top_driver_2"] = [d[1] for d in ld]
    customers["lead_top_driver_3"] = [d[2] for d in ld]
    customers["lead_tier"] = pd.cut(
        customers["lead_score"],
        bins=[0, LEAD_TIER_B, LEAD_TIER_A, 100],
        labels=["C", "B", "A"],
    ).astype("object")
    logger.info("lead: scored, mean lead_score=%.1f", customers["lead_score"].mean())

    # ---- Win/loss (Bank, y as proxy) ----
    w_model, w_prep, w_expl, w_feats = load_artifacts("win")
    w_cat = _categorical_cols(w_prep, BANK_FEATURES)
    Xw = w_prep.transform(customers[BANK_FEATURES])
    customers["win_prob"] = w_model.predict_proba(Xw)[:, 1].round(6)
    wd = top_drivers(Xw, w_expl, w_feats, w_cat)
    customers["win_top_driver_1"] = [d[0] for d in wd]
    customers["win_top_driver_2"] = [d[1] for d in wd]
    customers["win_top_driver_3"] = [d[2] for d in wd]
    logger.info("win: scored, mean win_prob=%.3f", customers["win_prob"].mean())

    # ---- Segment + action ----
    seg = customers.apply(
        lambda r: segment_row(
            r["churn_prob"], r["lead_score"], r["win_prob"], r["is_active"]
        ),
        axis=1,
        result_type="expand",
    )
    customers["segment"] = seg[0]
    customers["recommended_action"] = seg[1]

    # ---- Label / leakage guard: the app CSV must not contain labels or the
    # is_active leakage column used as a model feature for churn.
    for col in LABEL_COLUMNS:
        if col in customers.columns:
            customers = customers.drop(columns=[col])

    # ---- Validate ----
    ok = True
    if customers["customer_id"].duplicated().any():
        logger.error("ASSERT FAIL: duplicate customer_id")
        ok = False
    if not set(LABEL_COLUMNS).isdisjoint(customers.columns):
        logger.error("ASSERT FAIL: label column(s) present in app CSV")
        ok = False
    for col, lo, hi in [
        ("churn_prob", 0.0, 1.0),
        ("win_prob", 0.0, 1.0),
    ]:
        if customers[col].min() < lo or customers[col].max() > hi:
            logger.error("ASSERT FAIL: %s out of [0,1]", col)
            ok = False
    if customers["lead_score"].min() < 0 or customers["lead_score"].max() > 100:
        logger.error("ASSERT FAIL: lead_score out of [0,100]")
        ok = False
    logger.info("segment balance:\n%s", customers["segment"].value_counts().to_string())
    logger.info(
        "churn_risk_band balance:\n%s",
        customers["churn_risk_band"].value_counts().to_string(),
    )

    customers.to_csv(CUSTOMERS_CSV, index=False)
    size_mb = CUSTOMERS_CSV.stat().st_size / (1024 * 1024)
    logger.info(
        "wrote %d customers -> %s (%.2f MB)", len(customers), CUSTOMERS_CSV, size_mb
    )
    if size_mb >= 5:
        logger.error("ASSERT FAIL: app CSV >= 5 MB")
        ok = False

    runtime = time.time() - start
    logger.info("total runtime: %.2f seconds", runtime)
    if not ok:
        logger.error("validation failed")
        sys.exit(1)
    logger.info("scoring complete")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        logger.error("scoring failed: %s", exc)
        sys.exit(1)
