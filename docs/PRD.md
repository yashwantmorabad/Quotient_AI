# PRD - salesCopilot AI (Quotient_AI)

**Version:** 0.1 · **Status:** Draft · **Owner:** TODO: (your name)
**Related docs:** [ARCHITECTURE.md](ARCHITECTURE.md) · [TASKS.md](TASKS.md) · [DATA_DICTIONARY.md](DATA_DICTIONARY.md)

---

## 1. Problem Statement

Salespeople lose selling time to admit and guesswork:

- They don't know **which leads to call first** - lists are ranked by gut feel.
- They can't tell **which deals are slipping** or *why* , until it's too late.
-Churn risk is discovered **when the customer already left**.
-Forecasting is a spreadsheet exercise that is wrong more often than right.
- Writing follow-up emails, preparing objection responses, and summarizing calls
  eats **hours every week**.

Enterprise tools (Salesforce Einstein, Gong, Clari) solve parts of this , but they
are expensive, require CRM integrstion, and real customer data. SalesCopilot AI
demonstrate the **full copilot experience with $0 of infrastructure** using free 
public dataset, a sythetic customer base, and a free LLM API.

> **Honesty note (applies to this whole PRD):** customer are synthetic and models 
> are trained on public proxy dataset (telco churn, bank term-deposit marketing,
> e-commerce retail). The product demonstrates *how* an AI sales copilot works;
> its number are illustrative, not real business prediction.

## 2. Target Users

| Persona | Profile | Needs | Pages used most |
|---------|---------|-------|-----------------|
| **Sales Rep (Sam)** | Sells daily, works from a lead list, hates admin | Know who to contact first, draft emails fast, prep
for objections, review calls quickly | Leads, Email Generator, Objection Handler, Call Summerizer, Sales Chatbot |
| **Sales Manager (Maya)** | Runs the team, reports upward |See pipeline health, churn risk, revenue forecast, territory 
performance  at a glance | Deals Win/Loss, Customers Churn, Revenue Forecast, Territory Map, Customer DNA |

## 3. Goals & Non-Goals 

### Goals
1. Predict, per customer: **churn probability**, **lead score**, **deal win probability** - each with an explanation (SHAP).
2. Forecast **monthly revenue** with an honest error band.
3. Show revenue **geography** (country level) on an interactive map.
4. Give an **360° "Customer DNA" view** combining all predictions.
5. Generate emails, objection responses, and call summaries vai the **Groq API (Llama 3, free tier)**.
6. Answer free-form question about the sales data in a **chat backed directly by the Groq API**, with a summary of the
customer data injected into the promt.
7. Load fast, run free: pre-trained models + pre-scored CSV, no retraining in the app.

### Non-Goals
- ❌ Real CRM integration (Salesforce/HubSpot) or ingestion of real customer data.
- ❌ Production accuracy — models use proxy datasets; results are a demo.
- ❌ Enterprise authentication/authorization (SSO, MFA, password reset, row-level
  security). A **demo-grade access gate** (ADR-14) is in scope: bcrypt-hashed demo
  credentials plus one-click "Continue as demo Rep/Manager" buttons, two roles
  (Rep Sam / Manager Maya), per-session lockout and a 60-minute timeout. It keeps
  casual visitors out; it is not enterprise security and is stated as such.
- ❌ Retraining or fine-tuning models from the dashboard.
- ❌ Real-time (streaming) data; everything is batch-generated offline.

### Scope addition (v1, ADR-14)
**In scope:** demo-grade login page as the first screen, role-based page
visibility and direct-URL blocking, a shared design system (one palette, one font,
light/dark theme), polished KPI/tables/charts across all pages, chat-styled Sales
Chatbot, and a synthetic-data honesty disclaimer on every page.

## 4. User Stories (per page)

