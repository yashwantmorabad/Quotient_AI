"""Train churn, lead and win/loss tree models plus a revenue forecast.

Pipeline stage 2. Reads the cleaned datasets from ``data/processed/``, trains
scikit-learn tree ensembles for three tasks, selects each model by stratified
cross-validated ROC-AUC, evaluates on a stratified hold-out set, saves SHAP
explainers, builds a monthly revenue forecast (Prophet with a statsmodels
fallback) and writes every artifact plus ``models/metrics.json``.

Everything is deterministic: ``RANDOM_SEED = 42`` is passed to every split and
estimator. The app never trains; it only loads these artifacts (ADR-10).

Exit codes:
    0 - all artifacts written successfully
    1 - any validation or training step failed

Notes
-----
`sklearn.ensemble` cannot be imported in this environment (its native
``splitting`` DLL is blocked by an application control policy, ADR-12), so
`HistGradientBoostingClassifier` is unavailable and `RandomForestClassifier` is
used for every task. The comparison loop is retained so the selection logic
stays identical if the DLL is unblocked later.
"""

import json
import logging
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeClassifier

import shap

from src.config import (
    BANK_CLEAN,
    BANK_FEATURES,
    LEAKAGE_COLUMNS,
    MODELS_DIR,
    RANDOM_SEED,
    RETAIL_MONTHLY,
    TARGETS,
    TELCO_CLEAN,
    TELCO_FEATURES,
)

logger = logging.getLogger(__name__)

CV_SPLITS = 5
HOLD_OUT_TEST_SIZE = 0.2

FORECAST_DIR = MODELS_DIR / "forecast"
FORECAST_CSV = FORECAST_DIR / "forecast.csv"
BACKTEST_MAPE = FORECAST_DIR / "backtest_mape.json"
METRICS_PATH = MODELS_DIR / "metrics.json"


def setup_logging() -> None:
    """Configure the root logger with INFO level and a concise format."""
    logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")


def load_processed(path: Path) -> pd.DataFrame:
    """Load a cleaned dataset from ``data/processed/``.

    Args:
        path: CSV file to load.

    Returns:
        The cleaned dataframe.
    """
    df = pd.read_csv(path)
    logger.info("loaded %s: %d rows, %d columns", path.name, len(df), df.shape[1])
    return df


def _split_features_target(
    df: pd.DataFrame, feature_cols: list[str], target: str
) -> tuple[pd.DataFrame, pd.Series, list[str], list[str]]:
    """Split a dataframe into X/y and separate numeric vs categorical columns.

    Args:
        df: Cleaned dataframe.
        feature_cols: Columns to use as features.
        target: Target column name.

    Returns:
        (X, y, numeric_cols, categorical_cols).
    """
    missing = [c for c in feature_cols + [target] if c not in df.columns]
    if missing:
        raise ValueError(f"missing columns in data: {missing}")
    X = df[feature_cols].copy()
    y = df[target].astype("int64")
    numeric_cols = [c for c in feature_cols if pd.api.types.is_numeric_dtype(X[c])]
    categorical_cols = [c for c in feature_cols if c not in numeric_cols]
    return X, y, numeric_cols, categorical_cols


def build_preprocessor(
    numeric_cols: list[str], categorical_cols: list[str]
) -> ColumnTransformer:
    """Build a ColumnTransformer: one-hot encode categoricals, pass numerics.

    Args:
        numeric_cols: Numeric feature column names.
        categorical_cols: Categorical feature column names.

    Returns:
        A ColumnTransformer ready to be fit inside a pipeline.
    """
    transformers = []
    if numeric_cols:
        transformers.append(("num", "passthrough", numeric_cols))
    if categorical_cols:
        transformers.append(
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                categorical_cols,
            )
        )
    return ColumnTransformer(transformers=transformers, remainder="drop")


def candidate_models() -> dict:
    """Return the candidate tree models compared by CV ROC-Auc.

    Returns:
        Dict of name -> unfitted estimator instance.
    """
    models = {
        "random_forest": RandomForestClassifier(
            n_estimators=50,
            max_depth=8,
            class_weight="balanced",
            random_state=RANDOM_SEED,
            n_jobs=-1,
        ),
    }
    # A single decision tree is a genuine weaker alternative; including it makes
    # the "pick by CV ROC-AUC" selection real rather than ceremonial.
    models["decision_tree"] = DecisionTreeClassifier(
        random_state=RANDOM_SEED, class_weight="balanced"
    )
    return models


