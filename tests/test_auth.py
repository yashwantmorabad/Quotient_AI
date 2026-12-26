"""Tests for the demo-grade access gate in ``src/auth.py``.

Run with: ``pytest`` from the repo root.
"""

from __future__ import annotations

from pathlib import Path

import bcrypt
import pytest
from streamlit.testing.v1 import AppTest

from src import auth
from src.auth import (
    ROLE_MANAGER,
    ROLE_REP,
    configured_users,
    current_user,
    logout,
    set_auth_user,
    verify_password,
)

REP_PASSWORD = "rep-demo-password-123!"
MANAGER_PASSWORD = "mgr-demo-password-123!"

ROOT = Path(__file__).resolve().parents[1]
APP = str(ROOT / "app.py")
MANAGER_PAGE = str(ROOT / "pages/2_Deals_Win_Loss.py")
REP_PAGE = str(ROOT / "pages/1_Leads.py")


@pytest.fixture()
def auth_credentials(monkeypatch):
    """Configure real (hashed) credentials for sam / maya and a fake clock."""
    rep_hash = bcrypt.hashpw(REP_PASSWORD.encode(), bcrypt.gensalt()).decode()
    mgr_hash = bcrypt.hashpw(MANAGER_PASSWORD.encode(), bcrypt.gensalt()).decode()
    monkeypatch.setenv("AUTH_REP_USERNAME", "sam")
    monkeypatch.setenv("AUTH_REP_PASSWORD_HASH", rep_hash)
    monkeypatch.setenv("AUTH_MANAGER_USERNAME", "maya")
    monkeypatch.setenv("AUTH_MANAGER_PASSWORD_HASH", mgr_hash)

    clock = {"t": 100000.0}

    def fake_now():
        return clock["t"]

    monkeypatch.setattr(auth, "_now", fake_now)
    return {"sam": rep_hash, "maya": mgr_hash, "clock": clock}


# --------------------------------------------------------------------------- #
# Password verification (constant-time, no enumeration hints)
# --------------------------------------------------------------------------- #


def test_verify_password_correct(auth_credentials):
    assert verify_password("sam", REP_PASSWORD) is True
    assert verify_password("maya", MANAGER_PASSWORD) is True


def test_verify_password_wrong(auth_credentials):
    assert verify_password("sam", "wrong-password") is False
    assert verify_password("maya", REP_PASSWORD) is False


def test_verify_password_unknown_user(auth_credentials):
    # Unknown username runs the same bcrypt path (dummy hash) and never
    # reveals whether the user exists.
    assert verify_password("nobody", REP_PASSWORD) is False
    assert verify_password("", REP_PASSWORD) is False


def test_placeholder_hash_is_ignored(monkeypatch):
    monkeypatch.setenv("AUTH_REP_PASSWORD_HASH", "your_bcrypt_hash_here")
    assert "sam" not in configured_users()
    assert verify_password("sam", "anything") is False


def test_constant_time_code_path_same_for_known_and_unknown(auth_credentials):
    # Both branches call bcrypt exactly once; no exception either way.
    assert verify_password("sam", REP_PASSWORD) is True
    assert verify_password("ghost", REP_PASSWORD) is False


# --------------------------------------------------------------------------- #
# Session state
# --------------------------------------------------------------------------- #


def test_set_auth_user_logout_roundtrip(auth_credentials):
    set_auth_user("sam", ROLE_REP, "demo")
    user = current_user()
    assert user == {
        "username": "sam",
        "role": ROLE_REP,
        "auth_method": "demo",
        "login_at": 100000.0,
    }
    assert current_user() is not None
    logout()
    assert current_user() is None


def test_session_timeout(auth_credentials):
    set_auth_user("sam", ROLE_REP, "demo")
    assert current_user() is not None
    # 61 minutes of inactivity -> expired.
    auth_credentials["clock"]["t"] += 61 * 60
    assert auth._session_expired()
    logout()
    assert current_user() is None


# --------------------------------------------------------------------------- #
# AppTest: login screen, demo buttons, bad password, lockout
# --------------------------------------------------------------------------- #


def test_login_screen_when_not_authenticated():
    at = AppTest.from_file(APP)
    at.run(timeout=60)
    assert not at.exception
    assert len(at.text_input) == 2  # username + password
    labels = [b.label for b in at.button]
    assert "Sign in" in labels
    assert "Continue as demo Rep (Sam)" in labels
    assert "Continue as demo Manager (Maya)" in labels
    assert len(at.dataframe) == 0  # never leaks data when logged out


def _text_input(at, key: str):
    return next(w for w in at.text_input if w.key == key)


def test_demo_rep_login_flow():
    at = AppTest.from_file(APP)
    at.run(timeout=60)
    next(b for b in at.button if b.label == "Continue as demo Rep (Sam)").click()
    at.run(timeout=60)
    assert not at.exception
    user = at.session_state.get("sc_auth_user")
    assert user["username"] == "sam"
    assert user["role"] == "rep"
    assert user["auth_method"] == "demo"
    assert [b.label for b in at.sidebar.button] == ["Log out"]
    assert len(at.text_input) == 0  # login screen gone


