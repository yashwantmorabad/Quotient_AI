# Architecture Decision Records — SalesCopilot AI (Quotient_AI)

Each ADR: **Context → Decision → Alternatives → Consequences**.
Status: all **Accepted**. Related docs: [ARCHITECTURE.md](ARCHITECTURE.md) · [PRD.md](PRD.md)

---

## ADR-1: One unified customer schema across three unrelated datasets

**Context:** The three source datasets (Telco churn, Bank marketing, UCI Online Retail)
have no shared customer IDs, different column names, different grains (subscriber /
campaign contact / invoice), and different time frames. The dashboard needs a single
customer table to power all 10 pages.

**Decision:** Define one canonical schema (`customer_id`, demographics, behavior,
territory, … — see [DATA_DICTIONARY.md](DATA_DICTIONARY.md)). Each dataset is cleaned
separately, then mapped into that schema with an explicit `source_dataset` column.
Nothing merges row-level across datasets; each source feeds the fields it can honestly provide.

**Alternatives:**
- Join datasets on invented keys — rejected: fabricates false relationships between unrelated rows.
- Keep three separate tables and page per dataset — rejected: fragments the "one copilot" experience and can't produce a single Customer DNA view.

**Consequences:**
- ✅ Every page works off one consistent table; Customer DNA can combine all signals.
- ✅ Adding a 4th dataset later = adding a mapping, not redesigning pages.
- ⚠️ Some fields are derived/synthesized per mapping rules — must be documented per column (DATA_DICTIONARY.md) so nobody mistakes them for real values.

## ADR-2: Customers are synthetic, generated in script `03`

**Context:** No real customer data is available (and using real CRM data would violate
privacy and the $0 budget). The app still needs a population of "customers" to score,
segment, and display.

**Decision:** `03_build_synthetic_customers.py` generates a synthetic customer base by
sampling realistic distributions (demographics, tenure, spend patterns, territory) from
the three cleaned public datasets. Generation is seeded (42) and reproducible.

**Alternatives:**
- Pure random generation — rejected: unrealistically uniform; demo would feel fake.
- Displaying raw dataset rows as "customers" — rejected: mixes grains (bank contacts and invoices are not customers) and misrepresents sources.

**Consequences:**
- ✅ Safe, free, legal; realistic-looking distributions; reproducible for grading/reviews.
- ✅ No privacy risk: nothing ties back to real people.
- ⚠️ Predictions describe synthetic people — disclaimers are mandatory in app UI + README.

## ADR-3: Groq API (Llama 3, free tier) as the LLM

**Context:** Four copilot pages (Email, Objection Handler, Call Summarizer, Sales
Chatbot) need a capable instruction-following LLM at $0, callable from Streamlit
Community Cloud with no GPU.

**Decision:** Use the Groq API with Llama 3. `GROQ_API_KEY` and `GROQ_MODEL` live in
`.env` / cloud Secrets — **never hardcoded**. All calls go through one helper
(`src/llm.py`) with retry/backoff and response caching.

**Alternatives:**
- OpenAI / Anthropic APIs — rejected: paid, violates the free-tools constraint.
- Local open-source LLM — rejected: free Cloud tier can't host model weights; local-only breaks deployment.
- Hugging Face free inference API — rejected: flaky availability/latency for chat UX at demo time.

**Consequences:**
- ✅ $0, fast inference, dead-simple integration (one helper module).
- ⚠️ Free-tier rate limits during demos → mitigated by caching + retries + offline sample fallbacks.
- ⚠️ Vendor lock-in is acceptable at v1; the helper module isolates it to one file if we swap providers.

## ADR-4: Tree models + SHAP for all predictions

**Context:** Sales users must see *why* a prediction was made (a score alone doesn't
change behavior). Datasets are tabular, mostly categorical, medium-sized (thousands of rows).

**Decision:** Use scikit-learn tree ensembles (RandomForest / XGBoost / LightGBM per
task) for churn, lead, and win/loss; ship SHAP explainers alongside each model so every
page can show per-prediction top drivers.

