# Architecture — SalesCopilot AI (Quotient_AI)

**Related docs:** [PRD.md](PRD.md) · [DECISION.md](DECISION.md) · [DATA_DICTIONARY.md](DATA_DICTIONARY.md) · [RULES.md](RULES.md)

---

## 1. System Overview

SalesCopilot AI has two halves:

1. **Offlien pipeline** (run on your machine, not in the app): four numbered scripts clean 
three public datasets, train tree models, generate synthetic customers, adn pre-score
them into one CSV.
2. **Onilne app** (Steamlit): reads only pre-built artifacts - models from `models/` and
`dalescopilot_customer.csv` - and calls the **Groq API** for the four copilot pages.
The app **never trains models** and **never touches `data/raw/`**.

This split keeps the developed app fast, small, and free: Streamlit community cloud only 
needs to download a few MB of artifacts and one Python process.

## 2. Pipeline Diagram

```mermaid
flowchart TD
    subgraph RAW["data/raw  (gitignored)"]
        T["telco_churn.csv"]
        B["bank_marketing.csv  (sep=';')"]
        R["online_retail.xlsx"]
    end

    subgraph S1["01_clean_data.py"]
        C1["clean + unify schema<br/>(drop 'duration', fix TotalCharges,<br/>remove cancelled invoices)"]
    end

    subgraph PROC["data/processed  (samples committed)"]
        P1["telco_clean.csv"]
        P2["bank_clean.csv"]
        P3["retail_clean.csv"]
    end

    subgraph S2["02_train_models.py"]
        M1["churn model (Telco)"]
        M2["lead model (Bank)"]
        M3["win/loss model"]
        M4["revenue forecast<br/>(Prophet → statsmodels fallback)"]
    end

    subgraph MODELS["models/  (committed)"]
        A1["*.joblib + preprocessors<br/>+ metrics.json"]
    end

    S3["03_build_synthetic_customers.py"] --> SC["synthetic customers<br/>(unified schema)"]
    S4["04_score_customers.py"]
    CSV["salescopilot_customers.csv<br/>(pre-scored, committed)"]

    RAW --> S1 --> PROC
    P1 --> M1
    P2 --> M2
    P2 --> M3
    P3 --> M4
    M1 & M2 & M3 & M4 --> A1
    P1 & P2 & P3 --> S3
    A1 --> S4
    SC --> S4
    S4 --> CSV

    subgraph APP["Streamlit app  (app.py + pages/)"]
        UI["10 pages"]
    end

    CSV --> UI
    A1 --> UI
    GROQ["Groq API<br/>(Llama 3, free tier)"] -.->|"copilot pages only"| UI
```

## 3. Folder Structure

```
Quotient_AI/
├── data/
│   ├── raw/                      # original downloads — NOT committed
│   └── processed/                # cleaned datasets — small samples committed
├── models/                       # trained artifacts — committed
├── .streamlit/
│   └── config.toml               # theme (Inter, blue primary) + toolbarMode=viewer
├── scripts/
│   └── make_password_hash.py     # prints a bcrypt hash for a typed password (ADR-14)
├── src/
│   ├── __init__.py
│   ├── auth.py                   # demo-grade access gate: require_login(roles=…) (ADR-14)
│   ├── config.py                 # paths, seed, default model name, .env loading
│   ├── llm.py                    # single Groq helper for ALL copilot pages
│   ├── plotting.py               # shared Plotly/Folium chart builders
│   └── ui.py                     # design system: CSS, KPI cards, badges, footer (ADR-15)
├── pages/                        # Streamlit multi-page app (each calls require_login)
│   ├── 0_Home.py                 # landing dashboard (hero, KPIs, page guide)
│   ├── 1_Leads.py
│   ├── 2_Deals_Win_Loss.py
│   ├── 3_Customers_Churn.py
│   ├── 4_Revenue_Forecast.py
│   ├── 5_Territory_Map.py
│   ├── 6_Customer_DNA.py
│   ├── 7_Email_Generator.py
│   ├── 8_Objection_Handler.py
│   ├── 9_Call_Summarizer.py
│   └── 10_Sales_Chatbot.py
├── app.py                        # entry point: login gate, branded sidebar nav
├── 01_clean_data.py
├── 02_train_models.py
├── 03_build_synthetic_customers.py
├── 04_score_customers.py
├── requirements.txt
├── .env.example                  # GROQ_API_KEY, GROQ_MODEL
└── docs/
```
## 4. Components