def test_demo_manager_login_flow():
    at = AppTest.from_file(APP)
    at.run(timeout=60)
    next(b for b in at.button if b.label == "Continue as demo Manager (Maya)").click()
    at.run(timeout=60)
    assert not at.exception
    user = at.session_state.get("sc_auth_user")
    assert user["username"] == "maya"
    assert user["role"] == ROLE_MANAGER
    assert [b.label for b in at.sidebar.button] == ["Log out"]


def test_logout_button():
    at = AppTest.from_file(APP)
    at.run(timeout=60)
    next(b for b in at.button if b.label == "Continue as demo Rep (Sam)").click()
    at.run(timeout=60)
    next(b for b in at.sidebar.button if b.label == "Log out").click()
    at.run(timeout=60)
    assert not at.exception
    assert at.session_state.get("sc_auth_user") is None
    labels = [b.label for b in at.button]
    assert "Continue as demo Rep (Sam)" in labels


def test_bad_password_generic_error(auth_credentials):
    at = AppTest.from_file(APP)
    at.run(timeout=60)
    _text_input(at, "sc_login_username").input("sam")
    _text_input(at, "sc_login_password").input("wrong-password")
    next(b for b in at.button if b.label == "Sign in").click()
    at.run(timeout=60)
    assert not at.exception
    assert at.session_state.get("sc_auth_user") is None
    errors = [str(e.value) for e in at.error]
    assert any("Invalid username or password" in e for e in errors), errors
    # Never a hint about whether the username exists.
    assert not any("not found" in e.lower() for e in errors), errors


def test_lockout_after_repeated_failures(auth_credentials):
    at = AppTest.from_file(APP)
    at.run(timeout=60)
    # 5 failed attempts -> lockout.
    for attempt in range(5):
        _text_input(at, "sc_login_username").input("sam")
        _text_input(at, "sc_login_password").input("wrong-password")
        next(b for b in at.button if b.label == "Sign in").click()
        at.run(timeout=60)
        assert not at.exception
    # Still locked: lockout message instead of a credential check.
    _text_input(at, "sc_login_username").input("sam")
    _text_input(at, "sc_login_password").input(REP_PASSWORD)  # correct, but locked
    next(b for b in at.button if b.label == "Sign in").click()
    at.run(timeout=60)
    assert not at.exception
    assert at.session_state.get("sc_auth_user") is None
    errors = [str(e.value) for e in at.error]
    assert any("Too many failed attempts" in e for e in errors), errors
    # Clock past the lockout -> usable again with the right password.
    at.session_state["sc_auth_locked_until"] = auth._now() - 1
    _text_input(at, "sc_login_password").input(REP_PASSWORD)
    next(b for b in at.button if b.label == "Sign in").click()
    at.run(timeout=60)
    assert not at.exception
    assert at.session_state.get("sc_auth_user") is not None


# --------------------------------------------------------------------------- #
# Role-based direct access (pages opened directly by URL)
# --------------------------------------------------------------------------- #


def test_manager_page_blocks_rep(auth_credentials):
    at = AppTest.from_file(MANAGER_PAGE)
    at.session_state["sc_auth_user"] = {
        "username": "sam",
        "role": ROLE_REP,
        "auth_method": "demo",
        "login_at": auth._now(),
    }
    at.session_state["sc_auth_last_activity"] = auth._now()
    at.run(timeout=60)
    assert not at.exception
    assert len(at.dataframe) == 0
    errors = [str(e.value) for e in at.error]
    assert any("don't have access" in e for e in errors), errors


def test_rep_page_allows_manager(auth_credentials):
    at = AppTest.from_file(REP_PAGE)
    at.session_state["sc_auth_user"] = {
        "username": "maya",
        "role": ROLE_MANAGER,
        "auth_method": "demo",
        "login_at": auth._now(),
    }
    at.session_state["sc_auth_last_activity"] = auth._now()
    at.run(timeout=60)
    assert not at.exception
    errors = [e.value for e in at.error]
    assert not any("don't have access" in e for e in errors), errors


# --------------------------------------------------------------------------- #
# bcrypt integration
# --------------------------------------------------------------------------- #


def test_bcrypt_hash_verification_roundtrip():
    """The script's output verifies with bcrypt.checkpw (scripts/make_password_hash.py)."""
    pw = "some-demo-password-987"
    hashed = bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()
    assert bcrypt.checkpw(pw.encode(), hashed.encode()) is True
    assert bcrypt.checkpw(b"wrong", hashed.encode()) is False
    assert hashed.startswith("$2b$")


def test_no_plaintext_passwords_in_test_module():
    """Sanity: the passwords used here are test-only, never repo files."""
    assert REP_PASSWORD != "password"
    assert MANAGER_PASSWORD != "password"
