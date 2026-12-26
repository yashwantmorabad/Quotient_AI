"""AppTest renders of every page, logged out and logged in as each role.

Every page must show the login screen (or an access-denied notice) when not
authenticated, and must render without exceptions when logged in as rep or
manager. Manager-only pages must block rep access.

Run with: ``pytest`` from the repo root.
"""

from __future__ import annotations

import time
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from src.auth import ROLE_MANAGER, ROLE_REP

ROOT = Path(__file__).resolve().parents[1]
APP = str(ROOT / "app.py")

ALL_PAGES = [APP] + [
    str(ROOT / p)
    for p in [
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
]

MANAGER_ONLY = {
    str(ROOT / p)
    for p in [
        "pages/2_Deals_Win_Loss.py",
        "pages/3_Customers_Churn.py",
        "pages/4_Revenue_Forecast.py",
        "pages/5_Territory_Map.py",
    ]
}


def _sign_in(at, role: str) -> None:
    """Sign in as a demo user directly in session state (no UI clicking)."""
    username = "sam" if role == ROLE_REP else "maya"
    at.session_state["sc_auth_user"] = {
        "username": username,
        "role": role,
        "auth_method": "demo",
        "login_at": time.time(),
    }
    at.session_state["sc_auth_last_activity"] = time.time()


def _no_exception(at):
    assert not at.exception, at.exception


# --------------------------------------------------------------------------- #
# Logged out: every page shows the login screen and never leaks data
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("page", ALL_PAGES)
def test_page_logged_out_shows_login(page):
    at = AppTest.from_file(page)
    at.run(timeout=60)
    _no_exception(at)
    assert len(at.dataframe) == 0, [d.value for d in at.dataframe]
    # The login screen (username/password inputs) or an access-denied notice.
    has_login = len(at.text_input) >= 1
    has_denied = any("access" in (e.value or "").lower() for e in at.error)
    assert has_login or has_denied, f"{page} rendered neither login nor access denial"


# --------------------------------------------------------------------------- #
# Logged in as rep: rep pages render, manager pages are blocked
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("page", ALL_PAGES)
def test_page_logged_in_as_rep(page):
    at = AppTest.from_file(page)
    _sign_in(at, ROLE_REP)
    at.run(timeout=60)
    _no_exception(at)
    if page in MANAGER_ONLY:
        assert any("don't have access" in (e.value or "") for e in at.error), page
        assert len(at.dataframe) == 0
    else:
        assert not any("don't have access" in (e.value or "") for e in at.error), page


# --------------------------------------------------------------------------- #
# Logged in as manager: everything renders
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("page", ALL_PAGES)
def test_page_logged_in_as_manager(page):
    at = AppTest.from_file(page)
    _sign_in(at, ROLE_MANAGER)
    at.run(timeout=60)
    _no_exception(at)
    assert not any("don't have access" in (e.value or "") for e in at.error), page


# --------------------------------------------------------------------------- #
# Home page specifics (KPIs + page guide links)
# --------------------------------------------------------------------------- #


def test_home_page_renders_kpis():
    at = AppTest.from_file(APP)
    _sign_in(at, ROLE_REP)
    at.run(timeout=60)
    _no_exception(at)
    joined = " ".join(str(m.value) for m in at.markdown)
    assert "Total customers" in joined
    assert "Hot leads" in joined
    assert "High churn risk" in joined


# --------------------------------------------------------------------------- #
# Chat page: clear chat works
# --------------------------------------------------------------------------- #


def test_chatbot_clear_chat():
    chat_path = str(ROOT / "pages/10_Sales_Chatbot.py")
    at = AppTest.from_file(chat_path)
    _sign_in(at, ROLE_MANAGER)
    at.run(timeout=60)
    _no_exception(at)
    assert len(at.chat_input) == 1  # one chat input box

    # Seeded conversation -> clear-chat button appears and works.
    at.session_state["chat_messages"] = [
        {"role": "user", "content": "hi"},
        {"role": "assistant", "content": "hello"},
    ]
    at.run(timeout=60)
    _no_exception(at)
    assert any(b.label == "Clear chat" for b in at.button)
    next(b for b in at.button if b.label == "Clear chat").click()
    at.run(timeout=60)
    _no_exception(at)
    assert at.session_state["chat_messages"] == []
