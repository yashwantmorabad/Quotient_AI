# SalesCopilot AI (Quotient_AI)

A full AI sales-copilot demo on **$0 of infrastructure**: 11 Streamlit pages
(login + 10 dashboard pages), an offline ML pipeline, synthetic customers, and the
free Groq API. Deployable on Streamlit Community Cloud.

> **Honesty:** every customer, score and prediction is **synthetic** and every
> model is trained on **public proxy datasets** (telco churn, bank term-deposit
> marketing, e-commerce retail). Results are illustrative — **not real business
> predictions**. Every prediction/AI output carries a disclaimer, and true
> metrics are reported below even when they fall short of target.

## Access gate — first screen (demo-grade)

The app opens on a branded **login page** when nobody is signed in. It is a
demo-grade access gate (docs/DECISION.md ADR-14), **not enterprise security**:
passwords are stored only as bcrypt hashes (never plaintext, never in git, never
logged), errors never reveal whether a username exists, repeated failures trigger a
per-session lockout, and sessions time out after 60 minutes of inactivity.

Two roles match the PRD personas:

| Persona | Username | Pages |
|---|---|---|
| **Rep (Sam)** | `sam` | Leads, Customer DNA, Email Generator, Objection Handler, Call Summarizer, Sales Chatbot |
| **Manager (Maya)** | `maya` | Everything above + Deals Win/Loss, Customers Churn, Revenue Forecast, Territory Map |

Manager-only pages are hidden from reps **and** blocked if opened directly by URL.

### Try it without credentials
On the login page, click **"Continue as demo Rep (Sam)"** or **"Continue as demo
Manager (Maya)"** — one-click, no password. The demo accounts and the
synthetic-data note are shown on the login page.

### Real credentials (owner action)
Generate a bcrypt hash with `scripts/make_password_hash.py`, then set
`AUTH_REP_PASSWORD_HASH` / `AUTH_MANAGER_PASSWORD_HASH` (and optional usernames)
in `.env` locally or in Streamlit Cloud Secrets. See docs/DEPLOY.md.

> ⚠️ This gate is **demo-grade only**: no MFA, no password reset, no cross-session
> rate limiting, no signed session cookies. Do not use it to protect real data.

## What it does — the 10 dashboard pages

| Page | Persona | What it does |
|---|---|---|
| 0 Home | both | Landing: hero, KPI cards from `salescopilot_customers.csv`, page guide |
| 1 Leads | Rep + Manager | Rank leads by score; filter by segment/tier; top-3 drivers per lead |
| 2 Deals Win/Loss | Manager | Win probability + SHAP waterfall per deal |
| 3 Customers Churn | Manager | Customers ranked by churn risk with top-3 drivers |
| 4 Revenue Forecast | Manager | Monthly revenue history, forecast with confidence band, backtest MAPE |
| 5 Territory Map | Manager | Country-level revenue choropleth (country-level only) |
| 6 Customer DNA | Rep + Manager | One profile: churn, lead score, win chance, segment, action |
| 7 Email Generator | Rep + Manager | Groq-drafted follow-up / proposal / check-in email |
| 8 Objection Handler | Rep + Manager | Response framework for a picked/typed objection |
| 9 Call Summarizer | Rep + Manager | Transcript paste (or optional audio) → summary, sentiment, next steps |
| 10 Sales Chatbot | Rep + Manager | Chat-styled free-form chat with injected pandas data context (no RAG) |

## The pipeline (run once locally)

```cmd
venv\Scripts\python.exe 01_clean_data.py      # clean → data/processed/
venv\Scripts\python.exe 02_train_models.py   # train + SHAP + forecast → models/
venv\Scripts\python.exe 03_build_synthetic_customers.py   # ~4,000 synthetic customers
venv\Scripts\python.exe 04_score_customers.py  # score → salescopilot_customers.csv
streamlit run app.py
```

