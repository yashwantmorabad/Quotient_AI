"""Design system for SalesCopilot AI — "Crimson & Gold" premium dark edition.

Single source of truth for the look and feel: one CSS injector (``inject_css``)
and a set of reusable components (logo, page header, KPI cards, section cards,
badges/chips, empty/error states, AI label, footer). One palette, two display
fonts (Google Fonts ``Anton`` for display and ``Manrope`` for body), light/dark
theme support (dark is the default), and a shared Plotly template
(see ``src/plotting.py``).

Palette (dark / light):
    primary   #e31b2e / #c81728   signal red — primary actions, links, bars
    accent    #e2bc82 / #a3803c   champagne gold — highlights, wordmark
    success   #34d399 / #15803d   good / on-track states
    warning   #fbbf24 / #b45309   attention states
    danger    #f87171 / #dc2626   errors / high risk
    dark bg   #0d0d0f charcoal black with subtle red/gold glow gradients
    light bg  #f6f2ea warm paper

Density rule: compact paddings/gaps everywhere (no wasted vertical space);
cards use glass surfaces with hairline borders and soft glow on hover.

Honesty rule: every component is styled identically everywhere, and the footer
carries the synthetic-data disclaimer on every page.
"""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from tkinter import font
from turtle import color

import streamlit as st

# --------------------------------------------------------------------------- #
# Palette
# --------------------------------------------------------------------------- #

PRIMARY = "#c81728"  # signal red — light-theme primary
PRIMARY_DARK = "#e31b2e"  # vivid red — dark-theme primary
ACCENT = "#a3803c"  # bronze gold — light-theme accent
ACCENT_DARK = "#e2bc82"  # champagne gold — dark-theme accent
SUCCESS = "#15803d"
SUCCESS_DARK = "#34d399"
WARNING = "#b45309"
WARNING_DARK = "#fbbf24"
DANGER = "#dc2626"
DANGER_DARK = "#ff5763"

# Chart colorway (dark variant first, used by src/plotting.py).
COLORWAY = [
    "#e31b2e",  # signal red
    "#e2bc82",  # champagne gold
    "#ff8a93",  # soft coral
    "#b8833f",  # bronze
    "#fcd295",  # pale gold
    "#9d9da6",  # zinc gray
]

THEMES = {
    "light": {
        "bg": "#f6f2ea",
        "bg_glow": (
            "radial-gradient(1100px 420px at 12% -8%, rgba(200,23,40,0.07), "
            "transparent 60%), radial-gradient(900px 380px at 95% -12%, "
            "rgba(163,128,60,0.09), transparent 55%)"
        ),
        "surface": "#fffdf8",
        "surface_hover": "#f1ece1",
        "text": "#191416",
        "muted": "#6f6a72",
        "border": "#e6ddd0",
        "grid": "#efe8dc",
        "shadow": "0 1px 2px rgba(25,20,22,0.06), 0 4px 14px rgba(25,20,22,0.05)",
        "primary": PRIMARY,
        "primary_dark": "#a01222",
        "accent": ACCENT,
        "success": SUCCESS,
        "warning": WARNING,
        "danger": DANGER,
        "success_bg": "rgba(21,128,61,0.10)",
        "warning_bg": "rgba(180,83,9,0.10)",
        "danger_bg": "rgba(220,38,38,0.10)",
        "info_bg": "rgba(200,23,40,0.08)",
        "input_bg": "#ffffff",
    },
    "dark": {
    "bg": "#0d0d0f",
    "bg_glow": (
        "radial-gradient(1100px 420px at 12% -8%, rgba(227,27,46,0.10), "
        "transparent 60%), radial-gradient(900px 380px at 95% -12%, "
        "rgba(226,188,130,0.05), transparent 55%)"
    ),
    "surface": "#17171d",
    "surface_hover": "#24242d",
    "text": "#e6e6eb",
    "muted": "#a1a1aa",
    "border": "#383842",
    "grid": "#24242d",
    "shadow": "0 1px 2px rgba(0,0,0,0.55), 0 8px 24px rgba(0,0,0,0.40)",
    "primary": PRIMARY_DARK,
    "primary_dark": "#ff5763",
    "accent": ACCENT_DARK,
    "success": SUCCESS_DARK,
    "warning": WARNING_DARK,
    "danger": DANGER_DARK,
    "success_bg": "rgba(52,211,153,0.12)",
    "warning_bg": "rgba(251,191,36,0.12)",
    "danger_bg": "rgba(255,87,99,0.12)",
    "info_bg": "rgba(227,27,46,0.12)",
    "input_bg": "#24242d",
},
}

GOOGLE_FONT_URL = (
    "https://fonts.googleapis.com/css2"
    "?family=Anton&family=Manrope:wght@300;400;500;600;700;800"
    "&display=swap"
)

ROLE_LABELS = {
    "rep": "Sales Rep (Sam)",
    "manager": "Sales Manager (Maya)",
}


def get_theme() -> str:
    """Return the current theme name (``light`` or ``dark``; dark is default)."""
    try:
        theme = str(st.session_state.get("sc_theme", "dark")).lower()
    except Exception:  # noqa: BLE001 — no session context (e.g. import time)
        return "dark"
    return theme if theme in THEMES else "dark"


def theme_var(name: str) -> str:
    """Resolve a CSS variable value for the current theme."""
    return THEMES.get(get_theme(), THEMES["dark"]).get(name, "")


# --------------------------------------------------------------------------- #
# CSS
# --------------------------------------------------------------------------- #


