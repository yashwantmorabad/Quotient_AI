import logging
import sys
import time

import numpy as np
import pandas as pd

from src.config import (
    AGE_BAND_BINS,
    AGE_BAND_LABELS,
    BANK_CLEAN,
    BANK_RAW,
    CONTRACT_MAP,
    COUNTRY_NAME_FIXES,
    PROCESSED_DIR,
    RANDOM_SEED,
    RETAIL_CLEAN,
    RETAIL_COUNTRY,
    RETAIL_MONTHLY,
    RETAIL_RAW,
    SAMPLE_ROWS,
    SAMPLES_DIR,
    TELCO_CLEAN,
    TELCO_RAW,
)

logger = logging.getLogger(__name__)

TELCO_YES_FLAGS = [
    "PhoneService",
    "MultipleLines",
    "OnlineSecurity",
    "OnlineBackup",
    "DeviceProtection",
    "TechSupport",
    "StreamingTV",
    "StreamingMovies",
]

BANK_MACRO_COLS = [
    "emp.var.rate",
    "cons.price.idx",
    "cons.conf.idx",
    "euribor3m",
    "nr.employed",
]


def setup_logging() -> None:
    """Configure the root logger with INFO level and a concise format."""
    logging.basicConfig(
        level=logging.INFO, format="[%(levelname)s] %(message)s"
    )


def load_telco() -> pd.DataFrame:
    """Load the raw telco churn CSV and log shape, columns, dtypes.

    Returns:
        The raw telco dataframe exactly as downloaded.
    """
    df = pd.read_csv(TELCO_RAW)
    logger.info("telco raw: %d rows, %d columns", len(df), df.shape[1])
    logger.info("telco columns: %s", list(df.columns))
    logger.info("telco dtypes:\n%s", df.dtypes.to_string())
    return df


def load_bank() -> pd.DataFrame:
    """Load the raw bank marketing CSV (semicolon-separated) and log stats.

    Returns:
        The raw bank dataframe exactly as downloaded.
    """
    df = pd.read_csv(BANK_RAW, sep=";")
    logger.info("bank raw: %d rows, %d columns", len(df), df.shape[1])
    logger.info("bank columns: %s", list(df.columns))
    logger.info("bank dtypes:\n%s", df.dtypes.to_string())
    return df


def load_retail() -> pd.DataFrame:
    """Load the raw retail Excel file and log shape, columns, dtypes.

    Returns:
        The raw retail dataframe exactly as downloaded.
    """
    df = pd.read_excel(RETAIL_RAW, engine="openpyxl")
    logger.info("retail raw: %d rows, %d columns", len(df), df.shape[1])
    logger.info("retail columns: %s", list(df.columns))
    logger.info("retail dtypes:\n%s", df.dtypes.to_string())
    return df


def clean_telco(df: pd.DataFrame) -> pd.DataFrame:
    """Clean the telco dataset into the unified customer schema.

    Args:
        df: Raw telco dataframe as returned by load_telco.

    Returns:
        Cleaned telco dataframe with one row per subscriber.
    """
    rows_in = len(df)

    # Coerce TotalCharges blanks (" ") to NaN, then impute MonthlyCharges * tenure.
    total_charges = pd.to_numeric(df["TotalCharges"], errors="coerce")
    blank_count = int(total_charges.isna().sum())
    logger.info("telco: %d TotalCharges blanks coerced to NaN", blank_count)
    monthly = df["MonthlyCharges"].astype(float)
    tenure = df["tenure"].astype(float)
    total_charges = total_charges.fillna(monthly * tenure)
    logger.info(
        "telco: %d TotalCharges imputed as MonthlyCharges * tenure", blank_count
    )

    # Normalise service columns: "No internet service" / "No phone service" -> "No".
    service_replace = {"No internet service": "No", "No phone service": "No"}
    for col in TELCO_YES_FLAGS + ["InternetService", "PhoneService"]:
        if col in df.columns:
            df[col] = df[col].replace(service_replace)

    # Labels: Churn -> churn_label (1/0); is_active = not churned.
    churn_label = (df["Churn"] == "Yes").astype("int64")
    is_active = (churn_label == 0).astype("int64")

    # num_products = count of yes-flags among PhoneService..StreamingMovies.
    num_products = (df[TELCO_YES_FLAGS] == "Yes").sum(axis=1).astype("int64")

    out = pd.DataFrame()
    out["customer_id"] = [f"TEL-{i:05d}" for i in range(1, len(df) + 1)]
    out["source_dataset"] = "telco"
    out["gender"] = df["gender"]
    out["senior_citizen"] = df["SeniorCitizen"].astype("int64")
    out["tenure_months"] = df["tenure"].astype("int64")
    out["contract_type"] = df["Contract"].map(CONTRACT_MAP)
    out["num_products"] = num_products
    out["avg_monthly_spend"] = monthly
    out["total_revenue"] = total_charges
    out["is_active"] = is_active
    out["partner"] = df["Partner"]
    out["dependents"] = df["Dependents"]
    out["phone_service"] = df["PhoneService"]
    out["multiple_lines"] = df["MultipleLines"]
    out["internet_service"] = df["InternetService"]
    out["online_security"] = df["OnlineSecurity"]
    out["online_backup"] = df["OnlineBackup"]
    out["device_protection"] = df["DeviceProtection"]
    out["tech_support"] = df["TechSupport"]
    out["streaming_tv"] = df["StreamingTV"]
    out["streaming_movies"] = df["StreamingMovies"]
    out["paperless_billing"] = df["PaperlessBilling"]
    out["payment_method"] = df["PaymentMethod"]
    out["churn_label"] = churn_label

    logger.info("telco clean: %d rows in, %d rows out", rows_in, len(out))
    return out


