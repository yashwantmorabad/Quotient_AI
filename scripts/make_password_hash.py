r"""Print a bcrypt hash for a password typed at the prompt.

Usage (local venv):

    venv\Scripts\python.exe scripts/make_password_hash.py

Paste the printed hash into ``AUTH_REP_PASSWORD_HASH`` /
``AUTH_MANAGER_PASSWORD_HASH`` in ``.env`` (local) or in Streamlit Cloud
Secrets (deployed). Never paste a plaintext password, never commit it.

This is part of the demo-grade access gate (ADR-14): passwords are stored only
as bcrypt hashes, never in plaintext in code, docs, logs or git.
"""

from __future__ import annotations

from getpass import getpass

import bcrypt

MIN_PASSWORD_LEN = 8


def make_hash(password: str) -> str:
    """Return a bcrypt hash for ``password``.

    Args:
        password: Plaintext password (never logged or returned).

    Returns:
        bcrypt hash string (safe to store in .env / Streamlit Secrets).
    """
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode()


def main() -> None:
    """Prompt for a password (with confirmation) and print its bcrypt hash."""
    password = getpass("Password: ")
    confirm = getpass("Confirm password: ")
    if password != confirm:
        raise SystemExit("Passwords do not match — try again.")
    if len(password) < MIN_PASSWORD_LEN:
        raise SystemExit(f"Password must be at least {MIN_PASSWORD_LEN} characters.")
    print(make_hash(password))


if __name__ == "__main__":
    main()
