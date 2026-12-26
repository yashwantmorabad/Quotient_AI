"""Page 0 — Home: landing dashboard with hero, KPIs and the page guide."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from src.app_state import load_customers, missing_artifact_guard
from src.auth import ROLE_MANAGER, ROLE_REP, require_login
from src.ui import (
    ROLE_LABELS,
    ai_caption,
    footer,
    inject_css,
    kpi_card,
    page_header,
    page_link,
    section_card,
)

PAGE_ID = "0_Home"
PAGE_TITLE = "Home"
PAGE_ICON = "🏠"
PAGE_SECTION = "Sales Copilot"
PAGE_ROLES = (ROLE_REP, ROLE_MANAGER)
PAGE_DEFAULT = True

inject_css()
user = require_login(roles=PAGE_ROLES)
if user is None:
    st.stop()

missing_artifact_guard()

customers = load_customers()

page_header(
    "🏠",
    "Home",
    "Your sales copilot dashboard — who to call, what's at risk, and what's next.",
)

# ---- KPI row ------------------------------------------------------------ #
forecast_csv = Path("models") / "forecast" / "forecast.csv"
next_month = "n/a"
if forecast_csv.exists():
    monthly = pd.read_csv("data/processed/retail_monthly_revenue.csv")
    last_history = pd.to_datetime(monthly["month"]).max()
    forecast = pd.read_csv(forecast_csv)
    future = forecast[pd.to_datetime(forecast["month"]) > last_history]
    if not future.empty:
        next_month = f"${future.iloc[0]['yhat'] / 1e6:.2f}M"

hot_leads = int((customers["lead_tier"] == "A").sum())
high_churn = int((customers["churn_risk_band"] == "High").sum())

kpi_card("Total customers", f"{len(customers):,}")
kpi_card("Hot leads (Tier A)", f"{hot_leads}")
kpi_card("High churn risk", f"{high_churn}")
kpi_card(
    "Next-month revenue forecast",
    next_month,
    help_text="First future month in models/forecast/forecast.csv (proxy data).",
)

st.divider()

# ---- What you can do ---------------------------------------------------- #
role_label = ROLE_LABELS[user["role"]]
with section_card(
    "What you can do",
    icon="🧭",
    subtitle=f"Signed in as {role_label}. Manager-only pages appear in the sidebar for Maya's role.",
):
    cards = [
        (
            "📋 Leads",
            "Rank leads by score and call the hottest prospects first.",
            "pages/1_Leads.py",
            "📋",
        ),
        (
            "🧬 Customer DNA",
            "One 360° profile: churn, lead score, win chance, segment.",
            "pages/6_Customer_DNA.py",
            "🧬",
        ),
        (
            "✉️ Email Generator",
            "Draft follow-up / proposal / check-in emails with Groq.",
            "pages/7_Email_Generator.py",
            "✉️",
        ),
        (
            "🛡️ Objection Handler",
            "Response frameworks for the objections you hear most.",
            "pages/8_Objection_Handler.py",
            "🛡️",
        ),
        (
            "📞 Call Summarizer",
            "Paste a transcript → summary, sentiment, next steps.",
            "pages/9_Call_Summarizer.py",
            "📞",
        ),
        (
            "💬 Sales Chatbot",
            "Ask free-form questions about the customer data.",
            "pages/10_Sales_Chatbot.py",
            "💬",
        ),
    ]
    for row_start in (0, 3):
        cols = st.columns(3)
        for col, (title, desc, path, icon) in zip(
            cols, cards[row_start : row_start + 3]
        ):
            with col, section_card(title, icon=icon, subtitle=desc):
                page_link(path, label=f"Open {title}", icon=icon)

st.divider()

# ---- What the numbers mean ---------------------------------------------- #
with section_card("How to read this demo", icon="📊"):
    st.write(
        f"- **{len(customers):,} synthetic customers** built from three public "
        "proxy datasets (telco churn, bank marketing, e-commerce retail)."
    )
    st.write(
        f"- **{high_churn} customers** sit in the high churn-risk band — see "
        "Customers Churn (manager) for the ranked list and top drivers."
    )
    st.write(
        f"- **{hot_leads} Tier-A leads** — open Leads to work the top of the list first."
    )
    st.write(
        "- Every prediction and AI draft is a model/LLM output on synthetic data: "
        "illustrative, **not real business predictions**."
    )

ai_caption()

footer()
