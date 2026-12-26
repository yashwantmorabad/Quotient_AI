"""SalesCopilot AI — Streamlit entry point.

Wires up the 10-page navigation, loads cached artifacts (customers + models +
metrics), enforces the missing-artifact guard and shows the honesty disclaimer.
Individual page modules live in ``pages/`` and import shared state from
``src/app_state.py``. The app never trains or re-scores (ADR-10).
"""

from pathlib import Path

import streamlit as st

from src.app_state import (
    load_customers,
    load_metrics,
    missing_artifact_guard,
    render_disclaimer,
    render_sidebar_metrics,
)

st.set_page_config(
    page_title="SalesCopilot AI",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Load cached artifacts (shared with every page via st.cache_*).
load_customers()
metrics = load_metrics()

# Guard: refuse to render if the pipeline hasn't been run.
missing_artifact_guard()

st.sidebar.title("🤖 SalesCopilot AI")
st.sidebar.caption("Synthetic sales copilot · $0 stack · proxy data")
st.sidebar.info(
    "All customers and predictions are synthetic / trained on public proxy "
    "datasets — illustrative, not real business predictions."
)
render_sidebar_metrics(metrics)
st.sidebar.divider()
render_disclaimer()

_PAGE_SPECS = [
    ("pages/1_Leads.py", "Leads", "📋", True),
    ("pages/2_Deals_Win_Loss.py", "Deals Win/Loss", "🤝", False),
    ("pages/3_Customers_Churn.py", "Customers Churn", "⚠️", False),
    ("pages/4_Revenue_Forecast.py", "Revenue Forecast", "📈", False),
    ("pages/5_Territory_Map.py", "Territory Map", "🗺️", False),
    ("pages/6_Customer_DNA.py", "Customer DNA", "🧬", False),
    ("pages/7_Email_Generator.py", "Email Generator", "✉️", False),
    ("pages/8_Objection_Handler.py", "Objection Handler", "🛡️", False),
    ("pages/9_Call_Summarizer.py", "Call Summarizer", "📞", False),
    ("pages/10_Sales_Chatbot.py", "Sales Chatbot", "💬", False),
]

pages = [
    st.Page(path, title=title, icon=icon, default=default)
    for path, title, icon, default in _PAGE_SPECS
    if Path(path).exists()
]
if not pages:
    st.error("No page modules found in `pages/`.")
    st.stop()

pg = st.navigation(pages)
pg.run()