### Predictive analytis
| Page | User story |
|------|------------|
| **Leads** | As Sam, I see leads ranked by score so I can call the top 10 first. I can filter by segment and see what drives
each score. |
| **Deaks Win/Loss** | As Maya, I pick a deat and see win probability **plus SHAP waterfall** ("tenure low, past deals  lost →
risky"), so coaching is concrete. |
| **Customers Churn** | As Maya, I see customers sorted by churn risk with the top 3 risk  drivers each, so retention calls go 
to the right prople. |
| **Revenue Forecast** | As Maya, I see next-month/quarter revenue with a confidence band and MAPE of the backtest, so I can 
set targets I trust. |
| **Territory Map** | As Maya, I see a country-level map of revenue so I know where to focus. |
| **Customer DNA** | As Sam, before a call I open one profile and see demographics,  churn risk, lead score, and win chance on 
one screen. |

### AI copilot (Groq API)
| Page | User story |
|------|------------|
| **Email Generator** | As Sam, I pick a customer + email type (follow-up, proposal, check-in) and get a ready-to-send draft
I can edit and copy.
| **Objection Handler** | As Sam, I pick or type an objection ("too expensive") and get a suggested response framework. |
sentiment, and next steps. |
| **Call Summerizer** | As Sam, I paste a call transcript (or upload audio → Whisper transcription) and get a summary,
sentiment, and next steps, |
| **Sales Chatbot** | As Maya, I asl "Which customer have the highest churn risk?" in a chat box and get an answer computed
from the customer-data summary injected into  the prompt, |

## 5. Functional Requirements

**FR-1 - Data & scoring**
- FR-1.1: Pipeline scripts `01_clean_data.py` → `02_train_models.py` → `03_build_synthetic_customers.py` → `04_score_customers.py` produce `salescopilot_customers.csv` (schema in DATA_DICTIONARY.md). 
- FR-1.2: The app loads `models/` artifacts and `salescopilot_customers.csv` via `st.cache_resource` / `st.cache_data`. **No training at startup or at request time.**

**FR-2 - Predictive pages**
- FR-2.1: Every prediction page shows the probability **and** a top-driver breakdown (SHAP for tree models).
- FR-2.2: Tables support filter + sort; cahrts are plotly; the map is Dolliium (country level only).
- FR-2.3: Customer DNA links to/from the copilot pages (prefill email generator with the selected customer).

**FR-3 - AI copilot (Groq API)**
- FR-3.1: All LLM calls go through one helper (`src/llm.py`) reading `GROQ_API_KEY` and `GROQ_MODEL` from `.env` . No  
hardcoded keys or model names in code.
- FR-3.2: The chatbot builds  its prompt from **direct data context** (aggregates and filtered rows computed in pandas from
`salescopilot_customers.csv`) plus the conversation history, then sends it to the Groq API.
- FR-3.3: LLM response are cached (same prompt  ⇒ cached answer) and retried with backoff on rate-limit (HTTP 429); on final 
failure the UI shows a friendly message, never a crash or an empty screen.
- FR-3.4: Every copilot output is clearly labeled *AI-generated (demo)*.

## 6. Non-Functional Requirements

| Category | Requirement |
|----------|-------------|
| **Cost** | 100% free tools: scikit-leanr/SHAP/Prophet/Streamlit are OSS; LLM is the Groq free tier. No paid APIs anywhere.
|
| **speed** | Cold app load < 10 s; page switches < 2 s (achieved vai precomputed CSV + cached model artifacts, no startup
training). |
| **Rate limits** | Groq free-tier limt handled: response caching, exponential backoff retry (≥ 2 retries), graceful
degradation message. |
| **Reproducibility** | Fixed random seed (42) in all training/synthesis; pipeline reruns produce identical outputs. |
| **Portability** | Runs on Windows/Linux; paths built with `pathlib` relative to project root; all secrets in `.env` (never committed); `.env.example` provided. |
| **Deployability** | Deploys to Streamlit Community Cloud from the GitHub repo; repo stays small (processed **samples** committed, large raw data gitignored). |
| **Honesty** | Synthetic-data/proxy-model disclaimers visible in the app UI and README. | 

## 8. Scope

**In scope (v1):** the 10 pages above, batch pipeline scripts 01–04, Groq-powered copilot with prompt-level data context, Streamlit Community Cloud deployment, documentation set.

**Out of scope (v1):** CRM connectors, auth/multi-user, retraining from the UI, real customer data, mobile app, A/B testing of emails.

## 9. Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| Groq free-tier rate limits during demo | Copilot pages fail mid-demo | Response cache + retries + pre-generated fallback examples |
| Prophet install issues (esp. Windows) | Forecast page blocked | statsmodels fallback implemented and tested first |
| Bank `duration` leakage inflates lead metrics | Misleading accuracy | Drop `duration` in `01_clean_data.py`; document in DECISION.md |
| Public proxy datasets ≠ B2B sales | Weak domain realism | Explicit disclaimers; frame as methodology demo |
| Large files bloat repo / break cloud deploy | Deploy fails, repo slow | Commit only processed samples + models; `data/raw/` gitignored |
| Synthetic customers look random/unrealistic | Demo feels fake | Sample with realistic distributions from source datasets; validate in 03 script |