def _css() -> str:
    """Build the full stylesheet for the current theme.

    Blank lines are stripped: Streamlit renders the stylesheet through a
    Markdown HTML-block parser, and a blank line inside the block makes the
    rest of the CSS render as plain text instead of styles.
    """
    t = THEMES[get_theme()]
    css = f"""
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="{GOOGLE_FONT_URL}" rel="stylesheet">
    <style>
    :root {{
        --sc-bg: {t['bg']};
        --sc-bg-glow: {t['bg_glow']};
        --sc-surface: {t['surface']};
        --sc-surface-hover: {t['surface_hover']};
        --sc-text: {t['text']};
        --sc-muted: {t['muted']};
        --sc-border: {t['border']};
        --sc-shadow: {t['shadow']};
        --sc-primary: {t['primary']};
        --sc-primary-hover: {t['primary_dark']};
        --sc-accent: {t['accent']};
        --sc-success: {t['success']};
        --sc-warning: {t['warning']};
        --sc-danger: {t['danger']};
        --sc-success-bg: {t['success_bg']};
        --sc-warning-bg: {t['warning_bg']};
        --sc-danger-bg: {t['danger_bg']};
        --sc-info-bg: {t['info_bg']};
        --sc-input-bg: {t['input_bg']};
    }}
    .stSelectbox* Remove Streamlit's white top header */
    header[data-testid="stHeader"] {{
       background: #0d0d0f !important;
    }}

    [data-testid="stDecoration"] {{
        background: #0d0d0f !important;
    }}

    [data-testid="stToolbar"] {{
        background: transparent !important;
    }}

    html, body {{
        background: #0d0d0f !important;
    }}
    [data-testid="stDecoration"] {{
        background: #0d0d0f !important;
    }}
    ::selection {{ background: var(--sc-primary); color: #ffffff; }}

    /* Base typography */
    h1, h2, h3, h4, h5, h6 {{
        color: var(--sc-text);
        font-family: "Anton", "Arial Narrow", "Manrope", sans-serif;
        letter-spacing: 0.01em; font-weight: 400;
    }}

    /* Text inputs and text areas */
    input,
    textarea,
    select,
    .stTextInput input,
    .stTextArea textarea,
    div[data-baseweb="input"] input,
    div[data-baseweb="textarea"] textarea {{
        color: #e6e6eb !important;
        background-color: #24242d !important;
        border: 1px solid #383842 !important;
        caret-color: #f04452;
    }}

    /* Input containers */
    .stSelectbox [data-baseweb="select"] > div,
    .stTextInput > div > div,
    .stTextArea > div > div,
    div[data-baseweb="textarea"] {{
        background: #24242d !important;
        border-color: #383842 !important;
        border-radius: 10px !important;
    }}

    /* Dropdown text */
    div[data-baseweb="select"] span {{
        color: #e6e6eb !important;
    }}

    /* Placeholder */
    input::placeholder,
    textarea::placeholder {{
        color: #a1a1aa !important;
        opacity: 1;
    }}

    /* Focus */
    .stTextInput input:focus,
    .stTextArea textarea:focus,
    div[data-baseweb="input"]:focus-within {{
        border-color: #f04452 !important;
        box-shadow: 0 0 0 1px #f04452 !important;
    }}
        
    .stSelectbox [data-baseweb="select"] > div,
    .stTextInput > div > div,
    .stTextArea > div > div {{
        background: var(--sc-input-bg) !important;
        border-color: var(--sc-border) !important;
        border-radius: 10px !important;
    }}
    /* Dropdown arrow section */
    div[data-baseweb="select"] > div > div:last-child {{
        background-color: #24242d !important;
        border-left: 1px solid #383842 !important;
    }}

    div[data-baseweb="select"] svg {{
        fill: #e6e6eb !important;
        color: #e6e6eb !important;
    }}

    h1 {{ font-size: 1.6rem; font-weight: 400; margin: 0 0 0.2rem 0; }}
    h2 {{ font-size: 1.15rem; font-weight: 400; margin: 0.6rem 0 0.4rem 0; }}
    h3 {{ font-size: 0.98rem; font-weight: 400; margin: 0.5rem 0 0.3rem 0; }}
    p, .stMarkdown, .stCaption {{ color: var(--sc-text); }}
    .stCaption, caption {{ color: var(--sc-muted); font-size: 0.8rem; }}
    .stMarkdown p, .stText {{ font-size: 0.92rem; line-height: 1.5; }}

    /* ---------- Density: remove wasted space everywhere ------------------- */
    .block-container,
    [data-testid="stMainBlockContainer"] {{
        padding-top: 3.4rem !important;  /* clears the floating Streamlit header */
        padding-bottom: 1.2rem !important;
        max-width: 1500px;
    }}
    [data-testid="stVerticalBlock"] {{ gap: 0.6rem; }}
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {{ gap: 0.45rem; }}
    [data-testid="stMetric"] {{
        background: var(--sc-surface);
        border: 1px solid var(--sc-border);
        border-radius: 12px;
        padding: 8px 12px;
        box-shadow: var(--sc-shadow);
    }}
    [data-testid="stMetricValue"] > div {{
        font-family: "Manrope", sans-serif;
    }}
    hr, [data-testid="stDivider"] {{ margin: 0.55rem 0 !important; }}
    [data-testid="stExpander"] {{
        border: 1px solid var(--sc-border) !important;
        border-radius: 12px !important;
    }}
    .stTabs [data-baseweb="tab-list"] {{ gap: 2px; }}

    /* Sidebar chrome */
    [data-testid="stSidebar"] {{
        background: var(--sc-surface);
        border-right: 1px solid var(--sc-border);
    }}
    [data-testid="stSidebar"] * {{ font-size: 0.88rem; }}
    [data-testid="stSidebar"] .stButton > button {{
        border-radius: 10px;
        border-color: var(--sc-border);
    }}
    section[data-testid="stSidebar"] .block-container,
    section[data-testid="stSidebar"] [data-testid="stMainBlockContainer"] {{
        padding-top: 0.9rem !important;
    }}
    /* Sidebar nav: card-like links with red active state */
    [data-testid="stSidebar"] a {{
        border-radius: 10px;
        padding: 7px 10px;
        font-weight: 400;
        color: var(--sc-text);
        border: 1px solid transparent;
        transition: background 0.15s ease, border-color 0.15s ease;
    }}
    [data-testid="stSidebar"] a:hover {{
        background: var(--sc-surface-hover);
        border-color: var(--sc-border);
    }}
    [data-testid="stSidebar"] a[aria-current="page"],
    [data-testid="stSidebar"] a[data-active="true"] {{
        background: var(--sc-info-bg);
        border-color: var(--sc-primary);
        color: var(--sc-primary);
        box-shadow: inset 3px 0 0 var(--sc-primary);
    }}
    .sc-avatar {{
        width: 38px; height: 38px; border-radius: 12px; flex: none;
        display: flex; align-items: center; justify-content: center;
        background: linear-gradient(135deg, #e31b2e, #b8833f);
        color: #ffffff; font-family: "Manrope", sans-serif;
        font-size: 1.05rem; font-weight: 400;
        box-shadow: 0 2px 10px rgba(227,27,46,0.35);
    }}
    .sc-user-name {{ font-weight: 400; font-size: 0.92rem; line-height: 1.2; }}
    .sc-user-meta {{ font-size: 0.72rem; color: var(--sc-muted); margin-top: 2px; }}

    /* Alerts: glassy, rounded */
    [data-testid="stAlert"] {{
        border-radius: 12px;
        border: 1px solid var(--sc-border);
    }}

    /* Buttons */
    .stButton > button, [data-testid="stFormSubmitButton"] > button {{
        border-radius: 10px;
        font-weight: 400;
        border: 1px solid var(--sc-border);
        background: var(--sc-surface);
        color: var(--sc-text);
        transition: all 0.15s ease;
    }}
    .stButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover {{
        border-color: var(--sc-primary);
        color: var(--sc-primary);
    }}
    button[kind="primary"],
    button[data-testid="stBaseButton-primary"],
    [data-testid="stFormSubmitButton"] button[kind="primary"] {{
        background: linear-gradient(135deg, var(--sc-primary), #ff5763) !important;
        border: none !important;
        color: #ffffff !important;
        box-shadow: 0 2px 12px rgba(227,27,46,0.35);
    }}
    button[kind="primary"]:hover,
    button[data-testid="stBaseButton-primary"]:hover {{
        box-shadow: 0 4px 18px rgba(227,27,46,0.55);
        filter: brightness(1.06);
    }}

    /* ---------- Logo ---------- */
    .sc-logo {{ display: inline-flex; align-items: center; gap: 10px; }}
    .sc-logo-mark {{
        width: 30px; height: 30px;
        border-radius: 9px;
        display: inline-flex; align-items: center; justify-content: center;
        background: linear-gradient(135deg, #e31b2e, #8f1120);
        color: #f5f2e6;
        font-family: "Anton", "Arial Narrow", "Manrope", sans-serif;
        font-weight: 800; font-size: 15px;
        box-shadow: 0 2px 10px rgba(227,27,46,0.45);
        flex: none;
    }}
    .sc-logo-word {{
        font-family: "Anton", "Arial Narrow", "Manrope", sans-serif;
        font-weight: 400; font-size: 1.02rem; letter-spacing: -0.02em;
        color: var(--sc-text);
    }}
    .sc-logo-word em {{
        font-style: normal;
        background: linear-gradient(120deg, var(--sc-primary), var(--sc-accent));
        -webkit-background-clip: text;
        background-clip: text;
        color: transparent;
    }}
    .sc-logo-sub {{
        color: var(--sc-muted); font-size: 0.7rem; margin: 0;
        letter-spacing: 0.08em; text-transform: uppercase; font-weight: 600;
    }}

    /* ---------- Page header ---------- */
    .sc-page-header {{
        display: flex;
        align-items: center;
        gap: 12px;
        margin: 0 0 10px 0;
        padding-bottom: 8px;
        border-bottom: 1px solid var(--sc-border);
    }}
    .sc-page-icon {{
        font-size: 1.35rem; line-height: 1;
        width: 42px; height: 42px;
        display: inline-flex; align-items: center; justify-content: center;
        border-radius: 12px;
        background: var(--sc-info-bg);
        border: 1px solid var(--sc-border);
    }}
    .sc-page-title {{
        font-family: "Anton", "Arial Narrow", "Manrope", sans-serif;
        font-size: 1.5rem; font-weight: 400; letter-spacing: -0.02em;
        background: linear-gradient(120deg, var(--sc-text) 60%, var(--sc-primary));
        -webkit-background-clip: text;
        background-clip: text;
        color: transparent;
    }}
    .sc-page-sub {{ color: var(--sc-muted); font-size: 0.85rem; margin: 1px 0 0 0; }}

    /* ---------- Hero (login / home) ---------- */
    .sc-hero {{ margin: 2px 0 14px 0; }}
    .sc-hero-kick {{
        display: inline-flex; align-items: center; gap: 6px;
        padding: 3px 10px;
        border-radius: 999px;
        background: var(--sc-info-bg);
        color: var(--sc-primary);
        font-size: 0.72rem; font-weight: 600;
        border: 1px solid var(--sc-border);
        margin-bottom: 8px;
    }}
    .sc-hero-title {{
        font-family: "Anton", "Arial Narrow", "Manrope", sans-serif;
        font-size: 2.3rem; font-weight: 400; line-height: 1.08;
        margin: 0 0 8px 0;
        background: linear-gradient(120deg, var(--sc-text) 45%, var(--sc-primary) 80%);
        -webkit-background-clip: text;
        background-clip: text;
        color: transparent;
    }}
    .sc-hero-sub {{ font-size: 0.95rem; color: var(--sc-muted); max-width: 62ch; margin: 0; }}

    /* ---------- Split hero ("Dot."-style login) ---------- */
    .sc-hero-title-xl {{
        font-family: "Anton", "Arial Narrow", "Manrope", sans-serif;
        font-size: clamp(2rem, 3.4vw, 2.9rem); font-weight: 400; line-height: 1.06;
        margin: 10px 0 12px 0; letter-spacing: -0.02em;
    }}
    .sc-hero-grad {{
        background: linear-gradient(120deg, var(--sc-primary), var(--sc-accent));
        -webkit-background-clip: text; background-clip: text; color: transparent;
    }}
    .sc-dot-cream {{ color: var(--sc-accent); }}
    .sc-hero-sub-xl {{ font-size: 1rem; color: var(--sc-muted); max-width: 46ch; margin: 0; }}
    .sc-hero-hint {{
        display: flex; align-items: center; gap: 9px; margin-top: 18px;
        color: var(--sc-muted); font-size: 0.82rem;
    }}
    .sc-hero-hint .sc-dot {{
        width: 9px; height: 9px; border-radius: 50%; flex: none;
        background: var(--sc-primary); box-shadow: 0 0 12px var(--sc-primary);
    }}
    .sc-visual {{ position: relative; width: min(460px, 100%); margin: 12px auto 0 auto; }}
    .sc-visual-circle {{
        width: 100%; aspect-ratio: 1; border-radius: 50%;
        background-size: cover; background-position: center 60%;
        background-color: var(--sc-surface);
        border: 2px solid var(--sc-border);
        outline: 1px solid rgba(226, 188, 130, 0.28); outline-offset: 12px;
        box-shadow: 0 0 0 14px rgba(227, 27, 46, 0.05),
                    0 30px 90px rgba(0, 0, 0, 0.45);
    }}
    .sc-visual-circle svg {{ display: block; width: 100%; height: 100%; }}
    .sc-visual-code {{ overflow: hidden; }}
    .sc-chip {{
        position: absolute; display: flex; align-items: center; gap: 10px;
        background: var(--sc-surface); border: 1px solid var(--sc-border);
        border-radius: 12px; padding: 8px 12px; box-shadow: var(--sc-shadow);
        min-width: 158px;
    }}
    .sc-chip b {{ display: block; font-family: "Manrope", system-ui, sans-serif; font-size: 0.9rem; }}
    .sc-chip small {{ display: block; color: var(--sc-muted); font-size: 0.68rem; }}
    .sc-chip-ico {{
        width: 30px; height: 30px; border-radius: 9px; flex: none;
        display: inline-flex; align-items: center; justify-content: center;
        background: var(--sc-info-bg); border: 1px solid var(--sc-border); font-size: 0.95rem;
    }}
    .sc-chip-a {{ top: 13%; left: -44px; }}
    .sc-chip-b {{ bottom: 21%; right: -40px; }}
    .sc-visual-caption {{
        display: flex; align-items: flex-end; justify-content: space-between; gap: 12px;
        margin-top: 22px; padding-top: 12px; border-top: 1px solid var(--sc-border);
    }}
    .sc-visual-title {{ font-family: "Manrope", system-ui, sans-serif; font-weight: 400; font-size: 0.95rem; }}
    .sc-visual-sub {{ color: var(--sc-muted); font-size: 0.75rem; margin-top: 2px; }}
    .sc-visual-dots {{ color: var(--sc-primary); letter-spacing: 5px; font-size: 0.78rem; }}

    /* ---------- KPI cards ---------- */
    .sc-kpi {{
        position: relative;
        background: var(--sc-surface);
        border: 1px solid var(--sc-border);
        border-radius: 14px;
        padding: 12px 14px;
        box-shadow: var(--sc-shadow);
        min-height: 88px;
        display: flex;
        flex-direction: column;
        justify-content: center;
        overflow: hidden;
        transition: border-color 0.15s ease, transform 0.15s ease;
    }}
    .sc-kpi::before {{
        content: "";
        position: absolute; inset: 0 0 auto 0;
        height: 2px;
        background: linear-gradient(90deg, var(--sc-primary), transparent 70%);
        opacity: 0.8;
    }}
    .sc-kpi:hover {{ border-color: var(--sc-primary); transform: translateY(-1px); }}
    .sc-kpi-label {{
        font-size: 0.66rem; font-weight: 400; color: var(--sc-muted);
        text-transform: uppercase; letter-spacing: 0.06em; margin: 0 0 5px 0;
        white-space: nowrap;
    }}
    .sc-kpi-value {{
        font-family: "Anton", "Arial Narrow", "Manrope", sans-serif;
        font-size: 1.65rem; font-weight: 400; color: var(--sc-text); margin: 0;
        letter-spacing: -0.02em;
    }}
    .sc-kpi-delta {{ font-size: 0.8rem; font-weight: 600; margin-top: 3px; }}
    .sc-kpi-delta.up {{ color: var(--sc-success); }}
    .sc-kpi-delta.down {{ color: var(--sc-danger); }}
    .sc-kpi-delta.neutral {{ color: var(--sc-muted); }}

    /* ---------- Section cards ----------------------------------------------
       Streamlit widgets cannot live inside a markdown-opened <div>, so
       ui.section_card wraps content in st.container(border=True) and this CSS
       turns those bordered containers into design-system cards. */
    [data-testid="stVerticalBlockBorderWrapper"] {{
        background: var(--sc-surface);
        border: 1px solid var(--sc-border) !important;
        border-radius: 14px !important;
        box-shadow: var(--sc-shadow);
        padding: 10px 14px 10px 14px !important;
    }}
    .sc-section-head {{
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 0 2px 8px 2px;
        margin-bottom: 8px;
        border-bottom: 1px solid var(--sc-border);
    }}
    .sc-section-title {{
        font-family: "Anton", "Arial Narrow", "Manrope", sans-serif;
        font-size: 0.95rem; font-weight: 400; color: var(--sc-text); margin: 0;
    }}
    .sc-section-sub {{
        font-size: 0.78rem; color: var(--sc-muted); margin: 0;
        padding-top: 1px;
    }}
    .sc-section-icon {{
        font-size: 1.05rem; line-height: 1;
        width: 30px; height: 30px;
        display: inline-flex; align-items: center; justify-content: center;
        border-radius: 9px;
        background: var(--sc-info-bg);
        border: 1px solid var(--sc-border);
        flex: none;
    }}

    /* ---------- Badges / chips (soft, translucent) ---------- */
    .sc-badge {{
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 1px 9px;
        border-radius: 999px;
        font-size: 0.72rem;
        font-weight: 400;
        letter-spacing: 0.02em;
        border: 1px solid;
        line-height: 1.5;
        white-space: nowrap;
    }}
    .sc-badge-neutral {{
        color: var(--sc-muted); border-color: var(--sc-border);
        background: var(--sc-surface-hover);
    }}
    .sc-badge-primary {{
        color: var(--sc-primary); border-color: var(--sc-primary);
        background: var(--sc-info-bg);
    }}
    .sc-badge-success {{
        color: var(--sc-success); border-color: var(--sc-success);
        background: var(--sc-success-bg);
    }}
    .sc-badge-warning {{
        color: var(--sc-warning); border-color: var(--sc-warning);
        background: var(--sc-warning-bg);
    }}
    .sc-badge-danger {{
        color: var(--sc-danger); border-color: var(--sc-danger);
        background: var(--sc-danger-bg);
    }}
    .sc-badge-info {{
        color: var(--sc-primary); border-color: var(--sc-primary);
        background: var(--sc-info-bg);
    }}

    /* ---------- Login card --------------------------------------------------
       The .sc-login-card div opened via st.markdown stays empty (widgets are
       rendered as siblings), so it must have no visuals. The real card is the
       st.form container, styled below. */
    .sc-login-card {{ max-width: 440px; margin: 14px 0 0 0; }}
    [data-testid="stForm"] {{
        background: var(--sc-surface);
        border: 1px solid var(--sc-border);
        border-radius: 16px;
        padding: 16px 16px 12px 16px;
        box-shadow: var(--sc-shadow);
    }}
    .sc-login-card .stForm {{ gap: 8px; }}
    .sc-login-card .stTextInput > div > div {{ background: var(--sc-input-bg); }}
    .sc-demo-buttons {{ max-height: 0; overflow: hidden; }}
    .sc-demo-buttons .stButton > button {{
        width: 100%;
        justify-content: center;
    }}

    /* ---------- Empty / error states ---------- */
    .sc-empty, .sc-error-state {{
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 34px 24px;
        border: 1px dashed var(--sc-border);
        border-radius: 14px;
        background: var(--sc-surface);
        color: var(--sc-text);
    }}
    .sc-error-state {{ border-style: solid; border-color: var(--sc-danger); }}
    .sc-empty-icon {{ font-size: 2.2rem; margin-bottom: 8px; }}
    .sc-empty-title {{
        font-family: "Anton", "Arial Narrow", "Manrope", sans-serif;
        font-size: 1.05rem; font-weight: 600; margin: 0 0 5px 0;
    }}
    .sc-empty-body {{
        color: var(--sc-muted); font-size: 0.88rem; text-align: center;
        max-width: 420px; margin: 0 auto 12px auto;
    }}

    /* ---------- Tables ---------- */
    .sc-table-wrapper {{
        overflow-x: auto;
        margin: 6px 0;
        border: 1px solid var(--sc-border);
        border-radius: 12px;
        background: var(--sc-surface);
        box-shadow: var(--sc-shadow);
    }}
    .sc-table {{ width: 100%; border-collapse: collapse; font-size: 0.84rem; }}
    .sc-table th {{
        background: var(--sc-surface-hover);
        color: var(--sc-muted);
        font-size: 0.66rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        text-align: left;
        padding: 8px 10px;
        border-bottom: 1px solid var(--sc-border);
        position: sticky;
        top: 0;
    }}
    .sc-table td {{
        padding: 7px 10px;
        border-bottom: 1px solid var(--sc-border);
        vertical-align: middle;
    }}
    .sc-table tr:last-child td {{ border-bottom: none; }}
    .sc-table tr:hover td {{ background: var(--sc-info-bg); }}
    .sc-nowrap {{ white-space: nowrap; }}

    /* Inline mini progress bar used inside table cells */
    .sc-progress {{ display: flex; align-items: center; gap: 8px; font-size: 0.78rem; }}
    .sc-progress-track {{
        flex: 1;
        height: 6px;
        background: var(--sc-grid);
        border-radius: 999px;
        overflow: hidden;
    }}
    .sc-progress-bar {{
        height: 100%;
        border-radius: 999px;
        background: linear-gradient(90deg, var(--sc-primary), var(--sc-accent));
    }}

    /* ---------- AI-generated label ---------- */
    .sc-ai {{
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 1px 9px;
        border-radius: 999px;
        background: var(--sc-info-bg);
        color: var(--sc-primary);
        font-size: 0.7rem;
        font-weight: 700;
        border: 1px solid var(--sc-border);
    }}

    /* ---------- Footer ---------- */
    .sc-footer {{
        margin-top: 14px;
        padding: 10px 0 0 0;
        border-top: 1px solid var(--sc-border);
        color: var(--sc-muted);
        font-size: 0.74rem;
        text-align: center;
    }}
    .sc-footer a {{ color: var(--sc-primary); text-decoration: none; }}
    .sc-footer a:hover {{ text-decoration: underline; }}

    /* ---------- Scrollbar ---------- */
    ::-webkit-scrollbar {{ width: 9px; height: 9px; }}
    ::-webkit-scrollbar-track {{ background: transparent; }}
    ::-webkit-scrollbar-thumb {{
        background: var(--sc-border);
        border-radius: 999px;
        border: 2px solid var(--sc-bg);
    }}
    ::-webkit-scrollbar-thumb:hover {{ background: var(--sc-primary); }}

    /* ---------- Responsive ---------- */
    @media (max-width: 640px) {{
        .sc-page-title {{ font-size: 1.2rem; }}
        .sc-hero-title {{ font-size: 1.7rem; }}
        .sc-hero-title-xl {{ font-size: 1.75rem; }}
        .sc-visual {{ width: min(300px, 84%); margin-top: 20px; }}
        .sc-visual-circle {{ outline-offset: 8px; box-shadow: 0 0 0 8px rgba(227,27,46,0.05); }}
        .sc-chip {{ min-width: 0; padding: 6px 9px; }}
        .sc-chip small {{ display: none; }}
        .sc-chip-a {{ left: -8px; top: 9%; }}
        .sc-chip-b {{ right: -8px; bottom: 16%; }}
        .sc-table {{ font-size: 0.78rem; }}
        .sc-table th, .sc-table td {{ padding: 6px 8px; }}
        .sc-kpi-value {{ font-size: 1.4rem; }}
    }}
    
    header[data-testid="stHeader"],
    [data-testid="stDecoration"] {{
        background: #0d0d0f !important;
    }}

    [data-testid="stAppViewContainer"],
    [data-testid="stMain"],
    .stApp {{
        background-color: #0d0d0f !important;
    }}

    .stApp,
    .stApp p,
    .stApp span,
    .stApp label,
    .stApp div,
    .stApp button {{
        font-family: "Manrope", sans-serif;
    }}

    .stApp h1,
    .stApp h2,
    .stApp h3,
    .stApp h4,
    .stApp h5,
    .stApp h6 {{
        font-family: "Manrope", sans-serif !important;
        font-weight: 400 !important;
    }}

    .sc-hero-title-xl,
    .sc-hero-title {{
        font-family: "Manrope", sans-serif !important;
        font-weight: 400 !important;
    }}

    .sc-page-title,
    .sc-section-title {{
        font-weight: 400 !important;
    }}

    .stButton button,
    [data-testid="stFormSubmitButton"] button {{
    font-weight: 400 !important;
    }}

    .sc-logo-word,
    .sc-badge,
    .sc-kpi-label {{
        font-weight: 400 !important;
    }}

    /* ===== DARK INPUT COMPONENTS ===== */

    /* Text inputs and text areas */
    .stTextInput input,
    .stTextArea textarea,
    div[data-baseweb="input"] input,
    div[data-baseweb="textarea"] textarea {{
        background-color: #24242D !important;
        color: #E6E6EB !important;
        border: 1px solid #383842 !important;
        border-radius: 9px !important;
    }}

    /* Dropdowns */
div[data-baseweb="select"] > div {{
        background-color: #24242D !important;
        color: #E6E6EB !important;
        border-color: #383842 !important;
    }}

    /* Dropdown text */
    div[data-baseweb="select"] span {{
        color: #E6E6EB !important;
    }}

    /* Dropdown menu */
    div[data-baseweb="popover"],
    div[role="listbox"] {{
        background-color: #24242D !important;
        color: #E6E6EB !important;
    }}

    /* Placeholder text */
    .stTextInput input::placeholder,
    .stTextArea textarea::placeholder {{
        color: #92929E !important;
        opacity: 1;
    }}

    /* Focus effect */
    .stTextInput input:focus,
    .stTextArea textarea:focus {{
        border-color: #F04452 !important;
        box-shadow: 0 0 0 1px #F04452 !important;
    }}
    </style>
    """
    return "\n".join(line for line in css.splitlines() if line.strip())


