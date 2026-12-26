"""Shared Plotly chart builders for the SalesCopilot AI app."""

import numpy as np
import plotly.graph_objects as go


def gauge_probability(value: float, title: str, max_value: float = 1.0,
                      high_threshold: float = 0.66, low_threshold: float = 0.33,
                      suffix: str = "") -> go.Figure:
    """Render a probability gauge with Low / Medium / High bands.

    Args:
        value: Probability value.
        title: Gauge title.
        max_value: Maximum of the axis.
        high_threshold: Start of the High band.
        low_threshold: Start of the Medium band.
        suffix: Text suffix for the value display.

    Returns:
        Plotly figure.
    """
    value = float(value)
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        number={"suffix": suffix, "font": {"size": 24}},
        domain={"x": [0, 1], "y": [0, 1]},
        title={"text": title, "font": {"size": 14}},
        gauge={
            "shape": "angular",
            "axis": {"range": [0, max_value]},
            "bar": {"color": "#2e7d32"},
            "steps": [
                {"range": [0, low_threshold], "color": "#e8f5e9"},
                {"range": [low_threshold, high_threshold], "color": "#fff8e1"},
                {"range": [high_threshold, max_value], "color": "#ffcdd2"},
            ],
            "threshold": {
                "line": {"color": "red", "width": 2},
                "value": high_threshold,
            },
        },
    ))
    fig.update_layout(margin=dict(t=40, b=10, l=10, r=10), height=220)
    return fig


def gauge_score(value: int, title: str) -> go.Figure:
    """Render a 0-100 lead-score gauge with A/B/C bands.

    Args:
        value: Lead score (0-100).
        title: Gauge title.

    Returns:
        Plotly figure.
    """
    value = int(value)
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        number={"suffix": "/100", "font": {"size": 24}},
        domain={"x": [0, 1], "y": [0, 1]},
        title={"text": title, "font": {"size": 14}},
        gauge={
            "shape": "angular",
            "axis": {"range": [0, 100]},
            "bar": {"color": "#1565c0"},
            "steps": [
                {"range": [0, 50], "color": "#ffcdd2"},
                {"range": [50, 80], "color": "#fff8e1"},
                {"range": [80, 100], "color": "#e8f5e9"},
            ],
            "threshold": {"line": {"color": "green", "width": 2}, "value": 80},
        },
    ))
    fig.update_layout(margin=dict(t=40, b=10, l=10, r=10), height=220)
    return fig


def drivers_bar(drivers: list[str], title: str = "Top drivers") -> go.Figure:
    """Horizontal bar of top SHAP drivers.

    Args:
        drivers: Top driver labels (order = most influential first).
        title: Chart title.

    Returns:
        Plotly figure.
    """
    labels = list(reversed(drivers[:3]))
    fig = go.Figure(go.Bar(
        x=list(range(len(labels), 0, -1)),
        y=labels,
        orientation="h",
        marker_color="#6a1b9a",
        hovertemplate="%{y}<extra></extra>",
    ))
    fig.update_layout(
        title=title,
        xaxis=dict(title="influence", showticklabels=False, range=[0, 4]),
        yaxis=dict(autorange="reversed"),
        margin=dict(t=40, b=30, l=10, r=10),
        height=220,
    )
    return fig


def empty_chart(message: str) -> go.Figure:
    """Return an empty figure with a centred message.

    Args:
        message: Text to show.

    Returns:
        Plotly figure.
    """
    fig = go.Figure()
    fig.add_annotation(
        text=message, x=0.5, y=0.5, showarrow=False,
        xref="paper", yref="paper",
        font=dict(size=14, color="#666"),
    )
    fig.update_layout(
        xaxis=dict(visible=False), yaxis=dict(visible=False),
        margin=dict(t=20, b=20, l=20, r=20), height=250,
    )
    return fig


def _readable(name, categorical_cols):
    """Turn a one-hot encoded feature name into a readable driver label."""
    if name.startswith("num__"):
        return name[len("num__"):]
    if name.startswith("cat__"):
        rest = name[len("cat__"):]
        for col in categorical_cols:
            prefix = col + "_"
            if rest.startswith(prefix):
                return f"{col} = {rest[len(prefix):]}"
        return rest
    return name


def shap_waterfall(Xt_row, explainer, feature_names: list[str],
                   categorical_cols: list[str],
                   title: str = "SHAP waterfall") -> go.Figure:
    """Horizontal waterfall of SHAP values for a single row.

    Args:
        Xt_row: Transformed feature matrix for one customer (1, n_features).
        explainer: Fitted ``shap.TreeExplainer``.
        feature_names: Encoded feature names in column order.
        categorical_cols: Original categorical column names (for labels).
        title: Chart title.

    Returns:
        Plotly figure: green pushes the probability up, red pushes it down.
    """
    shap_values = explainer.shap_values(Xt_row)
    if isinstance(shap_values, list):
        shap_values = shap_values[1]
    elif shap_values.ndim == 3:
        shap_values = shap_values[:, :, 1]
    values = shap_values[0]
    order = np.argsort(np.abs(values))
    labels = [_readable(feature_names[i], categorical_cols) for i in order]
    vals = [float(values[i]) for i in order]
    colors = ["#2e7d32" if v > 0 else "#c62828" for v in vals]
    fig = go.Figure(go.Bar(
        x=vals, y=labels, orientation="h", marker_color=colors,
        hovertemplate="%{y}: %{x:.3f}<extra></extra>",
    ))
    fig.update_layout(
        title=title,
        xaxis_title="SHAP value (push on probability)",
        margin=dict(t=40, b=30, l=10, r=10),
        height=420,
    )
    return fig
