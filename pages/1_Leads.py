"""Page 1 — Leads: rank leads by score, filter, and inspect top drivers."""

import pandas as pd
import streamlit as st

from src.app_state import (
    feature_cols_for,
    load_customers,
    missing_artifact_guard,
    render_disclaimer,
)
from src.plotting import drivers_bar, gauge_score

missing_artifact_guard()
render_disclaimer()

st.title("📋 Leads")
st.caption("Rank leads by score so reps call the highest-value prospects first.")

customers = load_customers()

c1, c2, c3 = st.columns(3)
c1.metric("Total leads", f"{len(customers):,}")
c2.metric("Mean lead score", f"{customers['lead_score'].mean():.0f} / 100")
c3.metric("Tier A leads", int((customers["lead_tier"] == "A").sum()))

st.divider()

# Filters.
seg_opts = ["All"] + sorted(customers["segment"].dropna().unique().tolist())
tier_opts = ["All"] + sorted(customers["lead_tier"].dropna().unique().tolist())
f_seg = st.selectbox("Filter by segment", seg_opts, index=0)
f_tier = st.selectbox("Filter by tier", tier_opts, index=0)

df = customers.copy()
if f_seg != "All":
    df = df[df["segment"] == f_seg]
if f_tier != "All":
    df = df[df["lead_tier"] == f_tier]

df = df.sort_values("lead_score", ascending=False)

st.subheader("Top leads")
show_cols = [
    "customer_id", "source_dataset", "lead_score", "lead_tier", "segment",
    "recommended_action", "lead_top_driver_1", "lead_top_driver_2",
    "lead_top_driver_3",
]
st.dataframe(
    df[show_cols].head(50),
    use_container_width=True,
    hide_index=True,
    column_config={
        "lead_score": st.column_config.NumberColumn("score", format="%d"),
        "customer_id": st.column_config.TextColumn("customer"),
    },
)

st.divider()

# Customer inspector.
st.subheader("Customer inspector")
cid = st.selectbox("Pick a customer", df["customer_id"].head(100).tolist())
row = customers.set_index("customer_id").loc[cid]

g1, g2 = st.columns(2)
with g1:
    st.plotly_chart(gauge_score(int(row["lead_score"]), "Lead score"), use_container_width=True)
with g2:
    st.write("**Segment:**", row["segment"])
    st.write("**Tier:**", row["lead_tier"])
    st.write("**Recommended action:**", row["recommended_action"])

st.plotly_chart(
    drivers_bar(
        [row["lead_top_driver_1"], row["lead_top_driver_2"], row["lead_top_driver_3"]],
        title="Top SHAP drivers (lead score)",
    ),
    use_container_width=True,
)
st.caption("Scores and drivers are synthetic and model-based — illustrative, not real predictions.")