def clean_bank(df: pd.DataFrame) -> pd.DataFrame:
    """Clean the bank dataset into the unified customer schema.

    Args:
        df: Raw bank dataframe as returned by load_bank.

    Returns:
        Cleaned bank dataframe with one row per contact.
    """
    rows_in = len(df)

    # Drop duration FIRST (target leakage, ADR-8) and assert it is gone at the end.
    if "duration" in df.columns:
        df = df.drop(columns=["duration"])
    logger.info("bank: dropped duration column")

    # Drop exact duplicate rows.
    dup_count = int(df.duplicated().sum())
    df = df.drop_duplicates().reset_index(drop=True)
    logger.info("bank: %d exact duplicate rows dropped", dup_count)

    # Labels: y -> converted_label and win_label (same proxy).
    converted_label = (df["y"] == "yes").astype("int64")
    win_label = converted_label.copy()

    # Drop macro columns if present.
    macro_present = [c for c in BANK_MACRO_COLS if c in df.columns]
    if macro_present:
        df = df.drop(columns=macro_present)
        logger.info("bank: dropped macro columns: %s", macro_present)

    # campaign -> campaign_contacts; age -> age_band.
    df = df.rename(columns={"campaign": "campaign_contacts"})
    df["age_band"] = pd.cut(
        df["age"], bins=AGE_BAND_BINS, labels=AGE_BAND_LABELS, right=True
    )

    # past_deals_won = previous if poutcome == "success" else 0.
    past_deals_won = np.where(
        df["poutcome"] == "success", df["previous"], 0
    ).astype("int64")

    out = pd.DataFrame()
    out["customer_id"] = [f"BNK-{i:05d}" for i in range(1, len(df) + 1)]
    out["source_dataset"] = "bank"
    out["age"] = df["age"].astype("int64")
    out["age_band"] = df["age_band"]
    out["job"] = df["job"]
    out["marital"] = df["marital"]
    out["education"] = df["education"]
    out["default"] = df["default"]
    out["housing"] = df["housing"]
    out["loan"] = df["loan"]
    out["contact"] = df["contact"]
    out["month"] = df["month"]
    out["day_of_week"] = df["day_of_week"]
    out["campaign_contacts"] = df["campaign_contacts"].astype("int64")
    out["pdays"] = df["pdays"].astype("int64")
    out["previous"] = df["previous"].astype("int64")
    out["poutcome"] = df["poutcome"]
    out["past_deals_won"] = past_deals_won
    out["converted_label"] = converted_label
    out["win_label"] = win_label

    assert "duration" not in out.columns, "duration must not leak into output"
    logger.info("bank clean: %d rows in, %d rows out", rows_in, len(out))
    return out


def prepare_retail_invoices(df: pd.DataFrame) -> pd.DataFrame:
    """Apply retail row-level drops and return cleaned invoice-level data.

    Args:
        df: Raw retail dataframe as returned by load_retail.

    Returns:
        Cleaned invoice-level dataframe with a revenue column and invoice_month.
    """
    rows_in = len(df)
    df = df.assign(revenue=df["Quantity"] * df["UnitPrice"])

    cancelled = df["InvoiceNo"].astype(str).str.startswith("C")
    n_cancelled = int(cancelled.sum())
    df = df.loc[~cancelled]
    logger.info("retail: %d cancelled invoice rows dropped", n_cancelled)

    n_missing_cid = int(df["CustomerID"].isna().sum())
    df = df.loc[df["CustomerID"].notna()]
    logger.info("retail: %d rows with missing CustomerID dropped", n_missing_cid)

    n_bad_qty = int((df["Quantity"] <= 0).sum())
    df = df.loc[df["Quantity"] > 0]
    logger.info("retail: %d rows with Quantity <= 0 dropped", n_bad_qty)

    n_bad_price = int((df["UnitPrice"] <= 0).sum())
    df = df.loc[df["UnitPrice"] > 0]
    logger.info("retail: %d rows with UnitPrice <= 0 dropped", n_bad_price)

    n_unspec = int((df["Country"] == "Unspecified").sum())
    df = df.loc[df["Country"] != "Unspecified"]
    logger.info("retail: %d rows with Country == Unspecified dropped", n_unspec)

    df["CustomerID"] = df["CustomerID"].astype("int64")
    df["invoice_month"] = df["InvoiceDate"].dt.to_period("M")
    logger.info(
        "retail invoices: %d rows in, %d rows after drops", rows_in, len(df)
    )
    return df


