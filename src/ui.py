"""Design system for SalesCopilot AI.

Single source of truth for the look and feel: one CSS injector (``inject_css``)
and a set of reusable components (page header, KPI cards, section cards,
badges/chips, empty/error states, AI label, footer). One palette, one font
(Google Fonts ``Inter`` with a system fallback), light/dark theme support, and
a shared Plotly template (see ``src/plotting.py``).

Palette (light / dark):
    primary   #2563eb / #3b82f6   primary actions and links
    accent    #0891b2 / #22d3ee   secondary accents
    success   #15803d / #22c55e   good / on-track states
    warning   #b45309 / #f59e0b   attention states
    danger    #dc2626 / #ef4444   errors / high risk
    neutrals  slate-50..slate-950 surfaces, text, borders

Honesty rule: every component is styled identically everywhere, and the footer
carries the synthetic-data disclaimer on every page.
"""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path

import streamlit as st

# --------------------------------------------------------------------------- #
# Palette
# --------------------------------------------------------------------------- #

PRIMARY = "#2563eb"
PRIMARY_DARK = "#3b82f6"
ACCENT = "#0891b2"
ACCENT_DARK = "#22d3ee"
SUCCESS = "#15803d"
SUCCESS_DARK = "#22c55e"
WARNING = "#b45309"
WARNING_DARK = "#f59e0b"
DANGER = "#dc2626"
DANGER_DARK = "#ef4444"

THEMES = {
    "light": {
        "bg": "#ffffff",
        "surface": "#f8fafc",
        "surface_hover": "#f1f5f9",
        "text": "#0f172a",
        "muted": "#64748b",
        "border": "#e2e8f0",
        "shadow": "0 1px 3px rgba(0, 0, 0, 0.08), 0 1px 2px rgba(0, 0, 0, 0.06)",
        "primary": PRIMARY,
        "primary_dark": PRIMARY_DARK,
        "accent": ACCENT,
        "success": SUCCESS,
        "warning": WARNING,
        "danger": DANGER,
        "success_bg": "#f0fdf4",
        "warning_bg": "#fffbeb",
        "danger_bg": "#fef2f2",
        "info_bg": "#eff6ff",
    },
    "dark": {
        "bg": "#020617",
        "surface": "#0f172a",
        "surface_hover": "#1e293b",
        "text": "#f8fafc",
        "muted": "#94a3b8",
        "border": "#334155",
        "shadow": "0 1px 3px rgba(0, 0, 0, 0.45)",
        "primary": PRIMARY_DARK,
        "primary_dark": PRIMARY,
        "accent": ACCENT_DARK,
        "success": SUCCESS_DARK,
        "warning": WARNING_DARK,
        "danger": DANGER_DARK,
        "success_bg": "#064e3b",
        "warning_bg": "#451a03",
        "danger_bg": "#450a0a",
        "info_bg": "#1e3a8a",
    },
}

GOOGLE_FONT_URL = (
    "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700"
    "&display=swap"
)

ROLE_LABELS = {
    "rep": "Sales Rep (Sam)",
    "manager": "Sales Manager (Maya)",
}


def get_theme() -> str:
    """Return the current theme name (``light`` or ``dark``)."""
    try:
        theme = str(st.session_state.get("sc_theme", "light")).lower()
    except Exception:  # noqa: BLE001 — no session context (e.g. import time)
        return "light"
    return theme if theme in THEMES else "light"


def theme_var(name: str) -> str:
    """Resolve a CSS variable value for the current theme."""
    return THEMES.get(get_theme(), THEMES["light"]).get(name, "")


# --------------------------------------------------------------------------- #
# CSS
# --------------------------------------------------------------------------- #


