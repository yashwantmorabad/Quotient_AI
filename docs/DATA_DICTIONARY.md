# Data Dictionary — SalesCopilot AI (Quotient_AI)

Defines the **unified customer schema**, the **cleaning rules per source dataset**, and
the **output columns of `salescopilot_customers.csv`**. Every script and page must use
these exact names.

> **Honesty note:** the three source datasets share no customer IDs and describe
> different things (telco subscribers, bank campaign contacts, e-commerce invoices).
> They are cleaned separately and **mapped** into one schema; fields a dataset cannot
> provide are **synthesized** (seeded) from the other datasets' distributions. Nothing
> here is real customer data.

---

## 1. Unified Customer Schema

Grain: one row = one synthetic customer. Written by `01` (mapping) / `03` (synthesis),
consumed by `02` (training) and `04` (scoring).

| Column | Type | Description | Source | How derived / synthesized |
|--------|------|-------------|--------|---------------------------|
| `customer_id` | str | Stable key, e.g. `CUST-00001` | synthesized | sequential, seeded — replaces Telco `customerID` / Retail `CustomerID` |
| `source_dataset` | str | Provenance: `telco` \| `bank` \| `retail` | all | set during mapping; used by Customer DNA "signal origin" chips |
| `gender` | str | `Male` / `Female` | Telco (direct) | Bank/Retail: sampled from Telco's distribution |
| `senior_citizen` | int | 0/1 flag | Telco (direct: `SeniorCitizen`) | Bank: derived from `age` ≥ 65; Retail: sampled |
| `age_band` | str | `18-30` / `31-45` / `46-60` / `60+` | Bank (derived: `age`) | Telco/Retail: sampled from Bank's age distribution TODO: (fix bins in `config.py`, task D2) |
| `territory` | str | Country name (map page granularity) | Retail (direct: `Country`) | Telco → `United States` (dataset origin), Bank → `Portugal` (dataset origin) — documented, not fabricated |
| `tenure_months` | int | Relationship length in months | Telco (direct: `tenure`) | Bank: sampled; Retail: months between first and last invoice |
| `contract_type` | str | `month-to-month` / `annual` / `long-term` | Telco (mapped: `Contract`) | Bank/Retail: sampled from Telco distribution |
| `num_products` | int | Count of subscribed products / services | Telco (counted: `PhoneService`…`StreamingMovies` yes-flags) | Bank/Retail: sampled |
| `avg_monthly_spend` | float | Typical monthly revenue from this customer | Telco (direct: `MonthlyCharges`) | Retail: mean invoice value per active month; Bank: sampled from Retail distribution |
| `total_revenue` | float | Lifetime revenue | Telco (direct: `TotalCharges`) | Retail: sum of `Quantity × UnitPrice`; Bank: `avg_monthly_spend × tenure_months` |
| `num_purchases` | int | Distinct transactions | Retail (distinct `InvoiceNo`) | Telco/Bank: sampled (Poisson-ish, seeded) |
| `is_active` | bool | Purchased/engaged in last 90 days | Retail (last invoice date) | Telco: `Churn == No`; Bank: sampled |
| `campaign_contacts` | int | Contacts this campaign cycle | Bank (direct: `campaign`) | Telco/Retail: sampled |
| `past_deals_won` | int | Positive outcomes in prior campaigns | Bank (direct: `previous`, filtered `poutcome == 'success'`) | Telco/Retail: sampled |
| `churn_label` | int\* | 1 = churned — **training only, never in the app CSV** | Telco (mapped: `Churn`) | — |
| `converted_label` | int\* | 1 = lead converted — **training only** | Bank (mapped: `y`) | — |
| `win_label` | int\* | 1 = deal won — **training only** | Bank (mapped: `y`, same proxy as ADR-8) | — |

\* Labels exist only in `data/processed/` training files. `04` replaces them with
predicted probabilities in the app CSV (§3).

## 2. Per-Dataset Cleaning Notes (script `01`)

### 2.1 Telco Customer Churn → `data/processed/telco_clean.csv`
- **`TotalCharges` blanks:** 11 rows store `" "` (space) — coerce with
  `pd.to_numeric(errors="coerce")`, then impute `MonthlyCharges × tenure` (log count dropped/imputed).
- Rename to schema: `tenure` → `tenure_months`, `MonthlyCharges` → `avg_monthly_spend`, `TotalCharges` → `total_revenue`.
- Yes/No columns → int flags where the schema expects it; `No internet service` → treated as `No`.
- Keep `customerID` only long enough to dedupe; final file uses schema keys.

### 2.2 Bank Marketing → `data/processed/bank_clean.csv`
- **File is semicolon-separated** — read with `pd.read_csv(..., sep=";")` (verified against `data/raw/bank_marketing.csv.csv`).
- **Drop `duration` before anything else** (target leakage — ADR-8). Assert `'duration' not in df.columns` at the end of the cleaning step.
- `y` (`yes`/`no`) → `converted_label` / `win_label` (1/0). Term-deposit proxy for B2B
  conversion — stated in README/PRD, never presented as real deals.