- `01` cleans telco/bank/retail (drops Bank `duration` leakage, fixes Telco
  `TotalCharges` blanks, drops cancelled retail invoices).
- `02` trains RandomForest models for churn / lead / win (cross-validated ROC-AUC),
  saves SHAP explainers, and builds the revenue forecast (Prophet → statsmodels
  fallback) with backtest MAPE.
- `03` builds the synthetic customer base (seeded, deterministic).
- `04` pre-scores every customer; the app never trains or re-scores.

## Model metrics (hold-out, honest)

| Task | ROC-AUC | Target | Engine / notes |
|---|---|---|---|
| Churn (Telco) | ~0.84 | ≥ 0.80 | ✅ met |
| Lead (Bank `y` proxy) | ~0.77 | ≥ 0.75 | ~met, reported as-is |
| Win/loss (Bank `y` proxy) | ~0.77 | — | same proxy as lead |
| Revenue forecast | — | — | Prophet, backtest MAPE ~36% |

See `models/metrics.json` for exact numbers and the forecast engine used.

## Stack (all free)
Streamlit · scikit-learn · SHAP · Prophet / statsmodels · Plotly · Folium ·
Groq API · **bcrypt** (demo-grade access gate). **No LangChain, no vector store,
no paid APIs.** The chatbot calls Groq directly with a compact pandas data
context injected into the prompt.

## Key decisions (docs/DECISION.md)
- Unified customer schema across three unrelated datasets (no fabricated joins).
- Synthetic customers (~4,000, seeded) — no real data, no privacy risk.
- Bank `duration` dropped before training (target leakage, ADR-8).
- Groq through one helper (`src/llm.py`) with retry/backoff, response caching
  and an offline-mode fallback.
- Precomputed scores; app only loads artifacts (cold load < 10 s target).
- Map at country level only (the data supports nothing finer).
- Demo-grade access gate: bcrypt hashes, per-session lockout, 60-min timeout,
  one-click demo buttons (ADR-14). Shared design system: one palette, Inter font,
  light/dark theme (ADR-15).

## Screenshots
See `docs/screenshots/` (login, home, Leads, Churn, Chatbot; desktop + phone).

## Quick start
```cmd
# activate the venv, then:
venv\Scripts\python.exe 01_clean_data.py
venv\Scripts\python.exe 02_train_models.py
venv\Scripts\python.exe 03_build_synthetic_customers.py
venv\Scripts\python.exe 04_score_customers.py
streamlit run app.py
```
The app needs `salescopilot_customers.csv` and `models/` (produced above).
Without them, pages show "Run scripts 01–04 first". The login page shows first.

## Copilot (Groq) setup
Copy `.env.example` to `.env` and add your Groq API key (free at
https://console.groq.com). `.env` is gitignored — never commit it. On Streamlit
Community Cloud, set `GROQ_API_KEY` / `GROQ_MODEL` as app Secrets instead.
Without a key, copilot pages show an offline sample instead of crashing.

## Deployment
See `docs/DEPLOY.md` for click-by-click Streamlit Community Cloud steps.
See `docs/WALKTHROUGH.md` for a plain-language explanation (interview-ready).

## Docs
- `docs/PRD.md`, `docs/ARCHITECTURE.md`, `docs/DECISION.md` (ADRs),
  `docs/DATA_DICTIONARY.md`, `docs/RULES.md`, `docs/TASKS.md`
- `docs/DEMO_PROMPTS.md`, `docs/WALKTHROUGH.md`, `docs/DEPLOY.md`,
  `docs/BLOG_OUTLINE.md`, `docs/DEMO_SCRIPT.md`

## Tests
`pytest` (67 tests: pipeline smoke tests, auth guard on every page, role-based
page visibility, bad-password path, lockout, demo buttons, bcrypt verification,
no plaintext credentials). `pytest` passes and AppTest renders every page twice
(logged out + as each role) with zero exceptions.