**Alternatives:**
- Logistic regression — rejected: weaker on categorical interactions; its coefficient "explanations" are global, not per-customer.
- Neural nets — rejected: overkill for tabular data this size, harder to explain, slower to train on a laptop.
- Permutation importance only — rejected: global, not per-prediction; SHAP gives the per-customer waterfall the Win/Loss page needs.

**Consequences:**
- ✅ Strong tabular accuracy + best-in-class per-prediction explanations for free.
- ✅ SHAP values precomputed in `02` and saved — pages never recompute (fast UI).
- ⚠️ SHAP + tree model artifacts add commit weight; mitigated by saving compact explainers only.

## ADR-5: Prophet for revenue forecasting, statsmodels as fallback

**Context:** Retail invoices give a monthly revenue time series with trend + seasonality.
Prophet is a good fit but is the heaviest/most fragile dependency in the stack
(especially on Windows, where builds can fail).

**Decision:** Try Prophet first. If it's not installed or fitting fails, `02` catches the
error and falls back to a statsmodels approach; `metrics.json` records which engine ran.

**Alternatives:**
- statsmodels only — rejected: throws away Prophet's nicer holiday/seasonality handling when it *is* available.
- ARIMA only — rejected: more manual tuning, no business-friendly decomposition plots.

**Consequences:**
- ✅ Forecast page is never blocked by a broken Prophet install.
- ✅ Honest reporting: backtest MAPE saved per engine.
- ⚠️ Two code paths to maintain; kept small and isolated in the forecasting module.

## ADR-6: Sales Chatbot = direct Groq API chat with injected data context

