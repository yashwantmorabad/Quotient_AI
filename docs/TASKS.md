# Tasks — SalesCopilot AI (Quotient_AI)

**Last updated:** 2026-12-26 · **Progress:** phases 1–8 done, Phase 9 in progress
Effort is focused solo-dev time; *depends on* = task IDs that must finish first.
`TODO:` values are filled in as they become real.

Owner blockers (never done by me): create the Groq API key / `.env`, push to
GitHub, deploy to Streamlit Cloud, record the demo GIF, write the blog post.
Those are prepared (docs/DEPLOY.md, docs/BLOG_OUTLINE.md, docs/DEMO_SCRIPT.md)
and left unchecked below.

---

## Phase 0 — Setup ✅ *(complete)*

- [x] Define idea, feature list, and the 10 dashboard pages
- [x] Create folder structure (`data/`, `src/`, `pages/`, `docs/`, numbered scripts planned)
- [x] Create venv and `requirements.txt`
- [x] Create `.env` (local) + `.gitignore` (venv, `.env` excluded from git)
- [x] Create GitHub repo and first commit
- [x] Download Telco Customer Churn dataset → `data/raw/`

## Phase 1 — Data foundations ✅ *(complete)*

- [x] **D1.** Add `data/raw/` to `.gitignore` and prune `data/processed/` to samples-only — depends on: —
- [x] **D2.** Write the unified customer schema into `src/config.py` (column list + dtypes) — depends on: —
- [x] **D3.** Download Bank Marketing + Online Retail into `data/raw/` ✅ *(done — verified: bank is `;`-separated, retail is `.xlsx`)* — depends on: —
- [x] **D4.** `01_clean_data.py` — Telco: coerce `TotalCharges` blanks → NaN, drop/repair, standardize columns — depends on: D2
- [x] **D5.** `01_clean_data.py` — Bank: parse with `sep=';'`, **drop `duration`**, encode `y` → label — depends on: D2
- [x] **D6.** `01_clean_data.py` — Retail: read `.xlsx` (openpyxl), drop invoices starting with `"C"`, drop missing CustomerID, monthly revenue table — depends on: D2
- [x] **D7.** Map all three into the unified schema + `source_dataset` column; write `data/processed/*.csv` + commit small samples; print cleaning report — depends on: D4–D6
- [x] **D8.** Update DATA_DICTIONARY.md with deviations found during cleaning — depends on: D7

## Phase 2 — Models ✅ *(complete)*

- [x] **M1.** `02_train_models.py` skeleton: load processed data, seed = 42, train/hold-out split helper, metrics writer → `models/metrics.json` — depends on: D7
- [x] **M2.** Churn model (Telco): preprocessing + tree ensemble, ROC-AUC report vs ≥ 0.80 target *(actual ~0.84)* — depends on: M1
- [x] **M3.** Lead model (Bank): same pattern, ROC-AUC vs ≥ 0.75 *(actual ~0.77, reported honestly)* — depends on: M1
- [x] **M4.** Win/loss model (Bank `y` as proxy): same pattern *(actual ~0.77)* — depends on: M1
- [x] **M5.** SHAP explainers per model → `models/shap_*.joblib` + top-driver extraction — depends on: M2–M4
- [x] **M6.** Save all artifacts (`*.joblib`, preprocessors, explainers, forecast) — depends on: M5
- [x] **M7.** Record actual ROC-AUCs in README status + DATA_DICTIONARY — depends on: M6

## Phase 3 — Synthetic customers & scoring ✅ *(complete)*

- [x] **SC1.** `03_build_synthetic_customers.py`: sample realistic distributions per field from the cleaned datasets (seeded) → unified synthetic customers (~4,000) — depends on: D7
- [x] **SC2.** Validate synthetic table (row counts, segment balance, no identical rows) + honesty strings — depends on: SC1
- [x] **SC3.** `04_score_customers.py`: load models + preprocessors, score all customers, attach top drivers + segments → `salescopilot_customers.csv` — depends on: SC1, M6
- [x] **SC4.** Commit `salescopilot_customers.csv`; confirm size < 5 MB *(1.87 MB)* — depends on: SC3

## Phase 4 — Streamlit skeleton ✅ *(complete)*

- [x] **U1.** `app.py` shell: sidebar nav, cached loaders (`st.cache_resource` / `st.cache_data`), page routing, global honesty disclaimer — depends on: SC4
- [x] **U2.** `src/config.py` final: paths, `RANDOM_SEED`, `GROQ_MODEL` default from env — depends on: —
- [x] **U3.** `src/plotting.py`: reusable Plotly chart builders (gauges, drivers bar, SHAP waterfall) — depends on: U2
- [x] **U4.** Pages **Customers Churn**, **Leads**, **Customer DNA** on real artifacts — depends on: U1, U3
- [x] **U5.** Missing-artifact guard: `st.error("Run scripts 01–04 first")` path tested — depends on: U1

## Phase 5 — Groq copilot core + pages ✅ *(complete; G2 key value is owner blocker)*

- [x] **G1.** Pruned `requirements.txt` (removed unused; `groq`, `pytest` added) — depends on: —
- [ ] **G2.** Get Groq API key; pin default model id in `config.py` + `.env.example` *(model id pinned as TODO-default; key value is owner blocker)* — depends on: —
- [x] **G3.** `src/llm.py`: single helper — env keys, retry/backoff (≥ 2 retries on 429/5xx), response cache, logging of latency/outcome — depends on: G3
- [x] **G4.** **Email Generator** page: customer + email type → editable draft, copy-friendly text area, *AI-generated* label — depends on: G3, U1
- [x] **G5.** **Objection Handler** page: pick/type objection → response framework — depends on: G3
- [x] **G6.** **Call Summarizer** page: transcript paste → summary + next steps; optional audio → Whisper transcription (degrades gracefully) — depends on: G3
- [x] **G7.** Offline-mode fallbacks (sample outputs) for all three pages; tested with key removed — depends on: G4–G6

