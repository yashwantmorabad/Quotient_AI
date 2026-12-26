# Walkthrough — SalesCopilot AI (Quotient_AI)

Plain-language explanation of every script and page, written so you can describe
the project in interviews. Everything here is **synthetic / proxy**: customers
are generated, models train on public datasets, and numbers are illustrative —
not real business predictions.

## The big picture
SalesCopilot AI is a free, 10-page Streamlit app that shows what an AI sales
copilot could look like: score leads, flag churn risk, forecast revenue, map
revenue by country, and draft emails / objection replies / call summaries with a
language model. It runs entirely offline except for the four "copilot" pages,
which call the free Groq API.

There are two halves:
1. **Offline pipeline** (`01` → `02` → `03` → `04`) cleans public data, trains
   models, builds a synthetic customer base and pre-scores it. Run once locally.
2. **Streamlit app** (`app.py` + `pages/`) only loads the pre-built artifacts and
   calls Groq for the copilot pages. It never trains.

---

## The pipeline scripts (run locally, in order)

### `01_clean_data.py`
Downloads/reads the three raw datasets and cleans them into `data/processed/`:

- **Telco churn** — coerces the 11 blank `TotalCharges` values to NaN and imputes
  them (`MonthlyCharges × tenure`), builds the churn label (`Churn == Yes`) and
  `is_active = not churned`. Important: `is_active` is **never** used as a churn
  feature (that would be cheating — it directly encodes the target).
- **Bank marketing** — reads the semicolon file, drops `duration` first
  (target leakage — you only know call length *after* the call), drops duplicates
  and the macro/economy columns, and turns `y` into `converted_label` /
  `win_label` (a term-deposit proxy for deal conversion).
- **Online retail** — drops cancelled invoices (`InvoiceNo` starting with "C"),
  rows with missing `CustomerID`, bad quantities/prices, and `Country =
  "Unspecified"`. Aggregates to one row per customer and builds:
  - `telco_clean.csv`, `bank_clean.csv`, `retail_clean.csv`
  - `retail_monthly_revenue.csv` (with `is_partial_month` — data ends mid-Dec 2011)
  - `retail_country_revenue.csv` (with `map_name` for the map)
  - small 300-row samples in `data/processed/samples/` (the only processed files committed)

### `02_train_models.py`
Trains three scikit-learn tree models (RandomForest; HistGradientBoosting is
blocked in this environment — see docs/DECISION.md ADR-12):

- **Churn** (Telco), **lead** (Bank), **win/loss** (Bank `y` as proxy).
- Stratified train/hold-out split before any metric, seed 42.
- Each model is chosen by cross-validated ROC-AUC; hold-out ROC-AUC is reported
  honestly (churn ~0.84, lead ~0.77 — lead is just under the 0.75 target and is
  reported as-is).
- SHAP explainers saved per model; forecast (Prophet, statsmodels fallback) with
  backtest MAPE saved to `models/forecast/`.
- Writes `models/metrics.json` (ROC-AUCs + forecast engine).

### `03_build_synthetic_customers.py`
Generates ~4,000 synthetic customers (ids `CUST-00001`…) by sampling realistic
distributions from the cleaned data (seeded, deterministic). Unified schema, no
labels. Output: `data/processed/synthetic_customers.csv`.

### `04_score_customers.py`
Loads the models + SHAP explainers, scores every synthetic customer and writes
the only file the app reads: `salescopilot_customers.csv` (< 5 MB, committed).
Columns: `churn_prob`, `churn_risk_band`, `lead_score`, `lead_tier`, `win_prob`,
top-3 SHAP drivers per model, `segment`, `recommended_action`. Validates no
duplicates, no label columns, scores in range, deterministic re-run.

---

## The app — login first, then 11 pages

| Page | Persona | What it does |
|---|---|---|
| **Login** | both | Branded access gate: sign-in card, one-click "Continue as demo Rep (Sam)" / "Continue as demo Manager (Maya)", demo accounts and synthetic-data note visible. |
| **0 Home** | both | Landing dashboard: hero, KPI cards from `salescopilot_customers.csv`, "what you can do" guide, synthetic-data disclaimer. |
| **1 Leads** | Rep + Manager | Leads ranked by `lead_score`, filter by segment/tier, top-driver bar per lead. |
| **2 Deals Win/Loss** | Manager | Win probability per customer with a SHAP waterfall ("what pushes this deal up/down"). |
| **3 Customers Churn** | Manager | Customers ranked by churn probability, risk band, top-3 churn drivers. |
| **4 Revenue Forecast** | Manager | Monthly revenue history, forward forecast with confidence band, backtest MAPE badge and engine used. |
| **5 Territory Map** | Manager | Country-level revenue choropleth (Folium), labelled country-level only. |
| **6 Customer DNA** | Rep + Manager | One profile combining churn risk, lead score, win probability, segment and all drivers. |
| **7 Email Generator** | Rep + Manager | Pick a customer + email type → Groq draft email (editable), "AI-generated (demo)". |
| **8 Objection Handler** | Rep + Manager | Pick/type an objection → suggested response framework (Groq). |
| **9 Call Summarizer** | Rep + Manager | Paste a transcript (or upload audio → Whisper) → summary, sentiment, next steps (Groq). Whisper is optional and degrades gracefully. |
| **10 Sales Chatbot** | Rep + Manager | Free-form chat with avatars, message bubbles, suggested-question chips and clear-chat; each question gets a compact pandas data context injected into the Groq prompt. Never sends the whole table. |

Pages 2–5 are **Manager-only**: reps who open them directly by URL see an access-denied
notice, never data. Every page calls the same `require_login()` guard from
`src/auth.py`, so the login screen is the first screen and direct URL access is
blocked.

## Access gate (demo-grade — ADR-14)

The gate is honest about what it is: a portfolio-demo access control, **not**
enterprise security.

- Passwords are stored only as bcrypt hashes (via `scripts/make_password_hash.py`),
  read from `.env` locally or Streamlit Cloud Secrets. Never plaintext, never in git,
  never logged.
- One-click demo buttons let any visitor try either persona without credentials.
- Errors are always generic; a per-session lockout with backoff triggers after 5
  failed attempts; sessions time out after 60 minutes of inactivity.
- Two roles match the PRD personas: Rep (Sam) sees Leads, Email Generator, Objection
  Handler, Call Summarizer, Sales Chatbot, Customer DNA; Manager (Maya) sees
  everything above plus Deals Win/Loss, Customers Churn, Revenue Forecast, Territory
  Map.

---

## Key design decisions (see docs/DECISION.md)
- One unified customer schema across three unrelated datasets (no fake joins).
- Customers are synthetic (ADR-2); models train on public proxy data (ADR-4).
- Bank `duration` dropped — target leakage (ADR-8).
- Groq API via a single helper `src/llm.py` with retry/backoff, caching and offline fallback (ADR-3, ADR-9).
- Precomputed scores; the app never retrains (ADR-10).
- Forecast: Prophet with statsmodels fallback (ADR-5).
- Map at country level only (ADR-7).

---

## Honesty
Every prediction and AI output carries a disclaimer. Synthetic / proxy data is
never presented as real. Real metrics are reported in `models/metrics.json` and
the README, even when they fall short of targets.
