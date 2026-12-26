"""Page 3 — Customers Churn: rank customers by churn risk with top drivers."""

from __future__ import annotations

import streamlit as st

from src.app_state import load_customers, missing_artifact_guard
from src.auth import ROLE_MANAGER, require_login
from src.plotting import drivers_bar, gauge_probability
from src.ui import (
    DANGER,
    SUCCESS,
    WARNING,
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

PAGE_ID = "3_Customers_Churn"
PAGE_TITLE = "Customers — Churn Risk"
PAGE_ICON = "⚠️"
PAGE_SECTION = "Sales Manager"
PAGE_ROLES = (ROLE_MANAGER,)

inject_css()
user = require_login(roles=PAGE_ROLES)
if user is None:
    st.stop()

missing_artifact_guard()

customers = load_customers()

page_header(
    "⚠️",
    "Customers — Churn Risk",
    "Customers sorted by churn risk so retention calls go to the right people.",
)

# ---- KPI row ------------------------------------------------------------ #
k1, k2, k3 = st.columns(3)
with k1:
    kpi_card("Customers", f"{len(customers):,}")
with k2:
    kpi_card("Mean churn probability", f"{customers['churn_prob'].mean() * 100:.1f}%")
with k3:
    kpi_card("High risk band", f"{int((customers['churn_risk_band'] == 'High').sum())}")

st.divider()

# ---- Filters ------------------------------------------------------------ #
f1, f2 = st.columns(2)
band_opts = ["All", "Low", "Medium", "High"]
seg_opts = ["All"] + sorted(customers["segment"].dropna().unique().tolist())
with f1:
    f_band = st.selectbox("Filter by risk band", band_opts, index=0)
with f2:
    f_seg = st.selectbox("Filter by segment", seg_opts, index=0)

df = customers.copy()
if f_band != "All":
    df = df[df["churn_risk_band"] == f_band]
if f_seg != "All":
    df = df[df["segment"] == f_seg]
df = df.sort_values("churn_prob", ascending=False)

st.subheader("Customers by churn risk")
band_color = {"Low": SUCCESS, "Medium": WARNING, "High": DANGER}
band_kind = {"Low": "success", "Medium": "warning", "High": "danger"}
rows = []
for _, r in df.head(50).iterrows():
    band = str(r["churn_risk_band"])
    rows.append(
        "<tr>"
        f'<td class="sc-nowrap"><strong>{r["customer_id"]}</strong></td>'
        f"<td>{r['source_dataset']}</td>"
        f"<td>{badge_html(band, band_kind.get(band, 'neutral'))}</td>"
        f"<td>{progress_bar(float(r['churn_prob']), 1.0, color=band_color.get(band, DANGER))}</td>"
        f"<td>{r['segment']}</td>"
        f"<td>{r['recommended_action']}</td>"
        "</tr>"
    )

if rows:
    st.markdown(
        '<div class="sc-table-wrapper">'
        '<table class="sc-table">'
        "<thead><tr>"
        "<th>Customer</th><th>Source</th><th>Risk band</th><th>Churn prob.</th>"
        "<th>Segment</th><th>Recommended action</th>"
        "</tr></thead>"
        "<tbody>" + "".join(rows) + "</tbody>"
        "</table></div>",
        unsafe_allow_html=True,
    )
else:
    empty_state(
        "No customers match your filters.", "Try relaxing the band or segment filter."
    )

st.divider()

# ---- Customer inspector ------------------------------------------------- #
with section_card(
    "Customer inspector",
    icon="🔍",
    subtitle="Pick a customer to see their churn gauge and top SHAP drivers.",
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
                gauge_probability(float(row["churn_prob"]), "Churn probability"),
                use_container_width=True,
            )
        with g2:
            st.write("**Risk band:**", row["churn_risk_band"])
            st.write("**Segment:**", row["segment"])
            st.write("**Recommended action:**", row["recommended_action"])

        st.plotly_chart(
            drivers_bar(
                [
                    row["churn_top_driver_1"],
                    row["churn_top_driver_2"],
                    row["churn_top_driver_3"],
                ],
                title="Top SHAP drivers (churn)",
            ),
            use_container_width=True,
        )

ai_caption(
    "Probabilities and drivers are synthetic and model-based — illustrative, not real predictions."
)
footer()