| Component | Owns | Key rules |
|-----------|------|-----------|
| **Data layer** (`01_clean_data.py`) | Parse each raw file (Bank is `sep=';'`; Retail is `.xlsx` via openpyxl), apply per-dataset cleaning (DATA_DICTIONARY.md §Cleaning), map all three into the **unified customer schema**, write `data/processed/*.csv` | Drop Bank `duration` (leakage); drop Retail invoices starting with `"C"` and rows with missing CustomerID; write **samples only** to git |
| **ML layer** (`02_train_models.py`) | Trains churn (Telco), lead (Bank), win/loss models with scikit-learn tree models; computes SHAP explainers; saves models + preprocessors + `metrics.json` to `models/` | Seed = 42; train/hold-out split before any metric; log ROC-AUC per model |
| **Forecasting** (in `02`) | Monthly revenue from retail invoices; Prophet first, **statsmodels fallback** if Prophet is unavailable or fails | Save forecast + backtest MAPE to `models/forecast/` |
| **Synthetic generator** (`03_build_synthetic_customers.py`) | Builds the unified synthetic customer table by sampling realistic value distributions from the three cleaned datasets (see DECISION.md §2) | Seeded; no real IDs; output feeds `04` |
| **Scoring** (`04_score_customers.py`) | Loads models from `models/`, applies preprocessors, writes `churn_prob`, `lead_score`, `win_prob`, drivers, and segments into `salescopilot_customers.csv` | Deterministic; committed CSV is what the app reads |
| **LLM helper** (`src/llm.py`) | The **only** module that talks to Groq: reads `GROQ_API_KEY`/`GROQ_MODEL` from env, builds prompts, sends chat requests, retries on 429/5xx with backoff, caches responses | No keys or model names hardcoded anywhere else; all 4 copilot pages import this |
| **Auth gate** (`src/auth.py`) | Demo-grade access gate (ADR-14): `require_login(roles=…)`, bcrypt-hashed passwords from env/secrets, constant-time verification, per-session lockout, 60-min timeout, demo buttons, role-based page visibility | Called at the top of `app.py` and every page; no auth logic duplicated in pages |
| **Design system** (`src/ui.py`, `.streamlit/config.toml`) | One palette, Inter font, light/dark theme, KPI cards, section cards, badges, empty/error states, AI label, footer disclaimer | Injected on every page via `inject_css()` |
| **Streamlit app** (`app.py` + `pages/`) | Login gate first, then branded `st.navigation` (grouped, role-based), cached artifact load, honesty disclaimer | No training, no writes to `data/`; every prediction page shows top drivers |

## 5. Data flow

**Offline (once, locally):** `data/raw → 01 → data/processed → 02 → models/` and
`data/processed → 03 → synthetic customers → 04 (+ models) → salescopilot_customers.csv`.

**Online (every app session):**
1. `app.py` loads `salescopilot_customers.csv` and `models/*` (cached — see §7).
2. Predictive pages filter/slice the pre-scored CSV and render Plotly/Folium views; SHAP
   values are read from saved explainers, not recomputed.
3. Copilot pages assemble a prompt = system persona + user request + **data context**
   (pandas aggregates/rows from the pre-scored CSV) + chat history, then call `src/llm.py`.
4. The Groq response is displayed with an *AI-generated (demo)* label.

## 6. Model Artifacts & How the App Loads Them

`models/` contents (all committed):

| File | Produced by | Consumed by |
|------|-------------|-------------|
| `churn_model.joblib`, `churn_preprocessor.joblib` | `02` | Churn page, `04` |
| `lead_model.joblib`, `lead_preprocessor.joblib` | `02` | Leads page, `04` |
| `winloss_model.joblib`, `winloss_preprocessor.joblib` | `02` | Win/Loss page, `04` |
| `shap_*.pkl` (SHAP explainers/values per model) | `02` | SHAP waterfall/bar views |
| `forecast/forecast.csv`, `forecast/backtest_mape.json` | `02` | Revenue Forecast page |
| `metrics.json` (ROC-AUC per model) | `02` | "Model info" expander on each page |
| `../salescopilot_customers.csv` | `04` | every predictive page |

Loading pattern in the app:

```python
@st.cache_resource(show_spinner="Loading models…")
def load_models():
    return joblib.load(config.MODELS_DIR / "churn_model.joblib"), ...

@st.cache_data(show_spinner="Loading customers…")
def load_customers() -> pd.DataFrame:
    return pd.read_csv(config.CUSTOMERS_CSV)
```

If an artifact is missing, pages render `st.error("Run scripts 01–04 first — see README")`
instead of crashing. TODO: (finalize exact artifact filenames when 02 is written)

## 7. Error Handling & Caching Strategy

| Concern | Strategy |
|---------|----------|
| Model/CSV load cost | `st.cache_resource` for joblib/SHAP objects (loaded once per process); `st.cache_data` for the customers CSV |
| Groq rate limit (HTTP 429) | `src/llm.py` retries with exponential backoff (2 retries), then surfaces a friendly warning |
| Repeated identical prompts | LLM responses cached (keyed by prompt + model name) so demo replays don't burn quota |
| Missing `GROQ_API_KEY` | Copilot pages show setup instructions (`copy .env.example .env`) instead of failing |
| Groq outage / final failure | Page shows a pre-written example output labeled "sample (offline mode)" |
| Prophet install/fit failure | Caught in `02`; falls back to statsmodels and logs which engine was used |
| Dirty input data | Cleaning rules in `01` are defensive (coerce, drop, log counts); cleaning report printed at end of run |
| Logging | Scripts print concise progress + final summary (rows in/out, metrics); no debug prints left in app code |

## 8. Deployment Architecture

- **Host:** Streamlit Community Cloud, deployed straight from the GitHub repo (`main` branch).
- **Secrets:** locally in `.env` (gitignored). On Streamlit Cloud, `GROQ_API_KEY` /
  `GROQ_MODEL` are set in the app's *Secrets* (TOML); `src/config.py` reads env vars and
  falls back to `st.secrets` when running on the cloud. `.env.example` documents both.
- **Repo size discipline:** `data/raw/` is gitignored; only cleaned **samples**, `models/`,
  and `salescopilot_customers.csv` are committed — keeps the cloud build fast and clone light.
- **Startup:** the cloud app only loads artifacts (§6) — no pip-time model training, no
  raw-data parsing — so cold start stays within the free-tier resource limits.
- **TODO:** (add the deployed URL + a demo GIF once the first deployment succeeds)