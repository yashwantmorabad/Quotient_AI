"""Page 1 — Leads: rank leads by score, filter, and inspect top drivers."""

from __future__ import annotations

import streamlit as st

from src.app_state import load_customers, missing_artifact_guard
from src.auth import ROLE_MANAGER, ROLE_REP, require_login
from src.plotting import drivers_bar, gauge_score
from src.ui import (
    ai_caption,
    badge_html,
    empty_state,
    footer,
    inject_css,
    kpi_card,
    page_header,
    progress_bar,
    section_card,
)

PAGE_ID = "1_Leads"
PAGE_TITLE = "Leads"
PAGE_ICON = "📋"
PAGE_SECTION = "Sales Copilot"
PAGE_ROLES = (ROLE_REP, ROLE_MANAGER)

inject_css()
user = require_login(roles=PAGE_ROLES)
if user is None:
    st.stop()

missing_artifact_guard()

customers = load_customers()

page_header(
    "📋",
    "Leads",
    "Rank leads by score so reps call the highest-value prospects first.",
)

# ---- KPI row ------------------------------------------------------------ #
k1, k2, k3, k4 = st.columns(4)
with k1:
    kpi_card("Total leads", f"{len(customers):,}")
with k2:
    kpi_card("Mean lead score", f"{customers['lead_score'].mean():.0f} / 100")
with k3:
    kpi_card("Tier A leads", f"{int((customers['lead_tier'] == 'A').sum())}")
with k4:
    kpi_card("Segments", f"{customers['segment'].nunique()}")

st.divider()

# ---- Filters ------------------------------------------------------------ #
f1, f2 = st.columns(2)
seg_opts = ["All"] + sorted(customers["segment"].dropna().unique().tolist())
tier_opts = ["All"] + sorted(customers["lead_tier"].dropna().unique().tolist())
with f1:
    f_seg = st.selectbox("Filter by segment", seg_opts, index=0)
with f2:
    f_tier = st.selectbox("Filter by tier", tier_opts, index=0)

df = customers.copy()
if f_seg != "All":
    df = df[df["segment"] == f_seg]
if f_tier != "All":
    df = df[df["lead_tier"] == f_tier]
df = df.sort_values("lead_score", ascending=False)

st.subheader("Top leads")
tier_kind = {"A": "success", "B": "warning", "C": "danger"}
rows = []
for _, r in df.head(50).iterrows():
    tier = str(r["lead_tier"])
    rows.append(
        "<tr>"
        f'<td class="sc-nowrap"><strong>{r["customer_id"]}</strong></td>'
        f"<td>{r['source_dataset']}</td>"
        f"<td>{badge_html('Tier ' + tier, tier_kind.get(tier, 'neutral'))}</td>"
        f"<td>{progress_bar(float(r['lead_score']), 100.0)}</td>"
        f"<td>{r['segment']}</td>"
        f"<td>{r['recommended_action']}</td>"
        "</tr>"
    )
if rows:
    st.markdown(
        '<div class="sc-table-wrapper">'
        '<table class="sc-table">'
        "<thead><tr>"
        "<th>Customer</th><th>Source</th><th>Tier</th><th>Score</th>"
        "<th>Segment</th><th>Recommended action</th>"
        "</tr></thead>"
        "<tbody>" + "".join(rows) + "</tbody>"
        "</table></div>",
        unsafe_allow_html=True,
    )
else:
    empty_state(
        "No leads match your filters.", "Try relaxing the segment or tier filter."
    )

st.divider()

# ---- Customer inspector ------------------------------------------------- #
with section_card(
    "Customer inspector",
    icon="🔍",
    subtitle="Pick a customer to see their score gauge and top SHAP drivers.",
):
    pick_df = df.head(100)
    if pick_df.empty:
        st.info("No customers to inspect with the current filters.")
    else:
        cid = st.selectbox("Pick a customer", pick_df["customer_id"].tolist(), index=0)
        row = customers.set_index("customer_id").loc[cid]

        g1, g2 = st.columns(2)
        with g1:
            st.plotly_chart(
                gauge_score(int(row["lead_score"]), "Lead score"),
                use_container_width=True,
            )
        with g2:
            st.write("**Segment:**", row["segment"])
            st.write("**Tier:**", row["lead_tier"])
            st.write("**Recommended action:**", row["recommended_action"])

        st.plotly_chart(
            drivers_bar(
                [
                    row["lead_top_driver_1"],
                    row["lead_top_driver_2"],
                    row["lead_top_driver_3"],
                ],
                title="Top SHAP drivers (lead score)",
            ),
            use_container_width=True,
        )

ai_caption(
    "Scores and drivers are synthetic and model-based — illustrative, not real predictions."
)
footer()