def _apply_theme() -> None:
    """Set ``data-theme`` on the app root so CSS variables follow the theme.

    Runs inside the Streamlit iframe; reaches the parent document (same origin)
    where ``.stApp`` lives.
    """
    html = (
        "<script>"
        "(function() {"
        "var el = window.parent.document.querySelector('.stApp');"
        f"if (el) el.setAttribute('data-theme', '{get_theme()}');"
        "})();"
        "</script>"
    )
    st.components.v1.html(html, height=0, width=0)


def inject_brand_chip() -> None:
    """Fixed header chips rendered in the Streamlit top bar (all pages).

    Right: the brand chip — gradient logo mark + "SalesCopilot AI." wordmark.
    Left: today's date and the signed-in role. Implemented with a tiny script
    that appends two fixed elements to the Streamlit parent document (same
    technique as ``_apply_theme``); they are re-created on every rerun so the
    date, role and theme colors always stay in sync.
    """
    from datetime import datetime

    user = st.session_state.get("sc_auth_user") if hasattr(st, "session_state") else None
    role = ""
    if isinstance(user, dict):
        role = ROLE_LABELS.get(user.get("role", ""), user.get("role", ""))
    date_str = datetime.now().strftime("%a, %d %b %Y")
    left_text = f"{date_str} · {role}" if role else date_str

    dark = get_theme() == "dark"
    if dark:
        chip_bg = "rgba(13,13,15,0.55)"
        chip_border = "rgba(255,255,255,0.14)"
        chip_color = "#f5f4f6"
        date_color = "#9d9da6"
        em_color = "#e2bc82"
    else:
        chip_bg = "rgba(255,253,248,0.72)"
        chip_border = "rgba(25,20,22,0.14)"
        chip_color = "#191416"
        date_color = "#6f6a72"
        em_color = "#a3803c"

    css_text = (
        "#sc-brand-chip,#sc-date-chip{position:fixed;top:7px;height:30px;"
        "display:flex;align-items:center;gap:8px;z-index:999990;"
        "font-family:Manrope,system-ui,sans-serif;font-size:0.8rem;font-weight:600;"
        "border-radius:10px;padding:0 12px;pointer-events:none;"
        f"background:{chip_bg};border:1px solid {chip_border};"
        f"color:{chip_color};backdrop-filter:blur(8px);"
        "-webkit-backdrop-filter:blur(8px);}"
        "#sc-brand-chip{right:58px;}"
        f"#sc-date-chip{{left:260px;color:{date_color};font-weight:500;}}"
        "#sc-brand-chip .m{width:22px;height:22px;border-radius:7px;flex:none;"
        "display:flex;align-items:center;justify-content:center;"
        "background:linear-gradient(135deg,#e31b2e,#b8833f);color:#fff;"
        "font-weight:800;font-size:12px;}"
        f"#sc-brand-chip em{{font-style:normal;color:{em_color};}}"
        "@media(max-width:640px){#sc-date-chip{display:none;}}"
    )
    js = (
        "<script>(function(){var d=window.parent.document;"
        "var ob=d.getElementById('sc-brand-chip');if(ob)ob.remove();"
        "var od=d.getElementById('sc-date-chip');if(od)od.remove();"
        "var os=d.getElementById('sc-chip-style');if(os)os.remove();"
        "var s=d.createElement('style');s.id='sc-chip-style';"
        f"s.textContent={css_text!r};"
        "d.head.appendChild(s);"
        "var c=d.createElement('div');c.id='sc-brand-chip';"
        "c.innerHTML='<span class=\"m\">S</span>SalesCopilot <em>AI</em>.';"
        "d.body.appendChild(c);"
        "var dt=d.createElement('div');dt.id='sc-date-chip';"
        f"dt.textContent={left_text!r};"
        "d.body.appendChild(dt);})();</script>"
    )
    st.components.v1.html(js, height=0, width=0)


