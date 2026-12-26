"""Page 8 — Objection Handler: suggested response framework via Groq (demo)."""

import streamlit as st

from src.app_state import (
    load_customers,
    missing_artifact_guard,
    render_disclaimer,
)
from src.llm import available, generate, offline_sample

missing_artifact_guard()
render_disclaimer()

st.title("🛡️ Objection Handler")
st.caption("Pick or type an objection and get a suggested response framework (AI-generated, demo).")

DEFAULT_OBJECTIONS = [
    "It's too expensive.",
    "We're already working with a competitor.",
    "I need to talk to my boss / procurement.",
    "Not a priority right now.",
    "We don't have the budget this quarter.",
    "Send me some information and I'll get back to you.",
]

objection = st.selectbox("Choose an objection", DEFAULT_OBJECTIONS, index=0)
custom_objection = st.text_input("…or type your own", value="")
if custom_objection.strip():
    objection = custom_objection.strip()

customers = load_customers()
cid = st.selectbox(
    "Customer context (optional)", ["(none)"] + customers["customer_id"].tolist(), index=0
)

if st.button("Get response", type="primary"):
    context = ""
    if cid != "(none)":
        row = customers.set_index("customer_id").loc[cid]
        context = (
            f"\nCustomer context: {cid}, segment {row['segment']}, "
            f"churn risk band {row['churn_risk_band']}, "
            f"recommended action: {row['recommended_action']}."
        )
    system = (
        "You are a sales coach. Given a sales objection, suggest a concise "
        "response framework: (1) acknowledge and validate, (2) ask one "
        "clarifying question, (3) reframe to value, (4) propose a next step. "
        "Keep it short and practical. This is a synthetic demo, not real "
        "customer data."
    )
    user = f"Objection: \"{objection}\"{context}"
    if not available():
        st.warning("GROQ_API_KEY is not configured — showing an offline sample.")
        st.text_area("Suggested response", offline_sample("objection"), height=300)
    else:
        with st.spinner("Thinking with Groq…"):
            draft = generate(system, user)
        if draft is None:
            st.warning("Groq request failed — showing an offline sample.")
            draft = offline_sample("objection")
        st.text_area("Suggested response (editable)", draft, height=300)
    st.caption("AI-generated (demo) — not a real sales conversation.")
