# Tasks — SalesCopilot AI (Quotient_AI)

**Last updated:** 2026-12-20 · **Progress:** 2 of 9 phases complete
Effort is focused solo-dev time; *depends on* = task IDs that must finish first.
Unknown values are marked `TODO:` — fill them in as you learn real durations.

---

## Phase 0 — Setup ✅ *(complete)*

- [x] Define idea, feature list, and the 10 dashboard pages
- [x] Create folder structure (`data/`, `src/`, `pages/`, `docs/`, numbered scripts planned)
- [x] Create venv and `requirements.txt`
- [x] Create `.env` (local) + `.gitignore` (venv, `.env` excluded from git)
- [x] Create GitHub repo and first commit
- [x] Download Telco Customer Churn dataset → `data/raw/telco_churn.csv.csv`

## Phase 1 — Data foundations *(~6–8 h)*

- [ ] **D1.** Add `data/raw/` to `.gitignore` and prune `data/processed/` plan to samples-only *(15 min)* — depends on: —
- [ ] **D2.** Write the unified customer schema into `src/config.py` (column list + dtypes) *(1 h)* — depends on: —
- [ ] **D3.** Download Bank Marketing + Online Retail into `data/raw/` ✅ *(done — verified: bank is `;`-separated, retail is `.xlsx`)*
- [ ] **D4.** `01_clean_data.py` — Telco: coerce `TotalCharges` blanks → NaN, drop/repair, standardize columns *(1.5 h)* — depends on: D2
- [ ] **D5.** `01_clean_data.py` — Bank: parse with `sep=';'`, **drop `duration`**, encode `y` → label *(1.5 h)* — depends on: D2
- [ ] **D6.** `01_clean_data.py` — Retail: read `.xlsx` (openpyxl), drop invoices starting with `"C"`, drop missing CustomerID, monthly revenue table *(2 h)* — depends on: D2
- [ ] **D7.** Map all three into the unified schema + `source_dataset` column; write `data/processed/*.csv` + commit small samples; print cleaning report *(1.5 h)* — depends on: D4–D6
- [ ] **D8.** Update DATA_DICTIONARY.md with any deviations found during cleaning *(30 min)* — depends on: D7

## Phase 2 — Models *(~8–10 h, churn first)*

- [ ] **M1.** `02_train_models.py` skeleton: load processed data, seed = 42, train/hold-out split helper, metrics writer → `models/metrics.json` *(1.5 h)* — depends on: D7
- [ ] **M2.** Churn model (Telco): preprocessing + tree ensemble, ROC-AUC report vs ≥ 0.80 target *(2 h)* — depends on: M1
- [ ] **M3.** Lead model (Bank): same pattern, ROC-AUC vs ≥ 0.75 (no `duration` anywhere) *(1.5 h)* — depends on: M1
- [ ] **M4.** Win/loss model (Bank `y` as proxy): same pattern *(1.5 h)* — depends on: M1
- [ ] **M5.** SHAP explainers per model → `models/shap_*.pkl` + top-driver extraction function in `src/` *(2 h)* — depends on: M2–M4
- [ ] **M6.** Save all artifacts (`*.joblib`, preprocessors, explainers) with final names from ARCHITECTURE.md §6 *(30 min)* — depends on: M5
- [ ] **M7.** Record actual ROC-AUCs in README status + DATA_DICTIONARY outputs section *(15 min)* — depends on: M6

## Phase 3 — Synthetic customers & scoring *(~5–6 h)*

- [ ] **SC1.** `03_build_synthetic_customers.py`: sample realistic distributions per field from the cleaned datasets (seeded) → unified synthetic customers *(2.5 h)* — depends on: D7
- [ ] **SC2.** Validate synthetic table (row counts, segment balance, no identical rows) + honesty disclaimer strings *(1 h)* — depends on: SC1
- [ ] **SC3.** `04_score_customers.py`: load models + preprocessors, score all customers, attach top drivers + segments → `salescopilot_customers.csv` *(1.5 h)* — depends on: SC1, M6
- [ ] **SC4.** Commit `salescopilot_customers.csv`; confirm size < 5 MB *(15 min)* — depends on: SC3

## Phase 4 — Streamlit skeleton *(~4–5 h)*

- [ ] **U1.** `app.py` shell: sidebar nav, cached loaders (`st.cache_resource` / `st.cache_data`), page routing, global honesty disclaimer *(1.5 h)* — depends on: SC4
- [ ] **U2.** `src/config.py` final: paths, `RANDOM_SEED`, `GROQ_MODEL` default from env *(30 min)* — depends on: —
- [ ] **U3.** `src/plotting.py`: 2–3 reusable Plotly chart builders *(1 h)* — depends on: U2
- [ ] **U4.** First 2–3 pages on real artifacts: **Customers Churn**, **Leads**, **Customer DNA** *(2 h)* — depends on: U1, U3
- [ ] **U5.** Missing-artifact guard: `st.error("Run scripts 01–04 first")` path tested *(15 min)* — depends on: U1

