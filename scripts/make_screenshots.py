"""Dev-only: capture before/after screenshots of key pages for the README.

Requires Playwright + Chromium (dev-only dependency in requirements-dev.txt):

    venv/Scripts/python.exe -m playwright install chromium
    venv/Scripts/python.exe scripts/make_screenshots.py

It starts a local Streamlit server on a free port, drives it with Chromium,
and writes PNG screenshots into docs/screenshots/. Not part of the product
and not installed on Streamlit Cloud.

Before screenshots require the ``main`` branch checked out in /tmp
(created with ``git worktree add main /tmp/Quotient_AI_before``).
"""

from __future__ import annotations

import subprocess
import sys
import time
import urllib.request
from contextlib import contextmanager
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SCREENSHOTS = ROOT / "docs" / "screenshots"
PORT = 8517
BEFORE = Path("/tmp/Quotient_AI_before")


def wait_for_server(health_url: str, timeout: float = 60.0) -> None:
    """Wait until the Streamlit health endpoint returns 200."""
    deadline = time.time() + timeout
    last_err = ""
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(health_url, timeout=2) as resp:
                if resp.status == 200:
                    return
        except Exception as exc:  # noqa: BLE001 — server may not be up yet
            last_err = str(exc)
        time.sleep(0.5)
    raise RuntimeError(
        f"Streamlit server did not become healthy: {last_err}"
    )


def start_server(cwd: Path, port: int, log) -> subprocess.Popen:
    """Start a headless Streamlit server on ``port``, streaming output to ``log``."""
    return subprocess.Popen(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            "app.py",
            "--server.port",
            str(port),
            "--server.headless",
            "true",
            "--server.enableXsrfProtection",
            "false",
            "--server.enableCORS",
            "false",
        ],
        cwd=cwd,
        stdout=log,
        stderr=subprocess.STDOUT,
    )


@contextmanager
def server_log(port: int):
    """Open a log file for a streamlit server on ``port``."""
    with open(f"/tmp/streamlit_{port}.log", "w", encoding="utf-8") as log:
        yield log


def take_screenshots(port: int, prefix: str) -> None:
    """Drive the running Streamlit server and write screenshots."""
    health_url = f"http://localhost:{port}/_stcore/health"
    wait_for_server(health_url)
    SCREENSHOTS.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})

        def snap(name: str) -> None:
            out = SCREENSHOTS / f"{prefix}_{name}.png"
            page.screenshot(path=out, full_page=True)
            print("wrote", out)

        page.goto(f"http://localhost:{port}")
        page.wait_for_selector(".stApp", timeout=10000)
        snap("login")

        page.get_by_role("button", name="Continue as demo Manager (Maya)").click()
        page.wait_for_timeout(2000)
        snap("home_manager")

        page.get_by_role("link", name="Leads").click()
        page.wait_for_timeout(1500)
        snap("leads")

        page.get_by_role("link", name="Customers — Churn Risk").click()
        page.wait_for_timeout(1500)
        snap("churn")

        page.get_by_role("link", name="Sales Chatbot").click()
        page.wait_for_timeout(1500)
        snap("chatbot")

        phone = browser.new_page(viewport={"width": 375, "height": 667})
        phone.goto(f"http://localhost:{port}")
        phone.wait_for_selector(".stApp", timeout=10000)
        snap("login_phone")
        phone.get_by_role("button", name="Continue as demo Manager (Maya)").click()
        phone.wait_for_timeout(2000)
        snap("home_phone")
        browser.close()


def main() -> None:
    # Before screenshots: serve the main branch checkout on PORT + 1.
    if BEFORE.exists():
        with server_log(PORT + 1) as log:
            proc = start_server(BEFORE, PORT + 1, log)
            try:
                take_screenshots(PORT + 1, "before")
            finally:
                proc.terminate()
    else:
        print(f"skip 'before' screenshots: {BEFORE} not found "
              "(git worktree add main /tmp/Quotient_AI_before)")

    # After screenshots: reuse an already-healthy server on PORT if one exists,
    # otherwise start one serving the current branch.
    import urllib.request

    health_url = f"http://localhost:{PORT}/_stcore/health"
    healthy = False
    try:
        with urllib.request.urlopen(health_url, timeout=2) as resp:
            healthy = resp.status == 200
    except Exception:  # noqa: BLE001 — server may not be running yet
        healthy = False

    if healthy:
        take_screenshots(PORT, "after")
    else:
        with server_log(PORT) as log:
            proc = start_server(ROOT, PORT, log)
            try:
                take_screenshots(PORT, "after")
            finally:
                proc.terminate()


if __name__ == "__main__":
    main()