def _cv_roc_auc(
    model, X: pd.DataFrame, y: pd.Series, preprocessor: ColumnTransformer
) -> tuple[float, int]:
    """Return mean stratified CV ROC-AUC for a model + preprocessor.

    Args:
        model: Unfitted estimator.
        X: Feature dataframe.
        y: Target series.
        preprocessor: ColumnTransformer ready to be fit.

    Returns:
        (mean ROC-AUC across CV folds, number of transformed features).
    """
    cv = StratifiedKFold(n_splits=CV_SPLITS, shuffle=True, random_state=RANDOM_SEED)
    Xt = preprocessor.fit_transform(X)
    scores = []
    for train_idx, val_idx in cv.split(Xt, y):
        Xtr, Xval = Xt[train_idx], Xt[val_idx]
        ytr, yval = y.iloc[train_idx], y.iloc[val_idx]
        m = type(model)(**model.get_params())
        m.fit(Xtr, ytr)
        prob = m.predict_proba(Xval)[:, 1]
        scores.append(roc_auc_score(yval, prob))
    return float(np.mean(scores)), int(Xt.shape[1])


def train_task(
    name: str,
    df: pd.DataFrame,
    feature_cols: list[str],
    target: str,
) -> dict:
    """Train, select and evaluate one model task; save all artifacts.

    Args:
        name: Task key (``churn`` / ``lead`` / ``win``).
        df: Cleaned dataframe with features and target.
        feature_cols: Allowed feature columns (leakage columns excluded).
        target: Target column name.

    Returns:
        Metrics dict for this task.
    """
    leakage = LEAKAGE_COLUMNS.get(name, [])
    leaked = [c for c in leakage if c in feature_cols]
    if leaked:
        raise ValueError(f"leakage column(s) used as features for {name}: {leaked}")

    X, y, numeric_cols, categorical_cols = _split_features_target(
        df, feature_cols, target
    )
    logger.info(
        "%s: %d samples, %d features (%d numeric, %d categorical), positives=%d",
        name,
        len(X),
        len(feature_cols),
        len(numeric_cols),
        len(categorical_cols),
        int(y.sum()),
    )

    preprocessor = build_preprocessor(numeric_cols, categorical_cols)

    # Stratified hold-out split before any metric is computed.
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=HOLD_OUT_TEST_SIZE, stratify=y, random_state=RANDOM_SEED
    )

    # Select the best candidate by stratified CV ROC-AUC on the training data.
    results = []
    for key, model in candidate_models().items():
        cv_auc, _ = _cv_roc_auc(model, X_train, y_train, preprocessor)
        results.append((key, cv_auc))
        logger.info("%s: %s CV ROC-AUC = %.4f", name, key, cv_auc)
    results.sort(key=lambda r: r[1], reverse=True)
    best_key, best_cv_auc = results[0]
    logger.info(
        "%s: selected model = %s (CV ROC-AUC %.4f)", name, best_key, best_cv_auc
    )

    best_model = type(candidate_models()[best_key])(
        **candidate_models()[best_key].get_params()
    )

    # Fit preprocessor on train only, then transform both splits.
    preprocessor.fit(X_train)
    X_train_t = preprocessor.transform(X_train)
    X_test_t = preprocessor.transform(X_test)
    feature_names = list(preprocessor.get_feature_names_out())

    best_model.fit(X_train_t, y_train.values)
    test_prob = best_model.predict_proba(X_test_t)[:, 1]
    holdout_auc = roc_auc_score(y_test.values, test_prob)
    logger.info(
        "%s: hold-out ROC-AUC = %.4f (n_test=%d)", name, holdout_auc, len(y_test)
    )

    # Compact SHAP explainer for the selected tree model.
    explainer = shap.TreeExplainer(best_model)

    # Persist artifacts.
    model_path = MODELS_DIR / f"{name}_model.joblib"
    preprocessor_path = MODELS_DIR / f"{name}_preprocessor.joblib"
    explainer_path = MODELS_DIR / f"shap_{name}_explainer.joblib"
    feature_names_path = MODELS_DIR / f"shap_{name}_feature_names.json"

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_model, model_path)
    joblib.dump(preprocessor, preprocessor_path)
    joblib.dump(explainer, explainer_path)
    with open(feature_names_path, "w") as fh:
        json.dump(feature_names, fh)

    logger.info(
        "%s: saved model, preprocessor, SHAP explainer -> %s",
        name,
        MODELS_DIR,
    )

    return {
        "task": name,
        "model": best_key,
        "cv_roc_auc": round(best_cv_auc, 4),
        "holdout_roc_auc": round(float(holdout_auc), 4),
        "n_train": int(len(y_train)),
        "n_test": int(len(y_test)),
        "n_features": int(len(feature_names)),
        "positives": int(y.sum()),
    }