## Phase 5 — Groq copilot core + pages *(~7–9 h)*

- [ ] **G1.** Prune `requirements.txt` of libraries no longer used now that the chatbot calls Groq directly (langchain, langchain-community, faiss-cpu, sentence-transformers) *(15 min)* — depends on: —
- [ ] **G2.** Get Groq API key; pin default model id in `config.py` + `.env.example` *(15 min)* — depends on: —
- [ ] **G3.** `src/llm.py`: single helper — env keys, prompt templates, retry/backoff (≥ 2 retries on 429/5xx), response cache, logging of latency/outcome *(2.5 h)* — depends on: G2
- [ ] **G4.** **Email Generator** page: customer + email type → editable draft, copy button, *AI-generated* label *(1.5 h)* — depends on: G3, U1
- [ ] **G5.** **Objection Handler** page: pick/type objection → response framework *(1 h)* — depends on: G3
- [ ] **G6.** **Call Summarizer** page: transcript paste → summary + next steps; optional audio → Whisper transcription *(2 h)* — depends on: G3
- [ ] **G7.** Offline-mode fallbacks (sample outputs) for all three pages; test with key removed *(1 h)* — depends on: G4–G6

## Phase 6 — Forecast & territory map *(~5–6 h)*

- [ ] **F1.** Forecasting module: monthly revenue series, Prophet with **statsmodels fallback**, backtest MAPE → `models/forecast/` *(2.5 h)* — depends on: D6
- [ ] **F2.** **Revenue Forecast** page: history + forecast + confidence band + backtest MAPE badge *(1.5 h)* — depends on: F1
- [ ] **F3.** **Territory Map** page: country-level Folium choropleth via `streamlit-folium`, "country-level only" note *(1.5 h)* — depends on: SC4

## Phase 7 — Sales Chatbot *(~4–5 h)*

- [ ] **C1.** **Sales Chatbot** page: chat UI with session state; prompt = persona + question + **pandas data context from `salescopilot_customers.csv`** + history, via `src/llm.py` *(2.5 h)* — depends on: G3
- [ ] **C2.** Data-context builder: per-question aggregates/filtered rows; summary stats for broad questions *(1 h)* — depends on: C1
- [ ] **C3.** Rate-limit drill: 20 rapid questions in a row — cache + retry hold up, page never crashes *(30 min)* — depends on: C2
- [ ] **C4.** Define 10 demo prompts + expected answers (for PRD success metric) *(30 min)* — depends on: C2

## Phase 8 — Polish & launch *(~8–10 h)*

- [ ] **P1.** **Deals Win/Loss** page with SHAP waterfall *(2 h)* — depends on: M5, U1
- [ ] **P2.** Remaining SHAP driver views on Leads + Churn pages *(1 h)* — depends on: P1
- [ ] **P3.** End-to-end rerun of 01–04 on a clean clone; fix anything broken *(1.5 h)* — depends on: all above
- [ ] **P4.** Deploy to Streamlit Community Cloud: secrets, `data/raw/` ignored, cold-load < 10 s check *(1.5 h)* — depends on: P3
- [ ] **P5.** Record demo GIF → embed in README; paste live URL *(1.5 h)* — depends on: P4
- [ ] **P6.** README final pass (status section, credits) *(30 min)* — depends on: P5
- [ ] **P7.** Blog post write-up *(2 h)* — depends on: P5
- [ ] **P8.** Tag `v1.0` GitHub release *(15 min)* — depends on: P6

---

## Effort summary

| Phase | Est. effort | Status |
|-------|------------|--------|
| 0 — Setup | done | ✅ |
| 1 — Data foundations | 6–8 h | ⬜ (datasets downloaded) |
| 2 — Models | 8–10 h | ⬜ |
| 3 — Synthetic & scoring | 5–6 h | ⬜ |
| 4 — Streamlit skeleton | 4–5 h | ⬜ |
| 5 — Groq copilot core + pages | 7–9 h | ⬜ |
| 6 — Forecast & map | 5–6 h | ⬜ |
| 7 — Sales Chatbot | 4–5 h | ⬜ |
| 8 — Polish & launch | 8–10 h | ⬜ |
| **Total** | **~48–64 h** | |

## Suggested order if you only have a weekend

Weekend 1: D1–D7 → M1–M2 (churn working end-to-end)
Weekend 2: M3–M7 → SC1–SC4 → U1–U4
Weekend 3: G1–G7 → F1–F3 → C1–C4
Weekend 4: P1–P8 (launch)