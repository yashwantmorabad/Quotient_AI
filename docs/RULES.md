# Rules — SalesCopilot AI (Quotient_AI)

House rules for every contributor **and every AI agent** working in this repo.
Related: [ARCHITECTURE.md](ARCHITECTURE.md) · [TASKS.md](TASKS.md)

---

## 1. Coding Conventions

- **Style:** PEP 8. Line length ≤ 100 chars. No unused imports/variables in committed code.
- **Type hints:** required on every function signature (including `-> None`).
- **Docstrings:** required on every module and public function — one-line summary + Args/Returns for anything non-trivial:

  ```python
  def score_churn(df: pd.DataFrame) -> pd.DataFrame:
      """Add churn_prob and churn_top_drivers columns to a customer dataframe.

      Args:
          df: Customers in the unified schema (see docs/DATA_DICTIONARY.md).

      Returns:
          The same dataframe with prediction columns added.
      """
  ```
- **Imports:** standard library → third-party → local (`src.`), one blank line between groups.
- **No dead code:** delete it; git keeps history. No commented-out blocks in commits.
- **f-strings** for formatting; `pathlib.Path` for all paths (never `os.path` string concat).

## 2. Naming Conventions

| Thing | Convention | Example |
|-------|-----------|---------|
| Scripts | `NN_verb_noun.py`, two-digit prefix, never renumber | `01_clean_data.py`, `04_score_customers.py` |
| Modules/classes | `snake_case` / `PascalCase` (PEP 8) | `src/llm.py`, `EmailGenerator` |
| Constants | `UPPER_SNAKE_CASE`, defined in `src/config.py` | `RANDOM_SEED = 42` |
| Dataframes | plural nouns (`customers`), single row = singular (`customer`) | `customers.loc[customer_id]` |
| Columns | unified schema names exactly as in DATA_DICTIONARY.md | `churn_prob`, `lead_score`, `win_prob` |
| Models/artifacts | lowercase, underscore-separated, one file per purpose | `churn_model.joblib`, `churn_preprocessor.joblib` |
| Streamlit pages | `pages/NN_Page_Name.py`, display order = number order | `pages/2_Deals_Win_Loss.py` |
| Branches | `feat/…`, `fix/…`, `docs/…` | `feat/shap-waterfall` |

## 3. Folder Rules

- `data/raw/` — original downloads only. **Never committed** (gitignored). Nothing in the app reads this folder.
- `data/processed/` — full cleaned files stay local; only a small **sample** of each is committed (ADR-11).
- `models/` — artifacts written by `02`, read by `04` and the app. Committed. Nothing else writes here.
- `src/` — importable helpers only. No script-level side effects on import (guard with `if __name__ == "__main__":`).
- `pages/` + `app.py` — UI only: no training, no writing to `data/`, no business logic that belongs in `src/`.
- `docs/` — Markdown docs; keep them updated in the same PR as the change they describe.
- A file that is only used by one script lives next to that concern — do not create "misc" or "utils_dump" folders.

## 4. Script Naming & Pipeline Order

```
01_clean_data.py → 02_train_models.py → 03_build_synthetic_customers.py → 04_score_customers.py
```

- Each script: reads from the folder implied by its number, writes to the next stage, prints a short run report, exits non-zero on failure.
- `02` and later must be re-runnable top-to-bottom after any earlier script changes.
- Never rename a numbered script (external references: docs, README, GIFs, muscle memory).

## 5. Git Workflow & Commit Messages

- Work on feature branches → open PR → merge to `main` with a clear title. `main` should always be deployable.
- **Commit format:** `type: short imperative summary` — types: `feat`, `fix`, `docs`, `data`, `refactor`, `chore`.
  - `feat: add SHAP waterfall to win/loss page`
  - `fix: coerce TotalCharges blanks to NaN in 01`
  - `docs: add unified schema to DATA_DICTIONARY`