def inject_css() -> None:
    """Inject the design-system stylesheet and apply the current theme.

    Safe to call on every page run (idempotent). Call once at the top of each
    page module and in ``app.py``.
    """
    st.markdown(_css(), unsafe_allow_html=True)
    _apply_theme()
    inject_brand_chip()


# --------------------------------------------------------------------------- #
# Components
# --------------------------------------------------------------------------- #


def logo_html(
    mark: str = "S",
    name: str = "SalesCopilot <em>AI</em>",
    sub: str | None = "AI co-pilot for sales",
) -> str:
    """Return the branded logo markup (gradient mark + wordmark).

    Args:
        mark: Letter/glyph inside the gradient square.
        name: Wordmark; ``<em>`` spans get the green→cream gradient.
        sub: Optional small uppercase tagline underneath.
    """
    sub_html = f'<p class="sc-logo-sub">{sub}</p>' if sub else ""
    return (
        f'<div class="sc-logo">'
        f'<span class="sc-logo-mark">{mark}</span>'
        f'<div><div class="sc-logo-word">{name}</div>{sub_html}</div>'
        "</div>"
    )


def logo(mark: str = "S", name: str = "SalesCopilot <em>AI</em>",
         sub: str | None = "AI co-pilot for sales") -> None:
    """Render the branded logo block."""
    st.markdown(logo_html(mark, name, sub), unsafe_allow_html=True)