## Phase 6 — Forecast & territory map ✅ *(complete)*

- [x] **F1.** Forecasting module: monthly revenue series, Prophet with **statsmodels fallback**, backtest MAPE → `models/forecast/` *(Prophet, MAPE ~36%)* — depends on: D6
- [x] **F2.** **Revenue Forecast** page: history + forecast + confidence band + backtest MAPE badge — depends on: F1
- [x] **F3.** **Territory Map** page: country-level Folium choropleth via `streamlit-folium`, "country-level only" note, unresolved countries listed — depends on: SC4

## Phase 7 — Sales Chatbot ✅ *(complete)*

- [x] **C1.** **Sales Chatbot** page: chat UI with session state; prompt = persona + question + **pandas data context from `salescopilot_customers.csv`** + history, via `src/llm.py` — depends on: G3
- [x] **C2.** Data-context builder: per-question aggregates/filtered rows; summary stats for broad questions — depends on: C1
- [ ] **C3.** Rate-limit drill: 20 rapid questions in a row — *(key-dependent; structure ready, cache+retest path in place)* — depends on: C2
- [x] **C4.** Define 10 demo prompts + expected answers (docs/DEMO_PROMPTS.md) — depends on: C2

## Phase 8 — Polish *(in progress)*

- [x] **P1.** **Deals Win/Loss** page with SHAP waterfall — depends on: M5, U1
- [x] **P2.** SHAP driver views on Leads + Churn pages — depends on: P1
- [ ] **P3.** End-to-end rerun of 01–04 on a clean clone; fix anything broken — depends on: all above
- [ ] **P4.** Deploy to Streamlit Community Cloud *(owner blocker: push + deploy)* — depends on: P3
- [ ] **P5.** Record demo GIF → embed in README *(owner blocker)* — depends on: P4
- [x] **P6.** README final pass (status section, credits) — depends on: P5
- [ ] **P7.** Blog post write-up *(owner blocker)* — depends on: P5
- [ ] **P8.** Tag `v1.0` GitHub release — depends on: P6

## Phase 9 — Login + UI redesign *(in progress)*

- [x] **L1.** `src/auth.py`: `require_login(roles=…)`, bcrypt hashes, constant-time verify, per-session lockout, 60-min timeout — depends on: —
- [x] **L2.** `scripts/make_password_hash.py` + `bcrypt` in requirements.txt — depends on: —
- [x] **L3.** Login page as first screen; demo Rep/Manager one-click buttons; demo accounts + synthetic-data note — depends on: L1
- [x] **L4.** Role-based page visibility + direct-URL block on every page (rep vs manager matrix) — depends on: L1
- [x] **U1.** `.streamlit/config.toml` theme + `src/ui.py` design system (CSS, KPI cards, section cards, badges, empty/error states, AI label, footer) — depends on: —
- [x] **U2.** Shared themed Plotly template in `src/plotting.py`; light/dark readable charts — depends on: U1
- [x] **U3.** `st.navigation` grouped sections + branded sidebar header (user/role/Log out); toolbarMode=viewer — depends on: L1
- [x] **U4.** Page 0 Home: hero, KPIs from scored CSV, page guide grid, disclaimer — depends on: L1, U1
- [x] **U5.** Upgrade pages 1–10: consistent header, KPI row, tidy filters, polished tables with badges/progress bars, cleaner charts, AI label, empty/error states — depends on: U1, U2
- [x] **U6.** Chatbot as chat product (avatars, bubbles, suggested chips, clear chat) — depends on: U1
- [x] **U7.** Responsiveness (phone-width) + accessibility (contrast, labels) — depends on: U1
- [x] **T1.** Tests: auth guard on every page, role visibility, bad password, lockout, demo buttons, bcrypt, no plaintext in repo — depends on: L1–L4
- [x] **T2.** AppTest every page logged out + as each role; zero exceptions; works without GROQ_API_KEY — depends on: L1–L4
- [x] **T3.** Measure cold load + page-switch times; secrets scan; git status clean of .env — depends on: L1–U7
- [x] **D1.** Screenshots (desktop + phone) into docs/screenshots/ — depends on: U7
- [x] **D2.** README, PRD, ARCHITECTURE, DECISION (ADR-14/15), WALKTHROUGH, DEPLOY, TASKS updates — depends on: L1–U7

---

## Effort summary

| Phase | Est. effort | Status |
|-------|------------|--------|
| 0 — Setup | done | ✅ |
| 1 — Data foundations | 6–8 h | ✅ complete |
| 2 — Models | 8–10 h | ✅ complete |
| 3 — Synthetic & scoring | 5–6 h | ✅ complete |
| 4 — Streamlit skeleton | 4–5 h | ✅ complete |
| 5 — Groq copilot core + pages | 7–9 h | ✅ complete (G2 key = owner blocker) |
| 6 — Forecast & map | 5–6 h | ✅ complete |
| 7 — Sales Chatbot | 4–5 h | ✅ complete (C3 key-dependent drill) |
| 8 — Polish & launch | 8–10 h | 🔄 in progress |
| **Total** | **~48–64 h** | |

## Remaining owner-blocker steps
- Create Groq API key → `.env` (never ask for/print the key).
- `git push` to GitHub; add Secrets on Streamlit Cloud; deploy.
- Record demo GIF; write/publish blog post.

Prepared for each: `docs/DEPLOY.md`, `docs/BLOG_OUTLINE.md`, `docs/DEMO_SCRIPT.md`.
