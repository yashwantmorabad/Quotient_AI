"""Shared Plotly chart builders for the SalesCopilot AI app.

All charts use one shared theme (``src.ui`` "Emerald & Cream" palette,
light/dark aware) so the dashboard looks consistent across pages. Builders
return figures with transparent backgrounds, consistent fonts, titles and
hover text — no chart junk. Call ``apply_template`` on any ad-hoc figure.
"""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go

from src import ui

# Template name registered with plotly (light variant; dark is built on demand).
TEMPLATE_NAME = "salescopilot"

# Semantic colors shared with the design system. These resolve per-theme at
# call time (see the ``_t()`` helpers below) so gauges/bars match the active
# light (cream) or dark (emerald) palette.
GAUGE_BAR = ui.PRIMARY
GAUGE_THRESHOLD = ui.DANGER
DRIVER_UP = ui.SUCCESS
DRIVER_DOWN = ui.DANGER


def _theme() -> dict:
    """Return the palette dict for the currently active UI theme."""
    return ui.THEMES[ui.get_theme()]


def _font() -> dict:
    return {
        "family": '"Manrope", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif',
        "color": ui.theme_var("text"),
        "size": 12,
    }


def salescopilot_template(dark: bool = False) -> go.layout.Template:
    """Shared Plotly template matching the design-system theme.

    Args:
        dark: Whether to build the dark variant.

    Returns:
        A ``go.layout.Template`` registered under ``salescopilot`` (light) or
        ``salescopilot_dark``.
    """
    theme = ui.THEMES["dark" if dark else "light"]
    return go.layout.Template(
        layout=go.Layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=_font(),
            colorway=ui.COLORWAY,
            title=dict(
                font=dict(
                    family='"Manrope", system-ui, sans-serif',
                    size=13,
                    color=theme["text"],
                ),
                x=0.02,
            ),
            xaxis=dict(
                showgrid=True,
                gridcolor=theme["grid"],
                zeroline=False,
                tickfont=dict(size=10.5, color=theme["muted"]),
                title=dict(font=dict(size=11.5, color=theme["text"])),
                linecolor=theme["border"],
            ),
            yaxis=dict(
                showgrid=True,
                gridcolor=theme["grid"],
                zeroline=False,
                tickfont=dict(size=10.5, color=theme["muted"]),
                title=dict(font=dict(size=11.5, color=theme["text"])),
                linecolor=theme["border"],
            ),
            legend=dict(
                font=dict(size=10.5, color=theme["text"]),
                bgcolor="rgba(0,0,0,0)",
                bordercolor=theme["border"],
                orientation="h",
                yanchor="bottom",
                y=1.02,
                x=0,
            ),
            margin=dict(t=36, b=28, l=32, r=12),
            hovermode="x unified",
            hoverlabel=dict(
                font=dict(size=12, color=theme["text"]),
                bgcolor=theme["surface_hover"],
                bordercolor=theme["border"],
            ),
        )
    )


def apply_template(fig: go.Figure, dark: bool | None = None) -> go.Figure:
    if dark is None:
        dark = ui.get_theme() == "dark"

    theme = ui.THEMES["dark" if dark else "light"]

    fig.update_layout(
        template=salescopilot_template(dark),
        paper_bgcolor=theme["bg"],
        plot_bgcolor=theme["surface"],
        font=dict(
            family='"Manrope", sans-serif',
            color=theme["text"],
            size=12,
        ),
    )

    return fig

def gauge_probability(
    value: float,
    title: str,
    max_value: float = 1.0,
    high_threshold: float = 0.66,
    low_threshold: float = 0.33,
    suffix: str = "",
) -> go.Figure:
    """Render a probability gauge with Low / Medium / High bands."""
    value = float(value)
    theme = _theme()
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=value,
            number={"suffix": suffix, "font": {"size": 22, "color": theme["text"]}},
            domain={"x": [0, 1], "y": [0, 1]},
            title={"text": title, "font": {"size": 12.5, "color": theme["text"]}},
            gauge={
                "shape": "angular",
                "axis": {"range": [0, max_value], "tickcolor": theme["muted"]},
                "bar": {"color": theme["primary"], "thickness": 0.22},
                "bgcolor": theme["surface"],
                "borderwidth": 0,
                "steps": [
                    {"range": [0, low_threshold], "color": theme["success_bg"]},
                    {
                        "range": [low_threshold, high_threshold],
                        "color": theme["warning_bg"],
                    },
                    {"range": [high_threshold, max_value], "color": theme["danger_bg"]},
                ],
                "threshold": {
                    "line": {"color": theme["danger"], "width": 2},
                    "value": high_threshold,
                },
            },
        )
    )
    fig.update_layout(margin=dict(t=34, b=8, l=10, r=10), height=200)
    return apply_template(fig)


