"""Demo-grade access gate for SalesCopilot AI.

This is a **portfolio-demo access gate, not enterprise security**. Customers and
data are synthetic; the gate only keeps casual visitors out and lets a reviewer
try both personas with one click. See docs/DECISION.md (ADR-14) and the README
for the honest limitations:

* bcrypt-hashed passwords only (hashes come from ``.env`` locally or Streamlit
  Secrets on cloud — never plaintext, never in git, never logged).
* Constant-time verification with a dummy-hash fallback so there are no
  username-enumeration timing hints; errors are always generic.
* Per-session lockout with backoff after repeated failed attempts.
* Auth state in ``st.session_state`` with a 60-minute inactivity timeout.
* Every page (and ``app.py``) calls ``require_login`` at the top — pages opened
  directly by URL show the login screen and never leak data.

Two roles match the PRD personas: ``rep`` (Sam) and ``manager`` (Maya).
"""

from __future__ import annotations

import logging
import os
import time
from collections.abc import Callable

import bcrypt
import streamlit as st

from src.ui import login_visual_html, logo_html

logger = logging.getLogger(__name__)

ROLE_REP = "rep"
ROLE_MANAGER = "manager"

# Default demo usernames (PRD personas). Override via AUTH_*_USERNAME env var /
# Streamlit secret. The demo one-click buttons log in as these users without a
# password; real password login needs AUTH_*__PASSWORD_HASH configured.
DEFAULT_REP_USERNAME = "sam"
DEFAULT_MANAGER_USERNAME = "maya"

SESSION_TIMEOUT_MINUTES = 60
MAX_FAILED_ATTEMPTS = 5
LOCKOUT_BACKOFF_SECONDS = 30

# Session-state keys (all namespaced to avoid collisions with page widgets).
_AUTH_USER = "sc_auth_user"
_AUTH_LOGIN_AT = "sc_auth_login_at"
_AUTH_LAST_ACTIVITY = "sc_auth_last_activity"
_AUTH_FAIL_COUNT = "sc_auth_fail_count"
_AUTH_LOCKED_UNTIL = "sc_auth_locked_until"
_AUTH_ERROR = "sc_auth_error"

# Env / secret variable names.
_ENV_REP_USER = "AUTH_REP_USERNAME"
_ENV_REP_HASH = "AUTH_REP_PASSWORD_HASH"
_ENV_MGR_USER = "AUTH_MANAGER_USERNAME"
_ENV_MGR_HASH = "AUTH_MANAGER_PASSWORD_HASH"

# Valid bcrypt hashes start with "$2". A placeholder in .env.example is not one.
_HASH_PREFIXES = ("$2a$", "$2b$", "$2x$", "$2y$")

# Valid dummy hash used when a username is not configured, so a missing user and
# a wrong password both run exactly one bcrypt check (no enumeration via timing).
_DUMMY_HASH = "$2b$12$QTXprWHnEB2PpaqHxAGc6euYJL784QZQxlkp2LhksKT3ixLEh51e6"


def _now() -> float:
    """Current time as a Unix timestamp (float seconds)."""
    return time.time()


def _env_or_secret(name: str) -> str | None:
    """Resolve a config value: environment variable first, then Streamlit secrets.

    Streamlit Cloud secrets are checked last so local ``.env`` / shell vars win
    in development and cloud Secrets win in deployment.
    """
    value = os.environ.get(name)
    if value:
        return value.strip()
    try:
        if name in st.secrets:  # type: attr-defined  (st.secrets exists at runtime)
            return str(st.secrets[name]).strip()
    except Exception:  # noqa: BLE001 — secrets file absent / not running inside Streamlit
        return None
    return None


