"""SalesCopilot AI — Streamlit entry point.

Flow on every run:

1. ``src.auth.require_login()`` renders the branded login screen and returns
   ``None`` when nobody is signed in — the login page is the first screen.
2. Once signed in, a branded sidebar (user + role + "Log out") is rendered and
   ``st.navigation`` serves role-based, grouped page sections.
3. Every page module also calls ``require_login(roles=...)`` at its top, so
   pages opened directly by URL are blocked and never leak data.

Auth logic lives once in ``src/auth.py``; pages contain none. Page metadata
(title, icon, section, allowed roles) is read from the page sources with AST
parsing — page modules are never imported here, so nothing renders twice.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path

import streamlit as st

from src.app_state import (
    load_customers,
    load_metrics,
    render_disclaimer,
    render_sidebar_metrics,
)
from src.auth import logout, require_login
from src.ui import ROLE_LABELS, inject_css, logo_html

st.set_page_config(
    page_title="SalesCopilot AI",
    page_icon="assets/logo.png",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_css()


@dataclass
class PageSpec:
    path: str
    title: str
    icon: str
    section: str
    roles: tuple[str, ...] | None  # None = every signed-in role
    default: bool


PAGE_FILES = [
    "pages/0_Home.py",
    "pages/1_Leads.py",
    "pages/2_Deals_Win_Loss.py",
    "pages/3_Customers_Churn.py",
    "pages/4_Revenue_Forecast.py",
    "pages/5_Territory_Map.py",
    "pages/6_Customer_DNA.py",
    "pages/7_Email_Generator.py",
    "pages/8_Objection_Handler.py",
    "pages/9_Call_Summarizer.py",
    "pages/10_Sales_Chatbot.py",
]

# Names referenced inside PAGE_ROLES tuples in page sources.
_ROLE_NAMES = {"ROLE_REP": "rep", "ROLE_MANAGER": "manager"}
_META_KEYS = {"PAGE_TITLE", "PAGE_ICON", "PAGE_SECTION", "PAGE_ROLES", "PAGE_DEFAULT"}


def _eval_meta_value(node, names):
    """Evaluate a metadata constant: literals, or tuples of role names."""
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Tuple):
        return tuple(_eval_meta_value(e, names) for e in node.elts)
    if isinstance(node, ast.Name):
        return names[node.id]
    raise ValueError(f"unsupported metadata expression: {ast.dump(node)}")


def _parse_meta(path: str) -> dict:
    """Parse ``PAGE_*`` constants from a page source without executing it."""
    source = Path(path).read_text(encoding="utf-8")
    tree = ast.parse(source)
    meta: dict = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in _META_KEYS:
                    meta[target.id] = _eval_meta_value(node.value, _ROLE_NAMES)
    return meta


def load_page_specs() -> list[PageSpec]:
    """Load page metadata from page sources (AST parse — no import side effects)."""
    specs: list[PageSpec] = []
    for path in PAGE_FILES:
        if not Path(path).exists():
            continue
        meta = _parse_meta(path)
        specs.append(
            PageSpec(
                path=path,
                title=meta.get("PAGE_TITLE", Path(path).stem),
                icon=meta.get("PAGE_ICON", "📄"),
                section=meta.get("PAGE_SECTION", "Sales Copilot"),
                roles=meta.get("PAGE_ROLES"),
                default=bool(meta.get("PAGE_DEFAULT", False)),
            )
        )
    return specs


def render_sidebar_header(user: dict[str, str], metrics: dict) -> None:
    """Branded sidebar header: logo mark, signed-in user/role, Log out, theme."""
    st.sidebar.markdown(
        logo_html(mark="S", name="SalesCopilot <em>AI</em>", sub=None),
        unsafe_allow_html=True,
    )
    st.sidebar.markdown(f"**{user['username']}**")
    role_label = ROLE_LABELS.get(user["role"], user["role"])
    st.sidebar.caption(f"{role_label} · signed in via {user['auth_method']}")
    st.sidebar.button(
        "Log out", key="sc_logout", on_click=logout, use_container_width=True
    )
    st.sidebar.divider()
    st.sidebar.selectbox(
        "Theme", ["Dark", "Light"], key="sc_theme", help="Dark or light mode."
    )
    st.sidebar.divider()
    st.sidebar.header("Model metrics (hold-out)")
    render_sidebar_metrics(metrics)
    st.sidebar.divider()
    render_disclaimer()


# ---- Login gate: first screen when not authenticated -------------------- #

user = require_login()  # any signed-in role may open the app
if user is None:
    # Hide the auto page-list sidebar on the login screen; it reappears once
    # signed in, when st.navigation renders the role-based menu instead.
    st.markdown(
        '<style>[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"]'
        " {display: none !important;}</style>",
        unsafe_allow_html=True,
    )
    # Login screen already rendered by require_login(); nothing else to show.
    st.stop()

# ---- Warm up shared cached artifacts ------------------------------------ #
load_customers()
metrics = load_metrics()

# ---- Branded sidebar (shared by every page) ----------------------------- #
render_sidebar_header(user, metrics)

# ---- Role-based, grouped navigation ------------------------------------- #
pages_by_section: dict[str, list[st.Page]] = {}
for spec in load_page_specs():
    if spec.roles is None or user["role"] in spec.roles:
        pages_by_section.setdefault(spec.section, []).append(
            st.Page(
                spec.path,
                title=spec.title,
                icon=spec.icon,
                default=spec.default,
            )
        )

if not pages_by_section:
    st.error("No pages are available for your role.")
    st.stop()

pg = st.navigation(pages_by_section)
pg.run()