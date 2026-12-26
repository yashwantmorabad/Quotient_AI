"""Build the synthetic customer base that feeds script `04`.

Pipeline stage 3. Samples realistic, seeded value distributions from the three
cleaned datasets (ADR-2) into one unified customer table (DATA_DICTIONARY.md §1)
with one row per synthetic customer and **no labels**. Output goes to
``data/processed/synthetic_customers.csv`` (gitignored intermediate; `04`
writes the committed ``salescopilot_customers.csv``).

Everything is deterministic: ``RANDOM_SEED = 42``. Re-runs give identical output.

Exit codes:
    0 - synthetic table written and validated
    1 - any step failed
"""

import logging
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from src.config import (
    AGE_BAND_BINS,
    AGE_BAND_LABELS,
    BANK_CLEAN,
    LABEL_COLUMNS,
    N_CUSTOMERS,
    PROCESSED_DIR,
    RANDOM_SEED,
    RETAIL_CLEAN,
    TELCO_CLEAN,
    UNIFIED_COLUMNS,
)

logger = logging.getLogger(__name__)

# Number of synthetic customers to generate (DATA_DICTIONARY: 3,000-5,000).
# N_CUSTOMERS is imported from src.config.

# Which cleaned dataset supplies each unified-schema field when synthesizing.
# Matches DATA_DICTIONARY.md §1 ("How derived / synthesized").
FIELD_SOURCE = {
    # Telco-sourced fields.
    "gender": "telco",
    "senior_citizen": "telco",
    "tenure_months": "telco",
    "contract_type": "telco",
    "num_products": "telco",
    "avg_monthly_spend": "telco",
    "total_revenue": "telco",
    "partner": "telco",
    "dependents": "telco",
    "phone_service": "telco",
    "multiple_lines": "telco",
    "internet_service": "telco",
    "online_security": "telco",
    "online_backup": "telco",
    "device_protection": "telco",
    "tech_support": "telco",
    "streaming_tv": "telco",
    "streaming_movies": "telco",
    "paperless_billing": "telco",
    "payment_method": "telco",
    "is_active": "telco",
    # Bank-sourced fields.
    "age": "bank",
    "age_band": "bank",
    "job": "bank",
    "marital": "bank",
    "education": "bank",
    "default": "bank",
    "housing": "bank",
    "loan": "bank",
    "contact": "bank",
    "month": "bank",
    "day_of_week": "bank",
    "campaign_contacts": "bank",
    "pdays": "bank",
    "previous": "bank",
    "poutcome": "bank",
    "past_deals_won": "bank",
    # Retail-sourced fields.
    "territory": "retail",
    "num_purchases": "retail",
}

# Field -> column in the cleaned source file that supplies the distribution.
SOURCE_COLUMN = {
    "telco": {
        "gender": "gender",
        "senior_citizen": "senior_citizen",
        "tenure_months": "tenure_months",
        "contract_type": "contract_type",
        "num_products": "num_products",
        "avg_monthly_spend": "avg_monthly_spend",
        "total_revenue": "total_revenue",
        "partner": "partner",
        "dependents": "dependents",
        "phone_service": "phone_service",
        "multiple_lines": "multiple_lines",
        "internet_service": "internet_service",
        "online_security": "online_security",
        "online_backup": "online_backup",
        "device_protection": "device_protection",
        "tech_support": "tech_support",
        "streaming_tv": "streaming_tv",
        "streaming_movies": "streaming_movies",
        "paperless_billing": "paperless_billing",
        "payment_method": "payment_method",
        "is_active": "is_active",
    },
    "bank": {
        "age": "age",
        "age_band": "age_band",
        "job": "job",
        "marital": "marital",
        "education": "education",
        "default": "default",
        "housing": "housing",
        "loan": "loan",
        "contact": "contact",
        "month": "month",
        "day_of_week": "day_of_week",
        "campaign_contacts": "campaign_contacts",
        "pdays": "pdays",
        "previous": "previous",
        "poutcome": "poutcome",
        "past_deals_won": "past_deals_won",
    },
    "retail": {
        "territory": "territory",
        "num_purchases": "num_purchases",
    },
}

CUSTOMER_ID_PREFIX = "CUST"


def setup_logging() -> None:
    """Configure the root logger with INFO level and a concise format."""
    logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")


def load_source(name: str) -> pd.DataFrame:
    """Load one cleaned dataset.

    Args:
        name: One of ``telco``, ``bank``, ``retail``.

    Returns:
        The cleaned dataframe.
    """
    path = {"telco": TELCO_CLEAN, "bank": BANK_CLEAN, "retail": RETAIL_CLEAN}[name]
    df = pd.read_csv(path)
    logger.info("source %s: %d rows", name, len(df))
    return df