**Context:** The chatbot page must answer free-form questions ("which customers have the
highest churn risk?") about data that lives in **one pre-scored CSV**. All tables together
are far smaller than a modern LLM context window.

**Decision:** Assemble each prompt directly: system persona + user question + **data
context computed in pandas at question time** (aggregates/filtered rows from
`salescopilot_customers.csv`) + conversation history → send to Groq. No retrieval layer,
no vector store, no extra index to build or keep in sync.

**Alternatives:**
- Answer with no data context — rejected: the LLM would hallucinate numbers.
- A retrieval layer with a vector store over static playbooks — rejected: the data is a single small table that fits in the prompt as-is; indexing infrastructure would add heavy dependencies and sync complexity for zero benefit.
- Hard-coded query templates ("if user asks X, run pandas query Y") — rejected: brittle, kills the free-form chat experience.

**Consequences:**
- ✅ Minimal dependencies (just `groq` + pandas); nothing to embed, index, or rebuild.
- ✅ Answers grounded in real (pre-scored) numbers from the CSV.
- ⚠️ Context must be selected sensibly per question; very broad questions get summary-level stats only — acceptable for v1 scope.

## ADR-7: Territory map at country level only

**Context:** The only geographic field in any source dataset is `Country` (Online
Retail). There are no cities, regions, or lat/longs; inventing finer geography would be
fabrication.

**Decision:** The Territory Map page aggregates revenue by country and renders a Folium
choropleth at country resolution. The page label and docs state "country-level only".

**Alternatives:**
- Fake lat/long per customer via random jitter — rejected: dishonest and misleading.
- Skip the map entirely — rejected: geography is a manager-level question and a strong demo visual.

**Consequences:**
- ✅ Honest, robust, one clean visual; trivial to maintain.
- ⚠️ Coarse resolution — acceptable because the data supports nothing finer; documented in PRD/README.

## ADR-8: Drop Bank `duration` (target leakage)

**Context:** In Bank Marketing, `duration` (last contact length, seconds) is only known
*after* the call ends. It dominates models trained on it, but is unavailable at
decision time — keeping it would inflate metrics and model a useless rule ("longer
calls win").

**Decision:** `01_clean_data.py` drops `duration` before anything downstream. The
term-deposit label `y` is used as a stand-in for B2B lead conversion, and this proxy
nature is stated in the README/PRD.

**Alternatives:**
- Keep `duration` and report high ROC-AUC — rejected: leakage; the demo would be lying about its own accuracy.
- Keep it only as a post-call feature — rejected: adds confusion for zero demo value.

**Consequences:**
- ✅ Honest metrics; features are all knowable at "time of call decision" — the realistic sales scenario.
- ⚠️ Lower headline ROC-AUC than published benchmarks — accepted and explained in docs.

## ADR-9: Deploy on Streamlit Community Cloud

**Context:** Need free hosting for a Streamlit app directly from GitHub, with no DevOps.

**Decision:** Deploy the app on Streamlit Community Cloud from the `main` branch. Groq
credentials are entered as app Secrets (TOML) in the Cloud dashboard; locally they stay
in `.env`. Repo stays lean (see ADR-10/11) so builds fit free-tier limits.

**Alternatives:**
- Hugging Face Spaces — viable free fallback, but Streamlit Cloud is purpose-built for Streamlit (native secrets, simpler deploys).
- Heroku/Railway free tiers — rejected: credit-card gates / sleep-time limitations.
- Self-hosting — rejected: violates the $0, zero-ops constraint.

**Consequences:**
- ✅ One-click deploy from GitHub; free; secrets handled natively.
- ⚠️ Limited RAM/CPU → another reason the app only *loads* artifacts (ADR-10).
- ⚠️ App sleeps when idle — first visit after sleep is slower; acceptable for a demo.

## ADR-10: Precompute scores; the app never retrains on startup

**Context:** Streamlit reruns the whole script on every interaction, and the Cloud free
tier is resource-limited. Training at startup would make cold starts take minutes and
risk OOM kills.

**Decision:** Script `04_score_customers.py` scores all synthetic customers offline and
writes `salescopilot_customers.csv` (probabilities + top drivers + segments). The app
loads that CSV and the saved models/explainers via `st.cache_resource`/`st.cache_data`
— read-only, no fitting, no re-scoring at runtime.

**Alternatives:**
- Train/load-then-predict in the app on each session — rejected: slow, quota-wasting, OOM risk.
- Streamlit singleton training with a lock — rejected: complexity for zero demo value.

**Consequences:**
- ✅ Cold load < 10 s; page switches < 2 s; Cloud-safe memory footprint.
- ✅ Deterministic demo: numbers never change mid-session.
- ⚠️ Scores are as fresh as the last pipeline run — fine for batch data; "re-run scripts 01–04" is the documented refresh path.

## ADR-12: RandomForest only — HistGradientBoosting DLL blocked in this environment

**Context:** The task allows RandomForest or HistGradientBoosting, selected by
cross-validated ROC-AUC. The `02_train_models.py` script imports both candidates.

**Decision:** After import, `HistGradientBoostingClassifier` fails with
`ImportError: DLL load failed while importing splitting: An Application Control
policy has blocked this file` in both the global interpreter and the repo venv.
This is an environment restriction outside the project's control. `02` therefore
trains and compares only `RandomForestClassifier`. The selection loop is kept
intact so adding HistGradientBoosting back later requires only re-enabling the
candidate.

**Alternatives:**
- Debug/fix the blocked DLL — rejected: requires admin/IT policy change; not a project concern.
- Use a pure-Python fallback — rejected: no equivalent tree ensemble in scikit-learn without the native DLL.
- Switch to xgboost/lightgbm — rejected: would require an ADR and adds heavy dependencies; RandomForest alone is sufficient for the demo targets.

**Consequences:**
- ✅ Training runs; honest ROC-AUC reported for RandomForest.
- ✅ No code change needed if the DLL is unblocked later.
- ⚠️ Only one candidate is compared; "selection" is trivial but the path is ready.

## ADR-13: Default Groq model id — openai/gpt-oss-20b

**Context:** `DEFAULT_GROQ_MODEL` in `src/config.py` was a placeholder awaiting
verification against Groq docs.

**Decision:** Verified against https://console.groq.com/docs/models on 2026-12-26:
`llama-3.3-70b-versatile` is deprecated (free/developer shutdown 2026-08-16).
The default is now `openai/gpt-oss-20b` (a current production model), overridable
via the `GROQ_MODEL` env var / Streamlit Cloud Secrets.

**Alternatives:**
- Keep `llama-3.3-70b-versatile` — rejected: deprecated, requests fail for free tier.
- `openai/gpt-oss-120b` — rejected: larger, slower, unnecessary for a demo.
- `qwen/qwen3.8-27b` — rejected: preview model, may be discontinued.

**Consequences:**
- ✅ Default model id is current and functional.
- ⚠️ Owner must still supply their own `GROQ_API_KEY` (blocker).
- ⚠️ Model availability on Groq free tier can change; `GROQ_MODEL` override lets us adapt without code changes.

## ADR-11: Commit processed samples + model artifacts, not raw data

**Context:** Raw inputs total ~30 MB (including a 24 MB xlsx); Streamlit Cloud and
`git` clones suffer with large blobs, and dataset licenses favor linking over redistribution.

**Decision:** `data/raw/` is gitignored. `01` writes cleaned files to `data/processed/`,
of which a small **sample** (a few hundred rows) is committed for transparency; full
cleaned files stay local. `models/` artifacts and `salescopilot_customers.csv` are small
and committed so the Cloud app works straight from the repo.

**Alternatives:**
- Commit everything — rejected: repo bloat, slow Cloud builds, licensing risk.
- Commit nothing; re-download in the app — rejected: Cloud app can't fetch Kaggle/UCI reliably at boot and must not retrain (ADR-10).

**Consequences:**
- ✅ Small repo, fast clone + Cloud deploy, reproducible artifacts.
- ✅ Anyone can verify schema/columns from samples without downloading 30 MB.
- ⚠️ Full pipeline rerun requires downloading the raw datasets manually — documented in README quickstart.

## ADR-14: Demo-grade access gate (login + two roles) — not enterprise security

**Context:** The PRD listed login/multi-user as a non-goal, but the reviewer-facing demo
needs an access gate so the app isn't wide-open and so both personas (Sam the rep,
Maya the manager) can be demonstrated one-click. This is a portfolio demo with
synthetic data, so the gate must be honest about its limits: it keeps casual visitors
out, it is not enterprise authentication or authorization.

**Decision:** Add `src/auth.py` — a single guard function `require_login(roles=...)`
called at the top of `app.py` and every page module (including pages opened directly
by URL). Passwords are stored only as bcrypt hashes, read from `.env` (local) or
Streamlit Secrets (cloud) via `src/config.py` env vars `AUTH_REP_PASSWORD_HASH` /
`AUTH_MANAGER_PASSWORD_HASH` (usernames `AUTH_REP_USERNAME` / `AUTH_MANAGER_USERNAME`,
defaults `sam` / `maya`). Verification uses `bcrypt.checkpw` with a dummy-hash
fallback for unknown users so there are no username-enumeration timing hints, and
errors are always generic ("Invalid username or password"). A per-session lockout
with 30s backoff triggers after 5 failed attempts. Auth state lives in
`st.session_state` with a 60-minute inactivity timeout. The login page offers one-click
"Continue as demo Rep (Sam)" and "Continue as demo Manager (Maya)" buttons (no
password) and lists the demo accounts plus the synthetic-data note. Role-based page
visibility hides/blocks manager-only pages from reps. `bcrypt` is the only new
runtime dependency (added to `requirements.txt` with justification below).

**Alternatives:**
- Streamlit `st.login` / OIDC (Google sign-in) — rejected for v1: requires an OAuth
  provider setup that isn't trivial on Streamlit Community Cloud and adds complexity
  out of proportion to a demo; documented as a future option instead.
- Full password-based auth with email verification, password reset, etc. — rejected:
  enterprise scope; the demo only needs a gate and two one-click personas.
- No gate at all (keep PRD non-goal) — rejected: the app would be wide open and
  reviewers couldn't demo role gating.

**Consequences:**
- ✅ Simple, honest demo gate; one guard function reused everywhere; no auth logic
  duplicated in pages; direct URL access blocked.
- ✅ No plaintext passwords/hashes in code, docs, logs or git (`.env` gitignored;
  only `.env.example` committed with placeholders).
- ⚠️ Demo-grade only: bcrypt with a static salt cost, no rate limiting across
  sessions, no MFA, no password rotation, session cookie not bound to anything —
  stated explicitly in the README and ADR-14.
- ⚠️ Demo accounts (`sam`/`maya`) and one-click buttons mean anyone can enter either
  role — acceptable because all data is synthetic and the gate is access control,
  not authorization of sensitive data.
- +1 small dependency: `bcrypt>=4.2`.

## ADR-15: Shared design system (`src/ui.py` + `.streamlit/config.toml`)

**Context:** The 10 pages had inconsistent, bare-bones Streamlit chrome (default
fonts, colors, spacing, no theme). The redesign target is a polished, modern SaaS
dashboard (Linear/Stripe/Notion feel) consistent across every page.

**Decision:** One palette (primary blue #2563eb, accent teal, success/warning/danger,
slate neutrals), one font (Google Fonts Inter with system fallback), light/dark theme
via CSS variables (`data-theme` on `.stApp`, toggled in the sidebar), and a shared
Plotly template (`src/plotting.py`). Reusable components in `src/ui.py`: page header,
KPI cards, section cards, risk/tier/segment badges, empty/error states, AI-generated
label, footer with honesty disclaimer. Navigation via `st.navigation` with grouped
sections, icons, and a branded sidebar header (user + role + Log out). Default Streamlit
chrome hidden via the supported `client.toolbarMode = "viewer"` config option, not
DOM hacks.

**Alternatives:**
- Custom HTML/CSS theme per page — rejected: inconsistent, hard to maintain.
- Streamlit native theming only (`config.toml` theme) — rejected: insufficient for
  cards, badges, chips; CSS needed regardless.
- Component library (e.g. shadcn) — rejected: not available for Streamlit; heavy.

**Consequences:**
- ✅ Consistent look on every page, light/dark readable, responsive (stacking on
  narrow screens), accessible contrast and font sizes.
- ⚠️ Heavy use of `unsafe_allow_html` for components — acceptable because all
  rendered strings are app-controlled (no user-generated HTML).
- ⚠️ `st.components.v1.html` used for the theme script (deprecation warning in
  Streamlit 1.65; migrates to `st.iframe` when needed).

## ADR-16: Pluggable LLM provider — Groq (default) or NVIDIA NIM

**Context:** The owner has an NVIDIA API key and wants to use the Nemotron model
(`nvidia/nemotron-3.5-super-vl-120b-a12b`) instead of (or in addition to) Groq.
`src/llm.py` was originally Groq-only.

**Decision:** Make `src/llm.py` provider-aware via the `LLM_PROVIDER` env var
(`groq` default, `nvidia` optional). Each provider's key (`GROQ_API_KEY` /
`NVIDIA_API_KEY`) and default model id (`DEFAULT_GROQ_MODEL` /
`DEFAULT_NVIDIA_MODEL`) live once in `src/config.py` and are overridable via
`GROQ_MODEL` / `NVIDIA_MODEL`. NVIDIA calls go through the OpenAI-compatible
client pointed at `https://integrate.api.nvidia.com/v1`. All other behavior
(retry ≥2 on 429/5xx/timeout, response cache, latency/outcome logging, offline
sample fallback, "AI-generated (demo)" label) is identical for both providers.

**Alternatives:**
- Keep Groq-only — rejected: owner has an NVIDIA key and wants Nemotron.
- Add a second LLM module for NVIDIA — rejected: violates the single-helper rule
  (PRD FR-3.1) and duplicates retry/cache/logging logic.
- Hardcode the model id or key — rejected: violates the no-hardcoded-secrets rule.

**Consequences:**
- ✅ Owner can switch providers by setting `LLM_PROVIDER=nvidia` and adding
  `NVIDIA_API_KEY` to `.env` (local) or Streamlit Secrets (cloud).
- ✅ No keys or model names hardcoded anywhere; model id defined once per provider
  in `config.py`.
- ✅ All four copilot pages (7–10) and the chatbot work unchanged with either
  provider.
- ⚠️ `openai` Python package added to `requirements.txt` (needed for NVIDIA's
  OpenAI-compatible endpoint).
