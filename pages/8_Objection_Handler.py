"""Page 8 — Objection Handler: suggested response framework via Groq (demo)."""

from __future__ import annotations

import streamlit as st

from src.app_state import load_customers, missing_artifact_guard
from src.auth import ROLE_MANAGER, ROLE_REP, require_login
from src.llm import available, generate, offline_sample
from src.ui import ai_caption, footer, inject_css, page_header, section_card

PAGE_ID = "8_Objection_Handler"
PAGE_TITLE = "Objection Handler"
PAGE_ICON = "🛡️"
PAGE_SECTION = "Sales Copilot"
PAGE_ROLES = (ROLE_REP, ROLE_MANAGER)

inject_css()
user = require_login(roles=PAGE_ROLES)
if user is None:
    st.stop()

missing_artifact_guard()

customers = load_customers()

page_header(
    "🛡️",
    "Objection Handler",
    "Pick or type an objection and get a suggested response framework (AI-generated, demo).",
)

DEFAULT_OBJECTIONS = [
    "It's too expensive.",
    "We're already working with a competitor.",
    "I need to talk to my boss / procurement.",
    "Not a priority right now.",
    "We don't have the budget this quarter.",
    "Send me some information and I'll get back to you.",
]

draft = None
input_col, output_col = st.columns([1, 2], gap="medium")

with input_col:
    with section_card("Objection", icon="💬"):
        objection = st.selectbox("Choose an objection", DEFAULT_OBJECTIONS, index=0)
        custom_objection = st.text_input("…or type your own", value="")
        if custom_objection.strip():
            objection = custom_objection.strip()

        cid = st.selectbox(
            "Customer context (optional)",
            ["(none)"] + customers["customer_id"].tolist(),
            index=0,
        )

        get_response = st.button("Get response", type="primary", use_container_width=True)

    if get_response:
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
        user_prompt = f'Objection: "{objection}"{context}'
        if not available():
            st.warning("NVIDIA_API_KEY is not configured — showing an offline sample.")
            draft = offline_sample("objection")
        else:
            with st.spinner("Thinking with Groq…"):
                draft = generate(system, user_prompt)
            if draft is None:
                st.warning("Groq request failed — showing an offline sample.")
                draft = offline_sample("objection")

with output_col:
    with section_card("Suggested response", icon="✨"):
        if draft is None:
            st.info("Pick an objection and hit **Get response** — the framework appears here.")
        else:
            st.text_area("Suggested response (editable)", draft, height=200)
            ai_caption("Not a real sales conversation.")

footer()