def configured_users() -> dict[str, str]:
    """Return ``{username: bcrypt_hash}`` for real accounts.

    Reads ``AUTH_REP_PASSWORD_HASH`` / ``AUTH_MANAGER_PASSWORD_HASH`` from env or
    secrets. Only values that look like real bcrypt hashes are accepted (a
    ``.env.example`` placeholder is silently ignored). Missing hashes mean "no
    real account configured — use the demo buttons".
    """
    users: dict[str, str] = {}
    for user_env, hash_env, default_user in (
        (_ENV_REP_USER, _ENV_REP_HASH, DEFAULT_REP_USERNAME),
        (_ENV_MGR_USER, _ENV_MGR_HASH, DEFAULT_MANAGER_USERNAME),
    ):
        username = _env_or_secret(user_env) or default_user
        raw_hash = _env_or_secret(hash_env)
        if raw_hash and raw_hash.startswith(_HASH_PREFIXES):
            users[username] = raw_hash
        elif raw_hash:
            logger.warning(
                "auth: ignoring %s — value is not a bcrypt hash (%r)",
                hash_env,
                raw_hash[:20],
            )
    return users


def user_roles() -> dict[str, str]:
    """Map every known username to its role (``rep`` or ``manager``)."""
    rep_user = _env_or_secret(_ENV_REP_USER) or DEFAULT_REP_USERNAME
    mgr_user = _env_or_secret(_ENV_MGR_USER) or DEFAULT_MANAGER_USERNAME
    if rep_user == mgr_user:
        # Degenerate config: both personas share one username -> manager wins.
        return {rep_user: ROLE_MANAGER}
    return {rep_user: ROLE_REP, mgr_user: ROLE_MANAGER}


def verify_password(username: str, password: str) -> bool:
    """Verify ``password`` for ``username`` in constant-ish time.

    Always runs exactly one bcrypt check: a dummy hash for unknown users, so
    there is no timing-based username enumeration. Never logs the password or
    the hash. Returns False for unknown users and wrong passwords alike.
    """
    users = configured_users()
    expected_hash = users.get(username) or _DUMMY_HASH
    try:
        pw_ok = bcrypt.checkpw(password.encode("utf-8"), expected_hash.encode("utf-8"))
    except Exception:  # noqa: BLE001 — malformed hash config -> treat as no match
        logger.warning("auth: malformed bcrypt hash configured for %s", username)
        pw_ok = False
    return bool(pw_ok) and (username in users)


# --------------------------------------------------------------------------- #
# Session state
# --------------------------------------------------------------------------- #


def current_user() -> dict[str, str] | None:
    """Return the signed-in user dict, or ``None`` if nobody is signed in."""
    return st.session_state.get(_AUTH_USER)


def is_authenticated() -> bool:
    """Whether a user is currently signed in."""
    return current_user() is not None


def set_auth_user(username: str, role: str, auth_method: str) -> None:
    """Sign ``username`` in with ``role``, resetting failures and activity."""
    now = _now()
    st.session_state[_AUTH_USER] = {
        "username": username,
        "role": role,
        "auth_method": auth_method,
        "login_at": now,
    }
    st.session_state[_AUTH_LOGIN_AT] = now
    st.session_state[_AUTH_LAST_ACTIVITY] = now
    st.session_state[_AUTH_FAIL_COUNT] = 0
    st.session_state.pop(_AUTH_LOCKED_UNTIL, None)
    st.session_state.pop(_AUTH_ERROR, None)
    logger.info("auth: %s signed in as %s (method=%s)", username, role, auth_method)


def logout() -> None:
    """Sign the current user out (clears all auth session state)."""
    username = current_user()["username"] if current_user() else "?"
    for key in (
        _AUTH_USER,
        _AUTH_LOGIN_AT,
        _AUTH_LAST_ACTIVITY,
        _AUTH_FAIL_COUNT,
        _AUTH_LOCKED_UNTIL,
        _AUTH_ERROR,
    ):
        st.session_state.pop(key, None)
    logger.info("auth: %s signed out", username)


def _record_failure() -> None:
    """Register a failed login attempt; lock out after the threshold."""
    count = int(st.session_state.get(_AUTH_FAIL_COUNT, 0)) + 1
    st.session_state[_AUTH_FAIL_COUNT] = count
    logger.warning("auth: failed attempt %d in this session", count)
    if count >= MAX_FAILED_ATTEMPTS:
        st.session_state[_AUTH_LOCKED_UNTIL] = _now() + LOCKOUT_BACKOFF_SECONDS


