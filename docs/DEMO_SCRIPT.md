# Demo Script — GIF shot list (SalesCopilot AI)

For the owner to record a short demo GIF to embed in the README. Each shot is a
few seconds on the live/local app. All data is synthetic — caption it as a demo.

## Shot list (in order)

1. **Home / nav (2–3 s)** — Sidebar opens; show all 10 pages; honesty disclaimer banner visible.
2. **Leads page (5 s)** — Sort by lead score; filter to Tier A; hover a lead to see top-3 drivers.
3. **Deals Win/Loss (5 s)** — Pick a deal; win-probability gauge + SHAP waterfall (green/red drivers).
4. **Customers Churn (5 s)** — Sort by churn risk; High band highlighted; top-3 churn drivers per customer.
5. **Customer DNA (5 s)** — One profile: churn, lead score, win probability gauges + segment + recommended action.
6. **Revenue Forecast (4 s)** — History line → forecast with confidence band; MAPE badge + engine shown.
7. **Territory Map (4 s)** — Folium choropleth of revenue by country; note "country-level only"; unresolved countries listed.
8. **Email Generator (5 s)** — Pick customer + type → Groq draft email; editable text area; "AI-generated (demo)" label.
9. **Objection Handler (4 s)** — Pick "too expensive" → response framework.
10. **Call Summarizer (4 s)** — Paste transcript → summary, sentiment, next steps.
11. **Sales Chatbot (6 s)** — Type "Which customer has the highest churn risk?" → answer from injected data context (not the whole table).

## Recording tips
- Record at 1080p, hide the browser address bar / use Streamlit's `?` no.
- Add a caption: "Demo on synthetic data — illustrative, not real predictions."
- End on the repo URL + honesty note.

## Where it goes
Embed the GIF in `README.md` and publish with the blog post (docs/BLOG_OUTLINE.md).