def empirical_sample(values: pd.Series, n: int, rng: np.random.Generator) -> np.ndarray:
    """Draw ``n`` values with replacement from an empirical distribution.

    Args:
        values: Source column values.
        n: Number of draws.
        rng: Seeded random number generator.

    Returns:
        Array of ``n`` sampled values.
    """
    clean = values.dropna().values
    if len(clean) == 0:
        return np.full(n, None, dtype=object)
    return rng.choice(clean, size=n, replace=True)


def build_synthetic(telco: pd.DataFrame, bank: pd.DataFrame,
                    retail: pd.DataFrame, n: int,
                    rng: np.random.Generator) -> pd.DataFrame:
    """Build ``n`` synthetic customers in the unified schema.

    Each field is sampled from the distribution of the cleaned dataset
    designated for it (DATA_DICTIONARY.md §1). No real IDs and no labels.

    Args:
        telco, bank, retail: Cleaned source dataframes.
        n: Number of synthetic customers.
        rng: Seeded random number generator.

    Returns:
        Synthetic customer dataframe with one row per customer.
    """
    sources = {"telco": telco, "bank": bank, "retail": retail}
    data = {}
    for field, source_name in FIELD_SOURCE.items():
        col = SOURCE_COLUMN[source_name][field]
        data[field] = empirical_sample(sources[source_name][col], n, rng)

    # Balanced provenance: each synthetic customer is "modeled after" one source.
    data["source_dataset"] = np.array(
        ["telco", "bank", "retail"]
    )[rng.integers(0, 3, size=n)]

    # Stable sequential ids.
    data["customer_id"] = [f"{CUSTOMER_ID_PREFIX}-{i:05d}" for i in range(1, n + 1)]

    out = pd.DataFrame(data)

    # Coerce dtypes to match the unified schema (DATA_DICTIONARY.md §1).
    int_cols = [
        "senior_citizen", "age", "tenure_months", "num_products",
        "num_purchases", "is_active", "campaign_contacts",
        "pdays", "previous", "past_deals_won",
    ]
    for col in int_cols:
        out[col] = pd.to_numeric(out[col], errors="coerce").fillna(0).astype("int64")
    float_cols = ["avg_monthly_spend", "total_revenue"]
    for col in float_cols:
        out[col] = pd.to_numeric(out[col], errors="coerce").fillna(0.0).astype("float64")

    # Derive age_band from sampled age so the two stay consistent.
    out["age_band"] = pd.cut(
        out["age"], bins=AGE_BAND_BINS, labels=AGE_BAND_LABELS, right=True
    ).astype("object")

    # Ensure only unified-schema columns, in schema order.
    out = out[[c for c in UNIFIED_COLUMNS if c in out.columns]]
    return out


def validate(df: pd.DataFrame) -> bool:
    """Validate the synthetic table.

    Args:
        df: Synthetic customer dataframe.

    Returns:
        True if all checks pass.
    """
    ok = True
    if df["customer_id"].duplicated().any():
        logger.error("ASSERT FAIL: duplicate customer_id")
        ok = False
    expected = set(UNIFIED_COLUMNS) - set(LABEL_COLUMNS)
    actual = set(df.columns)
    if not expected.issubset(actual):
        logger.error("ASSERT FAIL: missing columns %s", expected - actual)
        ok = False
    if df.isnull().any().any():
        logger.error("ASSERT FAIL: null values present")
        ok = False
    # Labels must NOT be present in the synthetic table.
    for label in LABEL_COLUMNS:
        if label in df.columns:
            logger.error("ASSERT FAIL: label column %s present", label)
            ok = False
    logger.info("synthetic validation: %d customers, %d columns", len(df), len(df.columns))
    return ok


def main() -> None:
    """Generate, validate and write the synthetic customer table.

    Exits non-zero if validation fails.
    """
    setup_logging()
    start = time.time()
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(RANDOM_SEED)

    telco = load_source("telco")
    bank = load_source("bank")
    retail = load_source("retail")

    df = build_synthetic(telco, bank, retail, N_CUSTOMERS, rng)

    ok = validate(df)

    out_path = PROCESSED_DIR / "synthetic_customers.csv"
    df.to_csv(out_path, index=False)
    logger.info("wrote %d synthetic customers -> %s", len(df), out_path)

    runtime = time.time() - start
    seg = df["source_dataset"].value_counts().to_dict()
    logger.info("source_dataset balance: %s", seg)
    logger.info("total runtime: %.2f seconds", runtime)

    if not ok:
        logger.error("validation failed")
        sys.exit(1)
    logger.info("synthetic build complete")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        logger.error("synthetic build failed: %s", exc)
        sys.exit(1)