def _lockout_remaining() -> float | None:
    """Seconds left in lockout, or None if not locked (consuming expired locks)."""
    until = st.session_state.get(_AUTH_LOCKED_UNTIL)
    if until is None:
        return None
    remaining = float(until) - _now()
    if remaining <= 0:
        st.session_state.pop(_AUTH_LOCKED_UNTIL, None)
        st.session_state[_AUTH_FAIL_COUNT] = 0
        return None
    return remaining


def _session_expired() -> bool:
    """True if the signed-in session has been inactive beyond the timeout."""
    last = st.session_state.get(_AUTH_LAST_ACTIVITY)
    if last is None:
        return True
    return (_now() - float(last)) > SESSION_TIMEOUT_MINUTES * 60


# --------------------------------------------------------------------------- #
# Actions (bound to widget on_click callbacks)
# --------------------------------------------------------------------------- #


def _on_sign_in() -> None:
    """Callback for the password sign-in form."""
    remaining = _lockout_remaining()
    if remaining is not None:
        st.session_state[_AUTH_ERROR] = (
            f"Too many failed attempts. Please try again in {int(remaining) + 1}s."
        )
        return
    username = str(st.session_state.get("sc_login_username", "")).strip()
    password = st.session_state.get("sc_login_password", "") or ""
    if not username or not password:
        st.session_state[_AUTH_ERROR] = "Please enter both username and password."
        return
    if verify_password(username, password):
        role = user_roles().get(username)
        if role is None:  # hash configured but role mapping missing (shouldn't happen)
            st.session_state[_AUTH_ERROR] = (
                "Account not configured for this deployment."
            )
            return
        set_auth_user(username, role, "password")
    else:
        _record_failure()
        remaining = _lockout_remaining()
        if remaining is not None:
            st.session_state[_AUTH_ERROR] = (
                f"Too many failed attempts. Please try again in {int(remaining) + 1}s."
            )
        else:
            st.session_state[_AUTH_ERROR] = "Invalid username or password."


def _on_demo(role: str) -> None:
    """Callback for the one-click demo buttons (no password required)."""
    username = DEFAULT_REP_USERNAME if role == ROLE_REP else DEFAULT_MANAGER_USERNAME
    set_auth_user(username, role, "demo")


# --------------------------------------------------------------------------- #
# UI
# --------------------------------------------------------------------------- #


def _error_banner() -> None:
    """Show the sticky login error, if any."""
    error = st.session_state.get(_AUTH_ERROR)
    if error:
        st.error(error, icon="🚫")


