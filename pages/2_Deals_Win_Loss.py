"""Page 2 — Deals Win/Loss: win probability with a SHAP waterfall (demo)."""

import pandas as pd
import streamlit as st

from src.app_state import (
    BANK_FEATURES,
    categorical_cols_for,
    load_customers,
    load_task_resources,
    missing_artifact_guard,
    render_disclaimer,
)
from src.plotting import drivers_bar, gauge_probability, shap_waterfall

missing_artifact_guard()
render_disclaimer()

st.title("🤝 Deals — Win/Loss")
st.caption("Pick a deal to see its win probability and the SHAP waterfall behind it "
           "(synthetic proxy data — illustrative, not a real deal).")

customers = load_customers()
w = load_task_resources("win")

cid = st.selectbox("Pick a customer / deal", customers["customer_id"].tolist(), index=0)
row = customers.set_index("customer_id").loc[cid]

w_cat = categorical_cols_for(w["preprocessor"], BANK_FEATURES)
Xw = w["preprocessor"].transform(row[BANK_FEATURES].to_frame().T)

k1, k2, k3 = st.columns(3)
k1.plotly_chart(gauge_probability(float(row["win_prob"]), "Win probability"),
                use_container_width=True)
k2.metric("Segment", row["segment"])
k3.metric("Recommended action", row["recommended_action"], help="")

st.divider()

st.subheader("SHAP waterfall — what drives this win probability")
st.plotly_chart(
    shap_waterfall(Xw, w["explainer"], w["feature_names"], w_cat,
                   title="Win-probability drivers"),
    use_container_width=True,
)

st.subheader("Top drivers")
st.plotly_chart(
    drivers_bar([row["win_top_driver_1"], row["win_top_driver_2"],
                 row["win_top_driver_3"]], title="Top 3 SHAP drivers (win)"),
    use_container_width=True,
)
st.caption("Green pushes the win probability up, red pushes it down. "
           "Synthetic and model-based — illustrative, not a real deal.")
