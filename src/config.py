from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
SAMPLES_DIR = PROCESSED_DIR / "samples"

RANDOM_SEED = 42

# Raw filenames — verified against data/raw (no double extensions).
TELCO_RAW = RAW_DIR / "telco_churn.csv"
BANK_RAW = RAW_DIR / "bank_marketing.csv"
RETAIL_RAW = RAW_DIR / "online_retail.xlsx"

# Processed output filenames (exact names — Phase 2 codes against these).
TELCO_CLEAN = PROCESSED_DIR / "telco_clean.csv"
BANK_CLEAN = PROCESSED_DIR / "bank_clean.csv"
RETAIL_CLEAN = PROCESSED_DIR / "retail_clean.csv"
RETAIL_MONTHLY = PROCESSED_DIR / "retail_monthly_revenue.csv"
RETAIL_COUNTRY = PROCESSED_DIR / "retail_country_revenue.csv"

# Unified customer schema: column -> dtype (DATA_DICTIONARY.md §1).
UNIFIED_COLUMNS = {
    "customer_id": "object",
    "source_dataset": "object",
    "gender": "object",
    "senior_citizen": "int64",
    "age_band": "object",
    "territory": "object",
    "tenure_months": "int64",
    "contract_type": "object",
    "num_products": "int64",
    "avg_monthly_spend": "float64",
    "total_revenue": "float64",
    "num_purchases": "int64",
    "is_active": "int64",
    "campaign_contacts": "int64",
    "past_deals_won": "int64",
    "churn_label": "int64",
    "converted_label": "int64",
    "win_label": "int64",
}

# Age bands (pd.cut with these bins + right=True gives 18-30, 31-45, 46-60, 60+).
AGE_BAND_BINS = [17, 30, 45, 60, 120]
AGE_BAND_LABELS = ["18-30", "31-45", "46-60", "60+"]

# Telco contract values -> unified contract_type names.
CONTRACT_MAP = {
    "Month-to-month": "month-to-month",
    "One year": "annual",
    "Two year": "long-term",
}

SAMPLE_ROWS = 300

# Folium country-name fixes (only known mismatches; others flagged as TODO).
COUNTRY_NAME_FIXES = {"EIRE": "Ireland"}

# Columns the churn/lead/win models are allowed to use as inputs.
# Labels and leakage columns are deliberately excluded (see LEAKAGE_COLUMNS).
TELCO_FEATURES = [
    "gender", "senior_citizen", "tenure_months", "contract_type",
    "num_products", "avg_monthly_spend", "total_revenue",
    "partner", "dependents", "phone_service", "multiple_lines",
    "internet_service", "online_security", "online_backup",
    "device_protection", "tech_support", "streaming_tv",
    "streaming_movies", "paperless_billing", "payment_method",
]

BANK_FEATURES = [
    "age", "age_band", "job", "marital", "education", "default",
    "housing", "loan", "contact", "month", "day_of_week",
    "campaign_contacts", "pdays", "previous", "poutcome",
    "past_deals_won",
]

# Target column per model task.
TARGETS = {"churn": "churn_label", "lead": "converted_label", "win": "win_label"}

# Columns that must never be features because they leak the target or are the
# label itself. For Telco, is_active = (Churn == "No") so it directly encodes
# the target — keeping it as a feature would let the model cheat (data leakage).
LEAKAGE_COLUMNS = {
    "churn": ["is_active", "churn_label"],
    "lead": ["converted_label"],
    "win": ["win_label"],
}