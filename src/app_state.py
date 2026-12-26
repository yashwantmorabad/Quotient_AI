"""Shared app state: cached loaders, missing-artifact guard, honesty disclaimer.

All data and model loading for the Streamlit app lives here so every page reads
the same cached artifacts and the app never trains or re-scores at runtime
(ADR-10, ADR-2, PRD FR-1.2).
"""

import json
import logging
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st

from src.config import (
    BANK_FEATURES,
    CUSTOMERS_CSV,
    LEAKAGE_COLUMNS,
    MODELS_DIR,
    TARGETS,
    TELCO_FEATURES,
)

logger = logging.getLogger(__name__)

TASKS = ["churn", "lead", "win"]
FEATURE_COLS = {
    "churn": TELCO_FEATURES,
    "lead": BANK_FEATURES,
    "win": BANK_FEATURES,
}

DISCLAIMER = (
    "⚠️ **Honesty / demo notice:** every customer, score and prediction in this "
    "app is **synthetic** and every model is trained on **public proxy datasets** "
    "(telco churn, bank term-deposit marketing, e-commerce retail). Results are "
    "illustrative and **not real business predictions**. All copilot outputs are "
    "labelled *AI-generated (demo)*."
)


def _artifact_missing() -> list[str]:
    """Return a list of required artifacts that are absent on disk."""
    missing = []
    if not CUSTOMERS_CSV.exists():
        missing.append(str(CUSTOMERS_CSV))
    for task in TASKS:
        for fname in (f"{task}_model.joblib", f"{task}_preprocessor.joblib",
                      f"shap_{task}_explainer.joblib"):
            if not (MODELS_DIR / fname).exists():
                missing.append(str(MODELS_DIR / fname))
    if not (MODELS_DIR / "metrics.json").exists():
        missing.append(str(MODELS_DIR / "metrics.json"))
    return missing


@st.cache_data(show_spinner="Loading customers…")
def load_customers() -> pd.DataFrame:
    """Load the pre-scored customer table.

    Returns:
        DataFrame from ``salescopilot_customers.csv``.
    """
    df = pd.read_csv(CUSTOMERS_CSV)
    logger.info("loaded %d customers from cache", len(df))
    return df


@st.cache_resource(show_spinner="Loading model resources…")
def load_task_resources(task: str) -> dict:
    """Load model, preprocessor and SHAP explainer for one task (on demand).

    Models are lazy-loaded so the app cold-starts without any model loading
    (only the win/loss page needs a model, for its SHAP waterfall).

    Args:
        task: One of ``churn`` / ``lead`` / ``win``.

    Returns:
        Dict with ``model``, ``preprocessor``, ``explainer`` and
        ``feature_names``.
    """
    res = {
        "model": joblib.load(MODELS_DIR / f"{task}_model.joblib"),
        "preprocessor": joblib.load(MODELS_DIR / f"{task}_preprocessor.joblib"),
        "explainer": joblib.load(MODELS_DIR / f"shap_{task}_explainer.joblib"),
        "feature_names": json.loads(
            (MODELS_DIR / f"shap_{task}_feature_names.json").read_text()
        ),
    }
    logger.info("loaded resources for task %s", task)
    return res


@st.cache_data(show_spinner="Loading metrics…")
def load_metrics() -> dict:
    """Load ``models/metrics.json``.

    Returns:
        Metrics dict (ROC-AUCs, forecast engine/MAPE).
    """
    with open(MODELS_DIR / "metrics.json") as fh:
        return json.load(fh)


def missing_artifact_guard() -> bool:
    """Show an error and stop the app if pipeline artifacts are missing.

    Returns:
        True if all artifacts are present (app may continue).
    """
    missing = _artifact_missing()
    if missing:
        st.error(
            "Pipeline artefacts are missing — run scripts `01`–`04` first, then "
            "restart the app. See the README quickstart."
        )
        with st.expander("Missing files"):
            for m in missing:
                st.code(m)
        st.stop()
    return True


def render_disclaimer() -> None:
    """Render the global honesty disclaimer banner on a page."""
    st.warning(DISCLAIMER, icon="⚠️")


def render_sidebar_metrics(metrics: dict) -> None:
    """Render a small model-metrics panel in the sidebar.

    Args:
        metrics: ``models/metrics.json`` contents.
    """
    st.sidebar.header("Model metrics (hold-out)")
    for t in metrics.get("tasks", []):
        st.sidebar.metric(
            f"{t['task']} ROC-AUC",
            f"{t['holdout_roc_auc']:.3f}",
            help=f"CV {t['cv_roc_auc']:.3f} · {t['model']} · n_test={t['n_test']}",
        )
    fc = metrics.get("forecast", {})
    st.sidebar.metric(
        "Forecast engine",
        str(fc.get("engine", "?")),
        help=f"backtest MAPE {fc.get('backtest_mape', '?')}",
    )


def feature_cols_for(task: str) -> list[str]:
    """Return the allowed feature columns for a task (leakage excluded).

    Args:
        task: One of ``churn`` / ``lead`` / ``win``.

    Returns:
        Feature column names.
    """
    cols = list(FEATURE_COLS[task])
    leakage = set(LEAKAGE_COLUMNS.get(task, []))
    return [c for c in cols if c not in leakage]


def categorical_cols_for(preprocessor, feature_cols: list[str]) -> list[str]:
    """Return the categorical columns among ``feature_cols`` for a preprocessor.

    Args:
        preprocessor: Fitted ColumnTransformer.
        feature_cols: Original feature column names.

    Returns:
        Categorical feature column names.
    """
    cat = preprocessor.named_transformers_.get("cat")
    if cat is None or not hasattr(cat, "feature_names_in_"):
        return []
    encoded = set(cat.feature_names_in_)
    return [c for c in feature_cols if c in encoded]