def _css() -> str:
    """Build the full stylesheet for the current theme."""
    t = THEMES[get_theme()]
    return f"""
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="{GOOGLE_FONT_URL}" rel="stylesheet">
    <style>
    :root {{
        --sc-bg: {t['bg']};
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
    }}
    .stApp {{
        font-family: "Inter", system-ui, -apple-system, "Segoe UI", Roboto,
        "Helvetica Neue", sans-serif;
        color: var(--sc-text);
        background: var(--sc-bg);
    }}
    /* Base typography */
    h1, h2, h3, h4, h5, h6 {{
        color: var(--sc-text);
        letter-spacing: -0.01em;
    }}
    /* Widget inputs stay readable in both themes */
    input, textarea, select {{
        color: var(--sc-text);
        background: var(--sc-surface);
        border: 1px solid var(--sc-border);
    }}
    .stSelectbox [data-baseweb="select"] > div,
    .stTextInput > div > div,
    .stTextArea > div > div {{
        background: var(--sc-surface) !important;
        border-color: var(--sc-border) !important;
    }}
    h1 {{ font-size: 1.75rem; font-weight: 700; margin: 0 0 0.25rem 0; }}
    h2 {{ font-size: 1.25rem; font-weight: 600; margin: 1rem 0 0.5rem 0; }}
    h3 {{ font-size: 1rem; font-weight: 600; margin: 0.75rem 0 0.35rem 0; }}
    p, .stMarkdown, .stCaption {{ color: var(--sc-text); }}
    .stCaption, caption {{ color: var(--sc-muted); font-size: 0.875rem; }}
    .stMarkdown p, .stText {{ font-size: 0.95rem; line-height: 1.55; }}

    /* Hide nothing by hand: chrome is hidden via .streamlit/config.toml
       (toolbarMode = "viewer"). Only cosmetic tweaks below. */

    /* ---------- Page header ---------- */
    .sc-page-header {{
        display: flex;
        align-items: center;
        gap: 12px;
        margin: 0 0 8px 0;
    }}
    .sc-page-icon {{ font-size: 1.75rem; line-height: 1; }}
    .sc-page-title {{ font-size: 1.75rem; font-weight: 700; letter-spacing: -0.02em; }}
    .sc-page-sub {{ color: var(--sc-muted); font-size: 0.95rem; margin: 2px 0 0 0; }}

    /* ---------- Hero (home page) ---------- */
    .sc-hero {{ margin: 6px 0 24px 0; }}
    .sc-hero-kick {{
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 2px 8px;
        border-radius: 999px;
        background: var(--sc-info-bg);
        color: var(--sc-primary);
        font-size: 0.75rem;
        font-weight: 600;
        border: 1px solid var(--sc-border);
        margin-bottom: 10px;
    }}
    .sc-hero-title {{ font-size: 2.6rem; font-weight: 800; line-height: 1.1; margin: 0 0 10px 0; }}
    .sc-hero-sub {{ font-size: 1.05rem; color: var(--sc-muted); max-width: 64ch; margin: 0; }}

    /* ---------- KPI cards ---------- */
    .sc-kpi {{ 
        background: var(--sc-surface);
        border: 1px solid var(--sc-border);
        border-radius: 12px;
        padding: 14px 16px;
        box-shadow: var(--sc-shadow);
        height: 118px;
        display: flex;
        flex-direction: column;
        justify-content: center;
    }}
    .sc-kpi-label {{ font-size: 0.8rem; font-weight: 600; color: var(--sc-muted); text-transform: uppercase; letter-spacing: 0.04em; margin-bottom: 6px; }}
    .sc-kpi-value {{ font-size: 1.9rem; font-weight: 700; color: var(--sc-text); margin: 0; }}
    .sc-kpi-delta {{ font-size: 0.85rem; font-weight: 600; margin-top: 4px; }}
    .sc-kpi-delta.up {{ color: var(--sc-success); }}
    .sc-kpi-delta.down {{ color: var(--sc-danger); }}
    .sc-kpi-delta.neutral {{ color: var(--sc-muted); }}

    /* ---------- Section cards ---------- */
    .sc-section {{
        background: var(--sc-surface);
        border: 1px solid var(--sc-border);
        border-radius: 12px;
        box-shadow: var(--sc-shadow);
        margin: 16px 0;
        overflow: hidden;
    }}
    .sc-section-head {{
        background: var(--sc-surface-hover);
        border-bottom: 1px solid var(--sc-border);
        padding: 10px 16px;
        display: flex;
        align-items: center;
        gap: 8px;
    }}
    .sc-section-title {{ font-size: 1rem; font-weight: 600; color: var(--sc-text); margin: 0; }}
    .sc-section-sub {{ font-size: 0.82rem; color: var(--sc-muted); margin: 0; }}
    .sc-section-body {{ padding: 14px 16px 16px 16px; }}

    /* ---------- Badges / chips ---------- */
    .sc-badge {{
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 2px 8px;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 600;
        letter-spacing: 0.02em;
        border: 1px solid;
        line-height: 1.4;
        white-space: nowrap;
    }}
    .sc-badge-neutral {{ color: var(--sc-muted); border-color: var(--sc-border); background: var(--sc-surface-hover); }}
    .sc-badge-primary {{ color: #ffffff; background: var(--sc-primary); border-color: var(--sc-primary); }}
    .sc-badge-success {{ color: #ffffff; background: var(--sc-success); border-color: var(--sc-success); }}
    .sc-badge-warning {{ color: #ffffff; background: var(--sc-warning); border-color: var(--sc-warning); }}
    .sc-badge-danger {{ color: #ffffff; background: var(--sc-danger); border-color: var(--sc-danger); }}
    .sc-badge-info {{ color: #ffffff; background: var(--sc-primary); border-color: var(--sc-primary); }}

    /* ---------- Login card ---------- */
    .sc-login-card {{
        background: var(--sc-surface);
        border: 1px solid var(--sc-border);
        border-radius: 14px;
        padding: 26px 22px;
        box-shadow: var(--sc-shadow);
        max-width: 410px;
        margin: 10px auto 24px auto;
    }}
    .sc-login-card .stForm {{ gap: 10px; }}
    .sc-login-card .stTextInput > div > div {{
        background: var(--sc-bg);
    }}
    .sc-demo-buttons {{ display: flex; gap: 8px; margin-top: 14px; }}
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
        padding: 60px 24px;
        border: 1px dashed var(--sc-border);
        border-radius: 12px;
        background: var(--sc-surface);
        color: var(--sc-text);
    }}
    .sc-empty {{ border-style: dashed; }}
    .sc-error-state {{ border-style: solid; border-color: var(--sc-danger); }}
    .sc-empty-icon {{ font-size: 3rem; margin-bottom: 12px; }}
    .sc-empty-title {{ font-size: 1.25rem; font-weight: 600; margin: 0 0 6px 0; }}
    .sc-empty-body {{ color: var(--sc-muted); font-size: 0.95rem; text-align: center; max-width: 420px; margin: 0 auto 16px auto; }}

    /* ---------- Tables (custom, badge + bar friendly) ---------- */
    .sc-table-wrapper {{ overflow-x: auto; margin: 8px 0; }}
    .sc-table {{
        width: 100%;
        border-collapse: collapse;
        font-size: 0.875rem;
        background: var(--sc-surface);
    }}
    .sc-table th {{
        background: var(--sc-surface-hover);
        color: var(--sc-muted);
        font-size: 0.72rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        text-align: left;
        padding: 8px 10px;
        border-bottom: 1px solid var(--sc-border);
    }}
    .sc-table td {{ padding: 8px 10px; border-bottom: 1px solid var(--sc-border); vertical-align: middle; }}
    .sc-table tr:last-child td {{ border-bottom: none; }}
    .sc-table tr:hover td {{ background: var(--sc-surface-hover); }}
    .sc-nowrap {{ white-space: nowrap; }}

    /* Inline mini progress bar used inside table cells */
    .sc-progress {{
        display: flex;
        align-items: center;
        gap: 8px;
        font-size: 0.8rem;
    }}
    .sc-progress-track {{
        flex: 1;
        height: 8px;
        background: rgba(0, 0, 0, 0.08);
        border-radius: 4px;
        overflow: hidden;
    }}
    .sc-progress-bar {{ height: 100%; border-radius: 4px; }}
    [data-theme="dark"] .sc-progress-track {{ background: rgba(255, 255, 255, 0.08); }}

    /* ---------- AI-generated label ---------- */
    .sc-ai {{
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 1px 8px;
        border-radius: 999px;
        background: var(--sc-info-bg);
        color: var(--sc-primary);
        font-size: 0.75rem;
        font-weight: 600;
        border: 1px solid var(--sc-border);
    }}

    /* ---------- Footer ---------- */
    .sc-footer {{
        margin-top: 26px;
        padding: 14px 0;
        border-top: 1px solid var(--sc-border);
        color: var(--sc-muted);
        font-size: 0.8rem;
        text-align: center;
    }}
    .sc-footer a {{ color: var(--sc-primary); text-decoration: none; }}
    .sc-footer a:hover {{ text-decoration: underline; }}

    /* ---------- Responsive ---------- */
    @media (max-width: 640px) {{
        .sc-page-title {{ font-size: 1.4rem; }}
        .sc-hero-title {{ font-size: 2rem; }}
        .sc-table {{ font-size: 0.8rem; }}
        .sc-table th, .sc-table td {{ padding: 6px 8px; }}
    }}
    </style>
    """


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