def login_visual_html(
    caption_title: str = "Q4 pipeline overview",
    caption_sub: str = "10 pages · 2 personas · synthetic demo data",
) -> str:
    """Return the right-hand circular hero visual for the split login page.

    "Dot."-style composition, rendered 100% in code (inline SVG — **no image
    files needed**): a glowing emerald growth curve rising into a cream arrow
    head, orbiting light particles and concentric guide rings on a deep
    green-black gradient, plus two floating glass stat chips and a caption
    bar underneath.
    """
    svg = (
        '<svg viewBox="0 0 400 400" xmlns="http://www.w3.org/2000/svg" '
        'preserveAspectRatio="xMidYMid slice" aria-hidden="true">'
        "<defs>"
        '<radialGradient id="scvBg" cx="50%" cy="40%" r="80%">'
        '<stop offset="0%" stop-color="#2a1214"/>'
        '<stop offset="55%" stop-color="#141114"/>'
        '<stop offset="100%" stop-color="#0d0d0f"/>'
        "</radialGradient>"
        '<linearGradient id="scvLine" x1="0%" y1="0%" x2="100%" y2="0%">'
        '<stop offset="0%" stop-color="#c81728"/>'
        '<stop offset="55%" stop-color="#e31b2e"/>'
        '<stop offset="100%" stop-color="#e2bc82"/>'
        "</linearGradient>"
        '<linearGradient id="scvArea" x1="0%" y1="0%" x2="0%" y2="100%">'
        '<stop offset="0%" stop-color="rgba(227,27,46,0.30)"/>'
        '<stop offset="100%" stop-color="rgba(227,27,46,0)"/>'
        "</linearGradient>"
        '<filter id="scvSoft" x="-50%" y="-50%" width="200%" height="200%">'
        '<feGaussianBlur stdDeviation="7"/>'
        "</filter>"
        "</defs>"
        '<rect width="400" height="400" fill="url(#scvBg)"/>'
        '<g fill="none" stroke="#2b2529">'
        '<circle cx="200" cy="200" r="148" opacity="0.75"/>'
        '<circle cx="200" cy="200" r="106" opacity="0.55"/>'
        '<circle cx="200" cy="200" r="66" opacity="0.35"/>'
        "</g>"
        '<ellipse cx="205" cy="205" rx="120" ry="80" '
        'fill="rgba(227,27,46,0.16)" filter="url(#scvSoft)"/>'
        '<path d="M64,304 C120,284 152,214 200,192 C248,170 284,124 328,88 '
        'L328,336 L64,336 Z" fill="url(#scvArea)"/>'
        '<path d="M64,304 C120,284 152,214 200,192 C248,170 284,124 328,88" '
        'fill="none" stroke="url(#scvLine)" stroke-width="7" '
        'stroke-linecap="round"/>'
        '<polygon points="348,66 337,98 320,79" fill="#e2bc82"/>'
        '<circle cx="328" cy="88" r="11" fill="rgba(226,188,130,0.85)" '
        'filter="url(#scvSoft)"/>'
        '<circle cx="328" cy="88" r="5" fill="#f7e3c0"/>'
        '<g fill="#e2bc82">'
        '<circle cx="118" cy="122" r="3" opacity="0.9"/>'
        '<circle cx="266" cy="78" r="2.5" opacity="0.7"/>'
        '<circle cx="92" cy="216" r="2" opacity="0.6"/>'
        '<circle cx="298" cy="242" r="2.5" opacity="0.5"/>'
        '<circle cx="196" cy="70" r="2" opacity="0.8"/>'
        '<circle cx="142" cy="270" r="2" opacity="0.45"/>'
        "</g>"
        "</svg>"
    )
    return (
        '<div class="sc-visual">'
        '<div class="sc-visual-circle sc-visual-code" role="img" '
        'aria-label="Abstract emerald growth artwork">'
        f"{svg}"
        "</div>"
        '<div class="sc-chip sc-chip-a"><span class="sc-chip-ico">📈</span>'
        "<div><b>Lead score 92</b><small>Tier A · hot lead</small></div></div>"
        '<div class="sc-chip sc-chip-b"><span class="sc-chip-ico">🔮</span>'
        "<div><b>+12% MoM</b><small>Q4 revenue forecast</small></div></div>"
        '<div class="sc-visual-caption"><div>'
        f'<div class="sc-visual-title">{caption_title}</div>'
        f'<div class="sc-visual-sub">{caption_sub}</div></div>'
        '<div class="sc-visual-dots">●○○</div></div>'
        "</div>"
    )


