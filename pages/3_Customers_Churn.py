"""Page 3 — Customers Churn: rank customers by churn risk with top drivers."""

import pandas as pd
import streamlit as st

from src.app_state import (
    load_customers,
    missing_artifact_guard,
    render_disclaimer,
)
from src.plotting import drivers_bar, gauge_probability

missing_artifact_guard()
render_disclaimer()

st.title("⚠️ Customers — Churn Risk")
st.caption("Customers sorted by churn risk so retention calls go to the right people.")

customers = load_customers()

c1, c2, c3 = st.columns(3)
c1.metric("Customers", f"{len(customers):,}")
c2.metric("Mean churn probability", f"{customers['churn_prob'].mean()*100:.1f}%")
c3.metric("High risk band", int((customers["churn_risk_band"] == "High").sum()))

st.divider()

band_opts = ["All", "Low", "Medium", "High"]
seg_opts = ["All"] + sorted(customers["segment"].dropna().unique().tolist())
f_band = st.selectbox("Filter by risk band", band_opts, index=0)
f_seg = st.selectbox("Filter by segment", seg_opts, index=0)

df = customers.copy()
if f_band != "All":
    df = df[df["churn_risk_band"] == f_band]
if f_seg != "All":
    df = df[df["segment"] == f_seg]

df = df.sort_values("churn_prob", ascending=False)

st.subheader("Customers by churn risk")
show_cols = [
    "customer_id", "source_dataset", "churn_prob", "churn_risk_band", "segment",
    "recommended_action", "churn_top_driver_1", "churn_top_driver_2",
    "churn_top_driver_3",
]
st.dataframe(
    df[show_cols].head(50),
    use_container_width=True,
    hide_index=True,
    column_config={
        "churn_prob": st.column_config.NumberColumn("churn prob", format="%.3f"),
        "customer_id": st.column_config.TextColumn("customer"),
    },
)

st.divider()

st.subheader("Customer inspector")
cid = st.selectbox("Pick a customer", df["customer_id"].head(100).tolist())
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
        [row["churn_top_driver_1"], row["churn_top_driver_2"], row["churn_top_driver_3"]],
        title="Top SHAP drivers (churn)",
    ),
    use_container_width=True,
)
st.caption("Probabilities and drivers are synthetic and model-based — illustrative, not real predictions.")