- `pdays == 999` means "never contacted before" → keep as sentinel; `previous`, `poutcome` → `past_deals_won` logic above.
- Macro columns (`emp.var.rate`, `cons.price.idx`, `cons.conf.idx`, `euribor3m`, `nr.employed`) — drop for v1 (they describe the economy, not the customer). TODO: (revisit if lead model underperforms target)
- Month/day-of-week stay categorical; no datetime parsing needed.

### 2.3 Online Retail → `data/processed/retail_clean.csv`
- Read `.xlsx` via openpyxl (this is the big file — expect slow load; cache the parse).
- **Cancelled invoices:** drop rows where `InvoiceNo` starts with `"C"` (returns/cancellations); log count.
- **Missing CustomerID:** drop those rows for customer-level work (log count); they are
  unusable at the customer grain.
- Drop rows with `Quantity ≤ 0` or `UnitPrice ≤ 0` (data errors); log count.
- **Territory:** aggregate per `Country`. Exclude `Unspecified`; handle `"EIRE"`,
  `"Channel Islands"` etc. as-is (names must match Folium's country lookup). TODO: (verify every country name resolves on the map; fix unmapped ones in `01`)
- `InvoiceDate` → datetime; month key drives the revenue forecast series and `is_active`.

## 3. Output Columns — `salescopilot_customers.csv` (script `04`)

One row per synthetic customer. **The only data file the app reads.** Committed (ADR-11).

| Column | Type | Description | Produced by |
|--------|------|-------------|-------------|
| `customer_id`, `source_dataset`, demographics & behavior columns | — | unified schema fields from §1 | `03` |
| `churn_prob` | float 0–1 | P(customer churns), from churn model | `04` |
| `churn_risk_band` | str | `Low` / `Medium` / `High` — thresholds in `config.py` TODO: (set after M2; start at 0.33 / 0.66) | `04` |
| `churn_top_driver_1..3` | str | Top SHAP pushers toward churn, e.g. `month-to-month contract` | `04` (SHAP from M5) |
| `lead_score` | int 0–100 | Lead quality = `lead_prob × 100`, from lead model | `04` |
| `lead_tier` | str | `A` / `B` / `C` (rank-based, e.g. top 20% = A) | `04` |
| `lead_top_driver_1..3` | str | Top SHAP features behind the lead score | `04` |
| `win_prob` | float 0–1 | P(deal wins), from win/loss model | `04` |
| `win_top_driver_1..3` | str | Top SHAP features behind win probability | `04` |
| `segment` | str | Combined persona: e.g. `Champion` (high win, low churn), `At Risk` (high churn), `Dormant` (`is_active == False`), `Nurture` (high lead, low win). Exact rules in `config.py` TODO: (finalize in SC3) | `04` |
| `recommended_action` | str | One-liner per segment (e.g. At Risk → "Schedule retention call") — template lookup, not LLM output | `04` |

**Non-goals for this file:** no raw source rows, no label columns (§1 \*), no SHAP
matrices (those live in `models/`), nothing the predictive pages would need to recompute.

## 4. File Inventory

| File | Written by | Committed | Read by |
|------|-----------|-----------|---------|
| `data/raw/*` (3 files) | manual download | ❌ | `01` |
| `data/processed/telco_clean.csv` | `01` | sample only | `02`, `03` |
| `data/processed/bank_clean.csv` | `01` | sample only | `02`, `03` |
| `data/processed/retail_clean.csv` | `01` | sample only | `02`, `03` |
| `models/*` (models, preprocessors, SHAP, forecast, `metrics.json`) | `02` | ✅ | `04`, app |
| `salescopilot_customers.csv` | `04` | ✅ | all 10 pages, chatbot data-context |

## 5. Column Naming Rules (enforced in review / by AI agents)

- Probabilities end in `_prob`; 0–100 scores end in `_score`; ranked bands end in `_tier` / `_band`.
- Money columns: `_spend` (per period) vs `_revenue` (cumulative) — never mix.
- Flags are int 0/1 (`senior_citizen`, `is_active`, labels).
- Any new column must be added to this file **in the same PR** that adds it to code.
That's the last one. 🎉
Summary — all 7 files
#	File	Location	Status
1	README.md	repo root	given (message with File 1)
2	PRD.md	docs/	given (re-issued RAG-free)
3	ARCHITECTURE.md	docs/	given
4	DECISION.md	docs/	given
5	RULES.md	docs/	given
6	TASKS.md	docs/	given
7	DATA_DICTIONARY.md	docs/	given
Consistent across all seven: no RAG anywhere — the Sales Chatbot is a direct Groq API chat with pandas-computed data context in the prompt; honest synthetic-data/proxy-model disclaimers; TODO: markers only where facts are genuinely unknown (Groq model id, metric results, thresholds); the exact pipeline (01–04 → salescopilot_customers.csv → app, never retraining on startup); and repo hygiene (data/raw/ gitignored, samples + models committed, .env never committed).
Two small follow-ups to do in the repo after typing these in:
1. Add data/raw/ to .gitignore (flagged as task D1 in TASKS.md).
2. Remove langchain, langchain-community, faiss-cpu, sentence-transformers from requirements.txt (task G1).
Plan · GLM-5.3-Flash · 10m 58s · 69.1 tok/s