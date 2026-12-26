"""Page 2 — Deals Win/Loss: win probability with a SHAP waterfall (demo)."""

from __future__ import annotations

import streamlit as st

from src.app_state import (
    BANK_FEATURES,
    categorical_cols_for,
    load_customers,
    load_task_resources,
    missing_artifact_guard,
)
from src.auth import ROLE_MANAGER, require_login
from src.plotting import drivers_bar, gauge_probability, shap_waterfall
from src.ui import ai_caption, footer, inject_css, kpi_card, page_header, section_card

PAGE_ID = "2_Deals_Win_Loss"
PAGE_TITLE = "Deals — Win/Loss"
PAGE_ICON = "🤝"
PAGE_SECTION = "Sales Manager"
PAGE_ROLES = (ROLE_MANAGER,)

inject_css()
user = require_login(roles=PAGE_ROLES)
if user is None:
    st.stop()

missing_artifact_guard()

customers = load_customers()
w = load_task_resources("win")

page_header(
    "🤝",
    "Deals — Win/Loss",
    "Pick a deal to see its win probability and the SHAP waterfall behind it "
    "(synthetic proxy data — illustrative, not a real deal).",
)

cid = st.selectbox("Pick a customer / deal", customers["customer_id"].tolist(), index=0)
row = customers.set_index("customer_id").loc[cid]

w_cat = categorical_cols_for(w["preprocessor"], BANK_FEATURES)
Xw = w["preprocessor"].transform(row[BANK_FEATURES].to_frame().T)

k1, k2, k3 = st.columns(3)
with k1:
    st.plotly_chart(
        gauge_probability(float(row["win_prob"]), "Win probability"),
        use_container_width=True,
    )
with k2:
    kpi_card("Segment", str(row["segment"]))
with k3:
    kpi_card("Recommended action", str(row["recommended_action"]))

st.divider()

with section_card(
    "SHAP waterfall — what drives this win probability",
    icon="🧮",
    subtitle="Green pushes the win probability up, red pushes it down.",
):
    st.plotly_chart(
        shap_waterfall(
            Xw,
            w["explainer"],
            w["feature_names"],
            w_cat,
            title="Win-probability drivers",
        ),
        use_container_width=True,
    )

st.plotly_chart(
    drivers_bar(
        [row["win_top_driver_1"], row["win_top_driver_2"], row["win_top_driver_3"]],
        title="Top 3 SHAP drivers (win)",
    ),
    use_container_width=True,
)

ai_caption("Synthetic and model-based — illustrative, not a real deal.")
footer()
