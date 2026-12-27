"""Page 7 — Email Generator: draft a customer email via Groq (demo)."""

from __future__ import annotations

import streamlit as st

from src.app_state import load_customers, missing_artifact_guard
from src.auth import ROLE_MANAGER, ROLE_REP, require_login
from src.llm import available, generate, offline_sample
from src.ui import ai_caption, footer, inject_css, page_header, section_card

PAGE_ID = "7_Email_Generator"
PAGE_TITLE = "Email Generator"
PAGE_ICON = "✉️"
PAGE_SECTION = "Sales Copilot"
PAGE_ROLES = (ROLE_REP, ROLE_MANAGER)

inject_css()
user = require_login(roles=PAGE_ROLES)
if user is None:
    st.stop()

missing_artifact_guard()

customers = load_customers()

page_header(
    "✉️",
    "Email Generator",
    "Pick a customer and an email type to draft a follow-up (AI-generated, demo).",
)

draft = None
input_col, output_col = st.columns([1, 2], gap="medium")

with input_col:
    with section_card("Inputs", icon="📮"):
        cid = st.selectbox("Customer", customers["customer_id"].tolist(), index=0)
        email_type = st.selectbox(
            "Email type", ["Follow-up", "Proposal", "Check-in"], index=0
        )
        send_button = st.button("Generate email", type="primary", use_container_width=True)

    with section_card("Customer context", icon="👤"):
        row = customers.set_index("customer_id").loc[cid]
        st.write("**Segment:**", row["segment"])
        st.write("**Lead tier:**", row["lead_tier"])
        st.write("**Churn risk band:**", row["churn_risk_band"])
        st.write("**Recommended action:**", row["recommended_action"])

    if send_button:
        context = (
            f"Customer: {cid} ({row['source_dataset']})\n"
            f"Segment: {row['segment']} | Lead tier: {row['lead_tier']} | "
            f"Churn risk band: {row['churn_risk_band']} | Win probability: {row['win_prob']:.2f}\n"
            f"Recommended action: {row['recommended_action']}\n"
            f"Territory: {row['territory']} | Tenure: {int(row['tenure_months'])} months"
        )
        system = (
            "You are a helpful B2B sales assistant. Write a concise, professional, "
            "ready-to-send sales email in plain English. Do not invent facts about "
            "the customer beyond the context provided. End with a clear call to "
            "action. This is a synthetic demo, not real customer data."
        )
        user_prompt = (
            f"Write a {email_type.lower()} email to this customer.\n\n{context}\n"
            f"Email type: {email_type}"
        )
        if not available():
            st.warning("NVIDIA_API_KEY is not configured — showing an offline sample.")
            draft = offline_sample("email", name=cid)
        else:
            with st.spinner("Drafting with Groq…"):
                draft = generate(system, user_prompt)
            if draft is None:
                st.warning("Groq request failed — showing an offline sample.")
                draft = offline_sample("email", name=cid)

with output_col:
    with section_card("Draft email", icon="✉️"):
        if draft is None:
            st.info("Pick a customer and hit **Generate email** — the draft appears here.")
        else:
            st.text_area("Draft email (editable)", draft, height=200)
            ai_caption("Review before sending. Not real customer data.")

footer()
