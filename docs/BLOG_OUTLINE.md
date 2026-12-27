# Blog Post Outline — "Building SalesCopilot AI: a $0 AI sales copilot"

Working title: SalesCopilot AI: a full AI sales copilot on $0 of infrastructure
Author: (your name) · Project: Quotient_AI · Repo: GitHub

## 1. Hook / intro
- The problem: reps lose selling time to admin and guesswork; enterprise copilots
  (Einstein, Gong, Clari) are expensive and need CRM + real data.
- The demo: SalesCopilot AI — 10-page Streamlit app, four public datasets,
  synthetic customers, free Groq API, $0 stack. Deployable on Streamlit
  Community Cloud.

## 2. What it does (the 10 pages)
Short bullets: Leads scoring, Deals win/loss with SHAP waterfall, Churn risk,
Revenue forecast + MAPE, Territory map, Customer DNA, Email generator,
Objection handler, Call summarizer, Sales chatbot.

## 3. How it's built (the pipeline)
- 01 clean data (telco churn, bank marketing semicolon file, retail xlsx;
  drop `duration` leakage; fix TotalCharges blanks)
- 02 train models (RandomForest, cross-validated ROC-AUC, SHAP explainers,
  Prophet forecast with statsmodels fallback)
- 03 synthetic customers (~4,000, seeded, unified schema)
- 04 score + precompute (app never trains)
- Honesty: synthetic/proxy data, true metrics reported even when below target

## 4. The stack (all free)
Streamlit, scikit-learn, SHAP, Prophet/statsmodels, Plotly, Folium, Groq API.
No LangChain / vector store — direct Groq chat with injected pandas context.

## 5. Key decisions (ADRs)
- Unified customer schema; synthetic customers; `duration` dropped (leakage);
- Groq via one helper with retry + offline fallback; Prophet → statsmodels;
- Precomputed scores; country-level map only; Streamlit Community Cloud.

## 6. Results (honest numbers)
- Churn hold-out ROC-AUC ~0.84 (target ≥0.80 met)
- Lead hold-out ROC-AUC ~0.77 (target 0.75 — reported as-is)
- Forecast backtest MAPE ~36% (Prophet, 12 months of history — weak but honest)
- Cold load < 10 s; pages < 2 s; 12 pytest smoke tests pass

## 7. Limitations / what's not real
- Synthetic customers, proxy datasets, no CRM integration, no login, batch-only.
- Groq free-tier rate limits handled with cache + retry + offline fallback.

## 8. Try it / repo
- Link to deployed app + GitHub. Link to walkthrough (docs/WALKTHROUGH.md) for
  interview use.

## 9. Closing
A complete copilot demo you can run for $0 — designed to explain in an interview.