- One logical change per commit; never mix model changes with doc edits.
- **Never commit:** `.env`, anything in `data/raw/`, `venv/`, `__pycache__/`, notebooks with output cells, API keys, > 5 MB files (samples must be trimmed first).
- Before pushing: `git status` — if you see `.env` or `data/raw/`, stop and check `.gitignore` (TODO: add `data/raw/` explicitly — see TASKS.md).

## 6. Secrets Handling

- All secrets live in `.env` (local) or Streamlit Cloud *Secrets* (deployed). `.env` is gitignored; only `.env.example` is committed.
- `.env.example` must list every variable with a placeholder and a comment — update it the moment a new variable appears.
- **Never** hardcode keys, tokens, or model names in code, notebooks, docs, or commit messages.
- If a secret ever lands in a commit: rotate the key immediately, then clean history.

## 7. Configuration: No Hardcoded Paths or Model Names

- All paths come from `src/config.py` via `pathlib` and are **relative to the repo root** — no `C:\Users\…` anywhere.
- The Groq model name comes from `GROQ_MODEL` (env) with a default defined **once** in `config.py` (TODO: pin the exact default model id when the Groq key is set up).
- Dataset filenames/column names live in `config.py` (or the top of the owning script) — no string literals scattered through pages.
- Random seed: `RANDOM_SEED = 42` from `config.py`, passed explicitly to every `random_state`/`np.random` call in `02` and `03`.

## 8. Logging

- Scripts (01–04): print concise progress (`[01] telco: 7043 rows in, 7032 out (11 dropped)`) and a final summary. Use the `logging` module with a module-level logger for anything beyond prints; no emoji spam, no debug prints.
- App pages: no prints; use `st.error` / `st.warning` / `st.info` / `st.toast` for user-facing state.
- Never log secrets, full prompts with customer data dumps, or raw API responses at info level.
- Every LLM call in `src/llm.py` logs: model name, latency, token counts (if available), and outcome (ok / cached / retried / failed).

## 9. LLM Failure Handling (all copilot pages)

Order of defense — every page gets this for free by calling `src/llm.py`:

1. **Cache first:** identical prompt (+ model) ⇒ return cached response, no API call.
2. **Retry:** on HTTP 429 / 5xx / timeout, retry with exponential backoff, ≥ 2 retries.
3. **Graceful degrade:** on final failure show a friendly `st.warning` + a pre-written sample output labeled *"sample (offline mode)"* — the page must never crash or render blank.
4. **Missing key:** if `GROQ_API_KEY` is absent, show setup instructions (`copy .env.example .env`) instead of attempting the call.
5. Every LLM answer is rendered with the label *AI-generated (demo)*.

## 10. Rules for AI Agents Working in This Repo

1. **Read before write:** check [DATA_DICTIONARY.md](DATA_DICTIONARY.md) for column names, [ARCHITECTURE.md](ARCHITECTURE.md) for component boundaries, and this file for style — then code.
2. **Respect the split:** pipeline scripts may read/write data and models; Streamlit pages may only read artifacts and call `src/llm.py`. Never add training to pages.
3. **One numbered script = one concern.** Don't smuggle cleaning into `02` or scoring into `03`.
4. **Follow §1–§9 exactly** (types, docstrings, seed, logging, failure handling). No "quick demo" code without hints/types.
5. **No new heavy dependencies** without updating `requirements.txt` + an ADR in DECISION.md. Do not re-add libraries that were deliberately removed.
6. **Never invent data values:** if a fact is unknown (metric result, model id, URL), write `TODO:` — do not fabricate numbers or file names.
7. **Keep commits small and typed (§5);** never touch `.env`, `data/raw/`, or the venv.
8. **Docs travel with code:** any behavior change (schema column, artifact name, prompt strategy) updates the matching doc in the same PR.
9. **Honesty rule:** every user-facing prediction/AI output carries its disclaimer; never present proxy or synthetic data as real.
10. **When unsure, ask or state assumptions** in the PR description rather than guessing silently.