def page_header(icon: str, title: str, subtitle: str | None = None) -> None:
    """Render the standard page header: icon chip + title + optional subtitle."""
    sub = f'<p class="sc-page-sub">{subtitle}</p>' if subtitle else ""
    st.markdown(
        f'<div class="sc-page-header">'
        f'<span class="sc-page-icon">{icon}</span>'
        f'<div><div class="sc-page-title">{title}</div>{sub}</div></div>',
        unsafe_allow_html=True,
    )


def kpi_card(
    label: str,
    value: str,
    delta: str | None = None,
    delta_kind: str = "neutral",
    help_text: str | None = None,
) -> None:
    """Render one KPI/metric card.

    Args:
        label: Small uppercase label.
        value: Big main value (formatted by the caller).
        delta: Optional small delta line underneath.
        delta_kind: ``up`` / ``down`` / ``neutral`` for the delta color.
        help_text: Optional tooltip shown next to the label.
    """
    help_html = (
        f' <span title="{help_text}" style="border-bottom:1px dotted var(--sc-muted);cursor:help">(?)</span>'
        if help_text
        else ""
    )
    delta_html = f'<p class="sc-kpi-delta {delta_kind}">{delta}</p>' if delta else ""
    st.markdown(
        f'<div class="sc-kpi">'
        f'<p class="sc-kpi-label">{label}{help_html}</p>'
        f'<p class="sc-kpi-value">{value}</p>{delta_html}</div>',
        unsafe_allow_html=True,
    )


