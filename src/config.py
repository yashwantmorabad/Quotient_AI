import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
SAMPLES_DIR = PROCESSED_DIR / "samples"

RANDOM_SEED = 42

# Raw filenames — verified against data/raw (files carry a .csv.csv /
# .csv.xlsx double extension as downloaded; see DATA_DICTIONARY.md §7).
TELCO_RAW = RAW_DIR / "telco_churn.csv.csv"
BANK_RAW = RAW_DIR / "bank_marketing.csv.csv"
RETAIL_RAW = RAW_DIR / "online_retail.csv.xlsx"

# Processed output filenames (exact names — Phase 2 codes against these).
TELCO_CLEAN = PROCESSED_DIR / "telco_clean.csv"
BANK_CLEAN = PROCESSED_DIR / "bank_clean.csv"
RETAIL_CLEAN = PROCESSED_DIR / "retail_clean.csv"
RETAIL_MONTHLY = PROCESSED_DIR / "retail_monthly_revenue.csv"
RETAIL_COUNTRY = PROCESSED_DIR / "retail_country_revenue.csv"

# Model artifacts directory (written by 02, read by 04 and the app).
MODELS_DIR = ROOT / "models"
# Pre-scored customer table (written by 04, read by every app page).
CUSTOMERS_CSV = ROOT / "salescopilot_customers.csv"
# Intermediate synthetic table (written by 03, read by 04; gitignored).
SYNTHETIC_CUSTOMERS = PROCESSED_DIR / "synthetic_customers.csv"

# Default Groq model id. Override with the GROQ_MODEL env var.
# Verified against Groq docs (console.groq.com/docs/models) on 2026-12-26:
# llama-3.3-70b-versatile is deprecated (shutdown 2026-08-16); use a current
# production model such as openai/gpt-oss-20b.
DEFAULT_GROQ_MODEL = "openai/gpt-oss-20b"

# LLM provider selection: "groq" (default) or "nvidia". Override with the
# LLM_PROVIDER env var. src/llm.py is the only module that talks to the LLM.
LLM_PROVIDER = os.environ.get("LLM_PROVIDER", "groq").strip().lower()

# Default model per provider — overridable via GROQ_MODEL / NVIDIA_MODEL env var.
DEFAULT_GROQ_MODEL = "openai/gpt-oss-20b"
DEFAULT_NVIDIA_MODEL = "nvidia/nemotron-3.5-super-vl-120b-a12b"

# NVIDIA API base (OpenAI-compatible endpoint).
NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"

# Churn risk band thresholds on churn_prob (0-1).
CHURN_LOW = 0.33
CHURN_HIGH = 0.66

# Lead tier thresholds on lead_score (0-100).
LEAD_TIER_A = 80
LEAD_TIER_B = 50

# Unified customer schema: column -> dtype (DATA_DICTIONARY.md §1).
# The schema is the UNION of the core identity/behavior fields and every column
# the models use as a feature, so that one synthetic table is scoreable by all
# three models (ADR-1). Label columns live in LABEL_COLUMNS, not here.
UNIFIED_COLUMNS = {
    # Identity / provenance.
    "customer_id": "object",
    "source_dataset": "object",
    # Demographics.
    "gender": "object",
    "senior_citizen": "int64",
    "age": "int64",
    "age_band": "object",
    "territory": "object",
    # Relationship / value behavior.
    "tenure_months": "int64",
    "contract_type": "object",
    "num_products": "int64",
    "avg_monthly_spend": "float64",
    "total_revenue": "float64",
    "num_purchases": "int64",
    "is_active": "int64",
    # Bank campaign behavior.
    "campaign_contacts": "int64",
    "past_deals_won": "int64",
    # Telco service features (used by the churn model).
    "partner": "object",
    "dependents": "object",
    "phone_service": "object",
    "multiple_lines": "object",
    "internet_service": "object",
    "online_security": "object",
    "online_backup": "object",
    "device_protection": "object",
    "tech_support": "object",
    "streaming_tv": "object",
    "streaming_movies": "object",
    "paperless_billing": "object",
    "payment_method": "object",
    # Bank campaign features (used by the lead / win models).
    "job": "object",
    "marital": "object",
    "education": "object",
    "default": "object",
    "housing": "object",
    "loan": "object",
    "contact": "object",
    "month": "object",
    "day_of_week": "object",
    "pdays": "int64",
    "previous": "int64",
    "poutcome": "object",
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
# Number of synthetic customers to generate (DATA_DICTIONARY: 3,000-5,000).
N_CUSTOMERS = 4000

# Folium country-name fixes applied before joining to the world GeoJSON.
# Channel Islands, European Community, Bahrain and Singapore do not resolve in
# the committed GeoJSON and are listed as unresolved on the map page.
COUNTRY_NAME_FIXES = {"EIRE": "Ireland", "RSA": "South Africa", "USA": "United States of America"}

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

# Label columns exist only in training files (data/processed/) and must NEVER
# appear in the synthetic/ app CSV (DATA_DICTIONARY.md §1, §3).
LABEL_COLUMNS = ["churn_label", "converted_label", "win_label"]

# Columns that must never be features because they leak the target or are the
# label itself. For Telco, is_active = (Churn == "No") so it directly encodes
# the target — keeping it as a feature would let the model cheat (data leakage).
LEAKAGE_COLUMNS = {
    "churn": ["is_active", "churn_label"],
    "lead": ["converted_label"],
    "win": ["win_label"],
}