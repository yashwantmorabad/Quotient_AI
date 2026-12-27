"""Page 6 — Customer DNA: 360° profile combining churn, lead and win signals."""

from __future__ import annotations

import streamlit as st

from src.app_state import load_customers, missing_artifact_guard
from src.auth import ROLE_MANAGER, ROLE_REP, require_login
from src.plotting import drivers_bar, gauge_probability, gauge_score
from src.ui import ai_caption, footer, inject_css, page_header, section_card

PAGE_ID = "6_Customer_DNA"
PAGE_TITLE = "Customer DNA"
PAGE_ICON = "🧬"
PAGE_SECTION = "Sales Copilot"
PAGE_ROLES = (ROLE_REP, ROLE_MANAGER)

inject_css()
user = require_login(roles=PAGE_ROLES)
if user is None:
    st.stop()

missing_artifact_guard()

customers = load_customers()

page_header(
    "🧬",
    "Customer DNA",
    "One profile combining churn risk, lead score and win chance before a call.",
)

cid = st.selectbox("Pick a customer", customers["customer_id"].tolist(), index=0)
row = customers.set_index("customer_id").loc[cid]

st.divider()
k1, k2, k3 = st.columns(3)
with k1:
    st.plotly_chart(
        gauge_probability(float(row["churn_prob"]), "Churn probability"),
        use_container_width=True,
        theme=None,
    )
with k2:
    st.plotly_chart(
        gauge_score(int(row["lead_score"]), "Lead score"),
        use_container_width=True,
        theme=None,
    )
with k3:
    st.plotly_chart(
        gauge_probability(float(row["win_prob"]), "Win probability"),
        use_container_width=True,
        theme=None,
    )

with section_card(
    "Customer profile", icon="👤", subtitle="All signals are synthetic and model-based."
):
    c1, c2 = st.columns(2)
    with c1:
        st.write("**Customer:**", cid)
        st.write("**Source dataset:**", row["source_dataset"])
        st.write("**Segment:**", row["segment"])
        st.write("**Lead tier:**", row["lead_tier"])
        st.write("**Churn risk band:**", row["churn_risk_band"])
    with c2:
        st.write("**Recommended action:**", row["recommended_action"])
        st.write("**Territory:**", row["territory"])
        st.write("**Tenure:**", int(row["tenure_months"]), "months")
        st.write("**Avg monthly spend:**", f"{row['avg_monthly_spend']:.2f}")
        st.write("**Is active:**", "Yes" if row["is_active"] else "No")

st.divider()
st.subheader("Top drivers by model")
d1, d2, d3 = st.columns(3)
with d1:
    st.plotly_chart(
        drivers_bar(
            [
                row["churn_top_driver_1"],
                row["churn_top_driver_2"],
                row["churn_top_driver_3"],
            ],
            title="Churn",
        ),
        use_container_width=True,
        theme=None,
    )
with d2:
    st.plotly_chart(
        drivers_bar(
            [
                row["lead_top_driver_1"],
                row["lead_top_driver_2"],
                row["lead_top_driver_3"],
            ],
            title="Lead",
        ),
        use_container_width=True,
        theme=None,
    )
with d3:
    st.plotly_chart(
        drivers_bar(
            [row["win_top_driver_1"], row["win_top_driver_2"], row["win_top_driver_3"]],
            title="Win/loss",
        ),
        use_container_width=True,
        theme=None,
    )

ai_caption(
    "All signals are synthetic and model-based — illustrative, not real predictions."
)
footer()