def _build_monthly_series() -> pd.Series:
    """Build the full-month monthly revenue series for forecasting.

    Returns:
        Series indexed by month (first day) with revenue values, partial months
        excluded, sorted ascending.
    """
    df = pd.read_csv(RETAIL_MONTHLY, parse_dates=["month"])
    df = df.loc[df["is_partial_month"] == False].copy()  # noqa: E712
    df = df.sort_values("month").set_index("month")
    series = df["revenue"].astype(float)
    logger.info(
        "forecast series: %d full months (%s to %s)",
        len(series),
        series.index.min().strftime("%Y-%m"),
        series.index.max().strftime("%Y-%m"),
    )
    return series


def _mape(actual: np.ndarray, predicted: np.ndarray) -> float:
    """Mean absolute percentage error, guarding against zero actuals.

    Args:
        actual: Ground-truth values.
        predicted: Forecast values.

    Returns:
        MAPE as a fraction (not a percentage).
    """
    mask = actual != 0
    if not mask.any():
        return float("nan")
    return float(np.mean(np.abs((actual[mask] - predicted[mask]) / actual[mask])))


def train_forecast() -> dict:
    """Build the monthly revenue forecast with backtest MAPE.

    Tries Prophet first; on any failure falls back to statsmodels
    ExponentialSmoothing. Saves ``forecast.csv`` and ``backtest_mape.json``.

    Returns:
        Metrics dict with the engine used and backtest MAPE.
    """
    series = _build_monthly_series()
    n = len(series)
    if n < 6:
        raise ValueError(f"not enough full months to forecast: {n}")

    horizon = 3
    train = series.iloc[:-horizon]
    test = series.iloc[-horizon:]

    forecast_df = None
    engine = "none"
    mape = float("nan")

    # ---- Attempt 1: Prophet ----
    try:
        from prophet import Prophet

        prophet_df = pd.DataFrame({"ds": train.index, "y": train.values})
        m = Prophet(
            yearly_seasonality=False,  # only ~1 year of history: unreliable
            weekly_seasonality=False,
            daily_seasonality=False,
            changepoint_prior_scale=0.05,
        )
        np.random.seed(RANDOM_SEED)
        m.fit(prophet_df)
        engine = "prophet"

        # Backtest predictions on the held-out test window (honest error).
        np.random.seed(RANDOM_SEED)
        future = m.make_future_dataframe(
            periods=horizon, freq="MS", include_history=True
        )
        fc = m.predict(future)
        fc_test = fc.set_index("ds").loc[test.index]
        mape = _mape(test.values, fc_test["yhat"].values)

        # Forward forecast: refit on the full series and predict the next
        # ``horizon`` months after the last history month, clamped so revenue
        # never goes negative.
        np.random.seed(RANDOM_SEED)
        m_full = Prophet(
            yearly_seasonality=False,
            weekly_seasonality=False,
            daily_seasonality=False,
            changepoint_prior_scale=0.05,
        )
        np.random.seed(RANDOM_SEED)
        m_full.fit(pd.DataFrame({"ds": series.index, "y": series.values}))
        full_future = m_full.make_future_dataframe(
            periods=horizon, freq="MS", include_history=False
        )
        np.random.seed(RANDOM_SEED)
        full_fc = m_full.predict(full_future)
        for col in ("yhat", "yhat_lower", "yhat_upper"):
            full_fc[col] = full_fc[col].clip(lower=0)
        if full_fc["yhat"].isna().any() or (full_fc["yhat"] < 0).any():
            raise ValueError("prophet produced invalid forecast values")
        forecast_df = pd.DataFrame(
            {
                "month": full_fc["ds"],
                "yhat": full_fc["yhat"],
                "yhat_lower": full_fc["yhat_lower"],
                "yhat_upper": full_fc["yhat_upper"],
            }
        )
        logger.info("forecast engine: prophet (backtest MAPE %.4f)", mape)
    except Exception as exc:  # noqa: BLE001 - any Prophet problem triggers fallback
        logger.warning("Prophet failed (%s); falling back to statsmodels", exc)

        # ---- Attempt 2: statsmodels ExponentialSmoothing ----
        try:
            from statsmodels.tsa.holtwinters import ExponentialSmoothing

            seasonal_periods = 12 if len(train) >= 24 else min(4, max(2, len(train) // 2))
            model = ExponentialSmoothing(
                train.values,
                trend="add",
                seasonal="add",
                seasonal_periods=seasonal_periods,
            )
            fit = model.fit()
            test_pred = np.asarray(fit.forecast(horizon))
            engine = "statsmodels"
            mape = _mape(test.values, test_pred)

            fitted = pd.Series(fit.fittedvalues, index=train.index[seasonal_periods:])
            future_index = pd.date_range(
                start=series.index[-1] + pd.offsets.MonthBegin(1),
                periods=horizon,
                freq="MS",
            )
            rows = []
            for dt, val in fitted.items():
                rows.append((dt, float(val), float("nan"), float("nan")))
            for dt, val in zip(future_index, test_pred):
                rows.append((dt, float(val), float("nan"), float("nan")))
            forecast_df = pd.DataFrame(
                rows, columns=["month", "yhat", "yhat_lower", "yhat_upper"]
            )
            logger.info(
                "forecast engine: statsmodels (backtest MAPE %.4f)", mape
            )
        except Exception as exc2:  # noqa: BLE001
            logger.error("statsmodels forecast also failed: %s", exc2)
            raise

    FORECAST_DIR.mkdir(parents=True, exist_ok=True)
    forecast_df.to_csv(FORECAST_CSV, index=False)
    with open(BACKTEST_MAPE, "w") as fh:
        json.dump(
            {"engine": engine, "backtest_mape": round(mape, 4), "horizon": horizon}, fh
        )
    logger.info(
        "forecast saved -> %s (engine=%s, MAPE=%.4f)",
        FORECAST_CSV,
        engine,
        mape,
    )
    return {"engine": engine, "backtest_mape": round(mape, 4), "horizon": horizon}


def main() -> None:
    """Run the full model-training pipeline and print a summary report.

    Exits non-zero if any step fails.
    """
    setup_logging()
    start = time.time()
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    metrics = {"tasks": [], "forecast": {}}

    telco = load_processed(TELCO_CLEAN)
    metrics["tasks"].append(
        train_task("churn", telco, TELCO_FEATURES, TARGETS["churn"])
    )

    bank = load_processed(BANK_CLEAN)
    metrics["tasks"].append(
        train_task("lead", bank, BANK_FEATURES, TARGETS["lead"])
    )

    metrics["tasks"].append(
        train_task("win", bank, BANK_FEATURES, TARGETS["win"])
    )

    metrics["forecast"] = train_forecast()

    with open(METRICS_PATH, "w") as fh:
        json.dump(metrics, fh, indent=2)

    runtime = time.time() - start
    logger.info("=== MODEL TRAINING REPORT ===")
    for t in metrics["tasks"]:
        logger.info(
            "  %s: model=%s cv_roc_auc=%.4f holdout_roc_auc=%.4f",
            t["task"],
            t["model"],
            t["cv_roc_auc"],
            t["holdout_roc_auc"],
        )
    logger.info(
        "  forecast: engine=%s backtest_mape=%.4f",
        metrics["forecast"].get("engine"),
        metrics["forecast"].get("backtest_mape"),
    )
    logger.info("artifacts -> %s", MODELS_DIR)
    logger.info("total runtime: %.2f seconds", runtime)
    logger.info("metrics written -> %s", METRICS_PATH)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001 - top-level: fail loud with a clear code
        logger.error("training failed: %s", exc)
        sys.exit(1)