def gauge_score(value: int, title: str) -> go.Figure:
    """Render a 0-100 lead-score gauge with A/B/C bands."""
    value = int(value)
    theme = _theme()
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=value,
            number={"suffix": "/100", "font": {"size": 22, "color": theme["text"]}},
            domain={"x": [0, 1], "y": [0, 1]},
            title={"text": title, "font": {"size": 12.5, "color": theme["text"]}},
            gauge={
                "shape": "angular",
                "axis": {"range": [0, 100], "tickcolor": theme["muted"]},
                "bar": {"color": theme["primary"], "thickness": 0.22},
                "bgcolor": theme["surface"],
                "borderwidth": 0,
                "steps": [
                    {"range": [0, 50], "color": theme["danger_bg"]},
                    {"range": [50, 80], "color": theme["warning_bg"]},
                    {"range": [80, 100], "color": theme["success_bg"]},
                ],
                "threshold": {"line": {"color": theme["success"], "width": 2}, "value": 80},
            },
        )
    )
    fig.update_layout(margin=dict(t=34, b=8, l=10, r=10), height=200)
    return apply_template(fig)


def drivers_bar(drivers: list[str], title: str = "Top drivers") -> go.Figure:
    """Horizontal bar of top SHAP drivers (most influential first)."""
    labels = list(reversed(drivers[:3]))
    theme = _theme()
    fig = go.Figure(
        go.Bar(
            x=list(range(len(labels), 0, -1)),
            y=labels,
            orientation="h",
            marker_color=theme["primary"],
            hovertemplate="%{y}<extra></extra>",
        )
    )
    fig.update_layout(
        title=dict(
            text=title,
            font=dict(
                family='"Anton", "Arial Narrow", sans-serif',
                size=12.5,
                color=theme["text"],
            ),
        ),
        xaxis=dict(title="influence", showticklabels=False, range=[0, 4]),
        yaxis=dict(autorange="reversed"),
        margin=dict(t=34, b=22, l=10, r=10),
        height=200,
    )
    return apply_template(fig)


def empty_chart(message: str) -> go.Figure:
    """Return an empty figure with a centred message."""
    theme = _theme()
    fig = go.Figure()
    fig.add_annotation(
        text=message,
        x=0.5,
        y=0.5,
        showarrow=False,
        xref="paper",
        yref="paper",
        font=dict(size=13, color=theme["muted"]),
    )
    fig.update_layout(
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        margin=dict(t=16, b=16, l=16, r=16),
        height=220,
    )
    return apply_template(fig)


def _readable(name, categorical_cols):
    """Turn a one-hot encoded feature name into a readable driver label."""
    if name.startswith("num__"):
        return name[len("num__") :]
    if name.startswith("cat__"):
        rest = name[len("cat__") :]
        for col in categorical_cols:
            prefix = col + "_"
            if rest.startswith(prefix):
                return f"{col} = {rest[len(prefix):]}"
        return rest
    return name


def shap_waterfall(
    Xt_row,
    explainer,
    feature_names: list[str],
    categorical_cols: list[str],
    title: str = "SHAP waterfall",
) -> go.Figure:
    """Horizontal waterfall of SHAP values for a single row."""
    shap_values = explainer.shap_values(Xt_row)
    if isinstance(shap_values, list):
        shap_values = shap_values[1]
    elif shap_values.ndim == 3:
        shap_values = shap_values[:, :, 1]
    values = shap_values[0]
    order = np.argsort(np.abs(values))
    labels = [_readable(feature_names[i], categorical_cols) for i in order]
    vals = [float(values[i]) for i in order]
    theme = _theme()
    colors = [theme["success"] if v > 0 else theme["danger"] for v in vals]
    fig = go.Figure(
        go.Bar(
            x=vals,
            y=labels,
            orientation="h",
            marker_color=colors,
            hovertemplate="%{y}: %{x:.3f}<extra></extra>",
        )
    )
    fig.update_layout(
        title=dict(
            text=title,
            font=dict(
                family='"Anton", "Arial Narrow", sans-serif',
                size=12.5,
                color=theme["text"],
            ),
        ),
        xaxis_title="SHAP value (push on probability)",
        margin=dict(t=34, b=22, l=10, r=10),
        height=400,
    )
    return apply_template(fig)