def clean_retail(inv: pd.DataFrame) -> pd.DataFrame:
    """Build one row per customer from cleaned retail invoices.

    Args:
        inv: Cleaned retail invoice-level dataframe from prepare_retail_invoices.

    Returns:
        Cleaned retail dataframe with one row per customer.
    """
    max_date = inv["InvoiceDate"].max()
    cutoff_date = max_date - pd.Timedelta(days=90)

    def agg_customer(g: pd.DataFrame) -> pd.Series:
        first = g["InvoiceDate"].min()
        last = g["InvoiceDate"].max()
        revenue = g["revenue"].sum()
        active_months = g["invoice_month"].nunique()
        n_purchases = g["InvoiceNo"].nunique()
        return pd.Series(
            {
                "territory": g["Country"].mode().iloc[0],
                "tenure_months": max(
                    1, int(np.ceil((last - first).days / 30))
                ),
                "total_revenue": revenue,
                "avg_monthly_spend": (
                    revenue / active_months if active_months else 0.0
                ),
                "num_purchases": n_purchases,
                "is_active": int(last >= cutoff_date),
                "first_invoice_date": first,
                "last_invoice_date": last,
                "recency_days": (max_date - last).days,
                "avg_order_value": (
                    revenue / n_purchases if n_purchases else 0.0
                ),
            }
        )

    out = inv.groupby("CustomerID").apply(agg_customer).reset_index()
    out = out.rename(columns={"CustomerID": "customer_id"})
    out["source_dataset"] = "retail"
    out["customer_id"] = [f"RET-{i:05d}" for i in range(1, len(out) + 1)]

    # Empty columns retail cannot supply (script 03 will sample them).
    empty_int = [
        "senior_citizen",
        "num_products",
        "campaign_contacts",
        "past_deals_won",
    ]
    empty_str = ["gender", "age_band", "contract_type"]
    for col in empty_int:
        out[col] = 0
    for col in empty_str:
        out[col] = ""

    col_order = [
        "customer_id",
        "source_dataset",
        "gender",
        "senior_citizen",
        "age_band",
        "territory",
        "tenure_months",
        "contract_type",
        "num_products",
        "avg_monthly_spend",
        "total_revenue",
        "num_purchases",
        "is_active",
        "campaign_contacts",
        "past_deals_won",
        "first_invoice_date",
        "last_invoice_date",
        "recency_days",
        "avg_order_value",
    ]
    out = out[col_order]

    logger.info(
        "retail clean: %d invoice rows, %d customers out",
        len(inv),
        len(out),
    )
    return out


def build_monthly_revenue(inv: pd.DataFrame) -> pd.DataFrame:
    """Build monthly revenue summary from cleaned retail invoices.

    Args:
        inv: Cleaned retail invoice-level dataframe.

    Returns:
        DataFrame with month, revenue, num_invoices, num_customers, is_partial_month.
    """
    max_date = inv["InvoiceDate"].max()
    g = (
        inv.groupby("invoice_month")
        .agg(
            revenue=("revenue", "sum"),
            num_invoices=("InvoiceNo", "nunique"),
            num_customers=("CustomerID", "nunique"),
        )
        .reset_index()
    )
    g["month"] = g["invoice_month"].dt.to_timestamp()
    g["is_partial_month"] = g["invoice_month"].dt.end_time > max_date
    g = g[["month", "revenue", "num_invoices", "num_customers", "is_partial_month"]]
    return g


def build_country_revenue(inv: pd.DataFrame) -> pd.DataFrame:
    """Build country-level revenue summary from cleaned retail invoices.

    Args:
        inv: Cleaned retail invoice-level dataframe.

    Returns:
        DataFrame with territory, map_name, revenue, num_customers, num_invoices.
    """
    g = (
        inv.groupby("Country")
        .agg(
            revenue=("revenue", "sum"),
            num_customers=("CustomerID", "nunique"),
            num_invoices=("InvoiceNo", "nunique"),
        )
        .reset_index()
    )
    g = g.rename(columns={"Country": "territory"})
    g["map_name"] = g["territory"].map(COUNTRY_NAME_FIXES).fillna(g["territory"])
    g = g[["territory", "map_name", "revenue", "num_customers", "num_invoices"]]
    return g