def kpi_row(cards: list[tuple[str, str]], columns: int = 4) -> None:
    """Render a row of KPI cards.

    Args:
        cards: list of ``(label, value)`` pairs (use ``kpi_card`` inside
            ``st.columns`` directly for deltas).
        columns: number of columns (stacks automatically on narrow screens).
    """
    cols = st.columns(columns)
    for col, (label, value) in zip(cols, cards):
        with col:
            kpi_card(label, value)


@contextmanager
def section_card(
    title: str | None = None, icon: str | None = None, subtitle: str | None = None
) -> None:
    """Context manager rendering a bordered section card that CONTAINS widgets.

    Use::

        with ui.section_card("Filters", icon="🔎"):
            st.selectbox(...)

    Widgets rendered inside the ``with`` block are visually enclosed in the
    card. This works because the card is a real ``st.container(border=True)``
    (Streamlit widgets cannot live inside a markdown-opened ``<div>``); the
    border wrapper is styled into a design-system card by ``inject_css``.

    Args:
        title: Section heading.
        icon: Emoji shown next to the heading.
        subtitle: Small muted caption under the heading.
    """
    head_parts = []
    if title:
        head_parts.append(f'<span class="sc-section-title">{title}</span>')
    if subtitle:
        head_parts.append(f'<p class="sc-section-sub">{subtitle}</p>')
    with st.container(border=True):
        if head_parts:
            icon_html = f'<span class="sc-section-icon">{icon}</span>' if icon else ""
            st.markdown(
                f'<div class="sc-section-head">{icon_html}'
                f'<div>{"".join(head_parts)}</div></div>',
                unsafe_allow_html=True,
            )
        yield