def render_login_page(message: str | None = None, inline: bool = False) -> None:
    """Render the branded login screen — a "Dot."-style split landing page.

    Left: logo, one-line pitch and the sign-in card (form + demo persona
    buttons). Right: a circular-cropped visual with floating stat chips. The
    whole screen is vertically centred so it reads as a landing page, not a
    form. Used both as the app's first screen (``inline=False``) and inside
    any page opened directly by URL while unauthenticated (``inline=True``).
    Never reveals whether a username exists.
    """
    if message:
        st.error(message, icon="🚫")
    _error_banner()

    # Vertically centre the whole split layout (login screen only).
    # Auto margins (not justify-content) are used because they never make
    # content unreachable above the scroll origin when the page is taller
    # than the viewport (phones).
    st.markdown(
        "<style>"
        "[data-testid='stMainBlockContainer']{min-height:calc(100vh - 5.6rem);"
        "display:flex;flex-direction:column;}"
        "[data-testid='stMainBlockContainer']>*{width:100%;"
        "margin-top:auto;margin-bottom:auto;}"
        "</style>",
        unsafe_allow_html=True,
    )

    left, right = st.columns([1.05, 0.95], gap="large", vertical_alignment="center")

    # ---- Left: brand + pitch + sign-in --------------------------------- #
    with left:
        st.markdown(
            logo_html(
                name='SalesCopilot <em>AI</em><span class="sc-dot-cream">.</span>',
                sub="AI co-pilot for sales",
            ),
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div class="sc-hero" style="margin-top:16px">'
            '<div class="sc-hero-kick">Sales dashboard · demo</div>'
            '<h1 class="sc-hero-title-xl">The easiest way to run '
            '<span class="sc-hero-grad">your sales day</span>.</h1>'
            '<p class="sc-hero-sub-xl">Lead scores, churn risk, revenue forecasts '
            "and an AI copilot — one calm dashboard for reps and managers. "
            "Synthetic demo data, instant access.</p>"
            '<div class="sc-hero-hint"><span class="sc-dot"></span>'
            "Sign in below, or jump in with a demo persona</div></div>",
            unsafe_allow_html=True,
        )

        st.markdown('<div class="sc-login-card">', unsafe_allow_html=True)
        with st.form("sc_login_form", clear_on_submit=False):
            st.text_input("Username", key="sc_login_username", placeholder="e.g. sam")
            st.text_input(
                "Password",
                key="sc_login_password",
                type="password",
                placeholder="••••••••",
            )
            st.form_submit_button("Sign in", type="primary", on_click=_on_sign_in)

        if not configured_users():
            st.info(
                "No real credentials are configured on this deployment — use the "
                "demo buttons below to try the app without signing in.",
                icon="👤",
            )

        st.markdown('<div class="sc-demo-buttons">', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1:
            st.button(
                "Demo Rep (Sam)",
                key="sc_demo_rep",
                on_click=_on_demo,
                args=(ROLE_REP,),
                use_container_width=True,
                type="secondary",
                help="One-click access for the sales-rep persona.",
            )
        with c2:
            st.button(
                "Demo Manager (Maya)",
                key="sc_demo_mgr",
                on_click=_on_demo,
                args=(ROLE_MANAGER,),
                use_container_width=True,
                type="secondary",
                help="One-click access for the sales-manager persona.",
            )
        st.markdown("</div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)  # close sc-login-card

        st.caption(
            "Demo accounts: **sam** (rep) / **maya** (manager). Every customer, "
            "score and prediction is synthetic — illustrative, not real "
            "business data. See the README for credential setup."
        )

    # ---- Right: circular visual with floating stat chips ---------------- #
    with right:
        st.markdown(login_visual_html(), unsafe_allow_html=True)


def _render_access_denied(user: dict[str, str], roles: tuple[str, ...]) -> None:
    """Render a generic access-denied notice (no hints about other pages)."""
    st.error("You don't have access to this page with your role.", icon="🔒")
    st.caption(
        f"Signed in as **{user['username']}** ({user['role']}). "
        "Use the sidebar to switch to a page your role can see, or log out."
    )


# --------------------------------------------------------------------------- #
# Guard — call once at the top of every page
# --------------------------------------------------------------------------- #


def require_login(roles: tuple[str, ...] | None = None) -> dict[str, str] | None:
    """Require an authenticated (and optionally role-allowed) user.

    Intended as the **first call of every page module** and of ``app.py``.
    Widget callbacks (sign-in / demo / logout) run inline, so no ``st.rerun``
    is needed. Returns the user dict when access is granted; otherwise renders
    the login screen (or access-denied notice) and returns ``None`` — the
    caller must stop rendering (e.g. ``return`` at module level) so no data
    leaks. Pages opened directly by URL are blocked the same way.
    """
    user = current_user()
    if user is None:
        render_login_page(inline=True)
        return None
    if _session_expired():
        logout()
        render_login_page(
            "Your session has expired (60 minutes of inactivity). Please sign in again.",
            inline=True,
        )
        return None
    if roles is not None and user["role"] not in roles:
        _render_access_denied(user, roles)
        return None
    st.session_state[_AUTH_LAST_ACTIVITY] = _now()
    return user


# Type alias kept for readability in page modules.
AuthUser = dict[str, str]
AuthAction = Callable[[], None]

__all__ = [
    "ROLE_MANAGER",
    "ROLE_REP",
    "AuthUser",
    "configured_users",
    "current_user",
    "is_authenticated",
    "logout",
    "render_login_page",
    "require_login",
    "set_auth_user",
    "user_roles",
    "verify_password",
]