def write_outputs(
    telco: pd.DataFrame,
    bank: pd.DataFrame,
    retail: pd.DataFrame,
    monthly: pd.DataFrame,
    country: pd.DataFrame,
) -> None:
    """Write all processed CSVs and seeded samples.

    Args:
        telco, bank, retail: Cleaned customer-level dataframes.
        monthly: Monthly revenue summary.
        country: Country revenue summary.
    """
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)

    telco.to_csv(TELCO_CLEAN, index=False)
    bank.to_csv(BANK_CLEAN, index=False)
    retail.to_csv(RETAIL_CLEAN, index=False)
    monthly.to_csv(RETAIL_MONTHLY, index=False)
    country.to_csv(RETAIL_COUNTRY, index=False)

    telco.sample(n=SAMPLE_ROWS, random_state=RANDOM_SEED).to_csv(
        SAMPLES_DIR / "telco_sample.csv", index=False
    )
    bank.sample(n=SAMPLE_ROWS, random_state=RANDOM_SEED).to_csv(
        SAMPLES_DIR / "bank_sample.csv", index=False
    )
    retail.sample(n=SAMPLE_ROWS, random_state=RANDOM_SEED).to_csv(
        SAMPLES_DIR / "retail_sample.csv", index=False
    )

    logger.info("wrote processed CSVs and samples to %s", PROCESSED_DIR)


def run_asserts(
    telco: pd.DataFrame,
    bank: pd.DataFrame,
    retail: pd.DataFrame,
    raw_telco_rows: int,
) -> bool:
    """Run validation asserts on all cleaned outputs.

    Args:
        telco, bank, retail: Cleaned dataframes.
        raw_telco_rows: Row count of the raw telco file.

    Returns:
        True if all asserts pass.
    """
    ok = True

    # No duration in bank output.
    if "duration" in bank.columns:
        logger.error("ASSERT FAIL: duration present in bank output")
        ok = False

    # Labels only 0/1 where present.
    for df, label_cols in [
        (telco, ["churn_label"]),
        (bank, ["converted_label", "win_label"]),
    ]:
        for col in label_cols:
            vals = set(df[col].dropna().unique())
            if not vals.issubset({0, 1}):
                logger.error(
                    "ASSERT FAIL: %s has non-0/1 values: %s", col, vals
                )
                ok = False

    # No nulls in customer_id, source_dataset, or label columns.
    for df, label_cols in [
        (telco, ["churn_label"]),
        (bank, ["converted_label", "win_label"]),
        (retail, []),
    ]:
        required = ["customer_id", "source_dataset"] + label_cols
        for col in required:
            if df[col].isna().any():
                logger.error("ASSERT FAIL: nulls in %s", col)
                ok = False

    # Unique customer_id per file.
    for name, df in [("telco", telco), ("bank", bank), ("retail", retail)]:
        if df["customer_id"].duplicated().any():
            logger.error("ASSERT FAIL: duplicate customer_id in %s", name)
            ok = False

    # Telco rows == raw row count.
    if len(telco) != raw_telco_rows:
        logger.error(
            "ASSERT FAIL: telco rows %d != raw rows %d",
            len(telco),
            raw_telco_rows,
        )
        ok = False

    return ok


def main() -> None:
    """Run the full cleaning pipeline and print a cleaning report.

    Exits non-zero if any validation assert fails.
    """
    setup_logging()
    start = time.time()

    # Load raw (prints real columns, dtypes, row counts before cleaning).
    raw_telco = load_telco()
    raw_bank = load_bank()
    raw_retail = load_retail()

    # Clean.
    telco = clean_telco(raw_telco)
    bank = clean_bank(raw_bank)
    retail_inv = prepare_retail_invoices(raw_retail)
    retail = clean_retail(retail_inv)
    monthly = build_monthly_revenue(retail_inv)
    country = build_country_revenue(retail_inv)

    # Write.
    write_outputs(telco, bank, retail, monthly, country)

    # Validate.
    ok = run_asserts(telco, bank, retail, len(raw_telco))

    runtime = time.time() - start
    logger.info(
        "cleaning report: telco=%d bank=%d retail=%d customers",
        len(telco),
        len(bank),
        len(retail),
    )
    logger.info("total runtime: %.2f seconds", runtime)

    if not ok:
        logger.error("validation failed — see errors above")
        sys.exit(1)

    logger.info("all validation asserts passed")


if __name__ == "__main__":
    main()