def badge(label: str, kind: str = "neutral") -> None:
    """Render a chip/badge (risk band, lead tier, segment).

    Args:
        label: Badge text.
        kind: ``neutral`` | ``primary`` | ``success`` | ``warning`` | ``danger``.
    """
    st.markdown(
        f'<span class="sc-badge sc-badge-{kind}">{label}</span>',
        unsafe_allow_html=True,
    )


def badge_html(label: str, kind: str = "neutral") -> str:
    """Return the badge HTML string (for embedding inside table cells)."""
    return f'<span class="sc-badge sc-badge-{kind}">{label}</span>'


def progress_bar(
    value: float, total: float = 100.0, color: str | None = None, show_value: bool = True
) -> str:
    """Return an inline mini progress bar as HTML (for table cells).

    Args:
        value: Current value.
        total: Max value (100 for scores, 1.0 for probabilities handled by caller).
        color: Optional bar color; defaults to the green→cream gradient.
        show_value: Whether to append the raw value text.
    """
    pct = max(0, min(100, (value / total) * 100)) if total else 0
    text = f'<span class="sc-nowrap">{value:g}</span>' if show_value else ""
    bar_style = f"background:{color}" if color else ""
    return (
        '<div class="sc-progress">'
        f'<div class="sc-progress-track">'
        f'<div class="sc-progress-bar" style="width:{pct}%;{bar_style}"></div>'
        f"</div>{text}</div>"
    )


def risk_badge(band: str) -> None:
    """Render a churn-risk-band chip with the right semantic color."""
    kind = {"Low": "success", "Medium": "warning", "High": "danger"}.get(
        band, "neutral"
    )
    badge(f"Risk: {band}", kind=kind)


def tier_badge(tier: str) -> None:
    """Render a lead-tier chip."""
    kind = {"A": "success", "B": "warning", "C": "danger"}.get(tier, "neutral")
    badge(f"Tier {tier}", kind=kind)


def empty_state(title: str, body: str, icon: str = "ℹ️") -> None:
    """Render a centred empty-state block."""
    st.markdown(
        f'<div class="sc-empty">'
        f'<div class="sc-empty-icon">{icon}</div>'
        f'<h2 class="sc-empty-title">{title}</h2>'
        f'<p class="sc-empty-body">{body}</p>'
        f"</div>",
        unsafe_allow_html=True,
    )


def error_state(title: str, body: str) -> None:
    """Render a centred error-state block (danger border)."""
    st.markdown(
        f'<div class="sc-error-state">'
        f'<div class="sc-empty-icon">🚫</div>'
        f'<h2 class="sc-empty-title">{title}</h2>'
        f'<p class="sc-empty-body">{body}</p>'
        f"</div>",
        unsafe_allow_html=True,
    )


def ai_label() -> None:
    """Render the standard ``AI-generated (demo)`` label."""
    st.markdown(
        '<span class="sc-ai">AI-generated (demo)</span>', unsafe_allow_html=True
    )


def ai_caption(text: str = "AI-generated (demo) — illustrative, not real.") -> None:
    """Render a caption with the AI label and a short disclaimer."""
    st.markdown(
        f'<span class="sc-ai">AI-generated (demo)</span> {text}',
        unsafe_allow_html=True,
    )


def footer() -> None:
    """Render the shared footer with the honesty / demo-grade disclaimer."""
    st.markdown(
        '<div class="sc-footer">'
        "<strong>SalesCopilot AI</strong> · Demo-grade access gate (bcrypt hashes, "
        "per-session lockout — not enterprise security). "
        "All customers, scores and predictions are synthetic, trained on public "
        "proxy datasets — illustrative, <strong>not real business predictions</strong>. "
        '<a href="https://github.com/yashwantmorabad/Quotient_AI" target="_blank" '
        'rel="noopener">Docs</a>'
        "</div>",
        unsafe_allow_html=True,
    )


def page_link(path: str, label: str, icon: str | None = None) -> None:
    """Wrapper around ``st.page_link`` with a safe fallback.

    ``st.page_link`` resolves against the navigation registry, so it raises when
    the page is opened directly (``streamlit run pages/X.py``) instead of through
    ``st.navigation``. In that case render a plain button instead of crashing.

    Args:
        path: Page script path, e.g. ``pages/1_Leads.py``.
        label: Link label.
        icon: Optional emoji icon.
    """
    try:
        st.page_link(path, label=label, icon=icon or "")
    except Exception:  # noqa: BLE001 — page not registered outside st.navigation
        st.button(
            label,
            key=f"sc_page_link_{Path(path).stem}",
            use_container_width=True,
        )