def inject_css() -> None:
    """Inject the design-system stylesheet and apply the current theme.

    Safe to call on every page run (idempotent). Call once at the top of each
    page module and in ``app.py``.
    """
    st.markdown(_css(), unsafe_allow_html=True)
    _apply_theme()


# --------------------------------------------------------------------------- #
# Components
# --------------------------------------------------------------------------- #


def page_header(icon: str, title: str, subtitle: str | None = None) -> None:
    """Render the standard page header: icon + title + optional subtitle."""
    sub = f'<p class="sc-page-sub">{subtitle}</p>' if subtitle else ""
    st.markdown(
        f'<div class="sc-page-header">'
        f'<span class="sc-page-icon">{icon}</span>'
        f'<div class="sc-page-title">{title}</div>{sub}</div>',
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
        cards: list of ``(label, value)`` pairs (optional 3rd/4th tuple items
            are not supported here; use ``kpi_card`` directly for deltas).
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
    """Context manager rendering a bordered section card.

    Use::

        with ui.section_card("Filters", icon="🔎"):
            st.selectbox(...)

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
    head = ""
    if head_parts:
        icon_html = f'<span class="sc-page-icon">{icon}</span>' if icon else ""
        head = (
            '<div class="sc-section-head">'
            f"{icon_html}"
            f'{"<div>" + "".join(head_parts) + "</div>" if head_parts else ""}'
            "</div>"
        )
    st.markdown(
        f'<div class="sc-section">{head}<div class="sc-section-body">',
        unsafe_allow_html=True,
    )
    try:
        yield
    finally:
        st.markdown("</div></div>", unsafe_allow_html=True)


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
    value: float, total: float = 100.0, color: str = PRIMARY, show_value: bool = True
) -> str:
    """Return an inline mini progress bar as HTML (for table cells).

    Args:
        value: Current value.
        total: Max value (100 for scores, 1.0 for probabilities handled by caller).
        color: Bar color (design-system color).
        show_value: Whether to append the raw value text.
    """
    pct = max(0, min(100, (value / total) * 100)) if total else 0
    text = f'<span class="sc-nowrap">{value:g}</span>' if show_value else ""
    return (
        '<div class="sc-progress">'
        f'<div class="sc-progress-track">'
        f'<div class="sc-progress-bar" style="width:{pct}%;background:{color}"></div>'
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
        '<a href="https://github.com" target="_blank" rel="noopener">Docs</a>'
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
