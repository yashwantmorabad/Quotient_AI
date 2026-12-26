"""Page 4 — Revenue Forecast: history, forecast, confidence band and backtest MAPE."""

from __future__ import annotations

import json

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.app_state import load_metrics, missing_artifact_guard
from src.auth import ROLE_MANAGER, require_login
from src.config import MODELS_DIR, RETAIL_MONTHLY
from src.plotting import apply_template
from src.ui import (
    PRIMARY,
    WARNING,
    ai_caption,
    footer,
    inject_css,
    kpi_card,
    page_header,
    section_card,
)

PAGE_ID = "4_Revenue_Forecast"
PAGE_TITLE = "Revenue Forecast"
PAGE_ICON = "📈"
PAGE_SECTION = "Sales Manager"
PAGE_ROLES = (ROLE_MANAGER,)

inject_css()
user = require_login(roles=PAGE_ROLES)
if user is None:
    st.stop()

missing_artifact_guard()

page_header(
    "📈",
    "Revenue Forecast",
    "Monthly e-commerce revenue with a forward forecast and confidence band "
    "(country-level proxy data — illustrative, not a real forecast).",
)

forecast_csv = MODELS_DIR / "forecast" / "forecast.csv"
mape_json = MODELS_DIR / "forecast" / "backtest_mape.json"
metrics = load_metrics()

monthly = pd.read_csv(RETAIL_MONTHLY, parse_dates=["month"]).sort_values("month")
forecast = pd.read_csv(forecast_csv, parse_dates=["month"]).sort_values("month")
with open(mape_json) as fh:
    mape_info = json.load(fh)

engine = mape_info.get("engine", "?")
mape = mape_info.get("backtest_mape", float("nan"))

k1, k2, k3 = st.columns(3)
with k1:
    kpi_card("Forecast engine", engine.title())
with k2:
    kpi_card("Backtest MAPE", f"{mape * 100:.1f}%" if pd.notna(mape) else "n/a")
with k3:
    kpi_card("History months", f"{len(monthly)}")
st.caption(
    "MAPE is the backtest error on the last 3 held-out months; the forecast "
    "itself is refit on all available history."
)

st.divider()

fig = go.Figure()
fig.add_trace(
    go.Scatter(
        x=monthly["month"],
        y=monthly["revenue"],
        name="Actual revenue",
        mode="lines+markers",
        line=dict(color=PRIMARY),
    )
)
fig.add_trace(
    go.Scatter(
        x=forecast["month"],
        y=forecast["yhat"],
        name="Forecast",
        mode="lines+markers",
        line=dict(color=WARNING, dash="dot"),
    )
)
# Confidence band (only where available).
if forecast["yhat_lower"].notna().any():
    fig.add_trace(
        go.Scatter(
            x=pd.concat([forecast["month"], forecast["month"][::-1]]),
            y=pd.concat([forecast["yhat_upper"], forecast["yhat_lower"][::-1]]),
            fill="toself",
            fillcolor="rgba(255,127,14,0.2)",
            line=dict(color="rgba(255,255,255,0)"),
            name="Confidence band",
            hoverinfo="skip",
            showlegend=True,
        )
    )

# Vertical separator between history and forecast.
sep = monthly["month"].max()
fig.add_vline(x=sep, line=dict(color="gray", dash="dash"), opacity=0.5)
fig.add_annotation(
    x=sep,
    y=1,
    yref="paper",
    text="forecast starts",
    showarrow=False,
    xanchor="left",
    font=dict(size=11, color="gray"),
)

fig.update_layout(
    title="Monthly revenue — history vs forecast",
    xaxis_title="Month",
    yaxis_title="Revenue",
    hovermode="x unified",
    legend=dict(orientation="h", yanchor="bottom", y=1.02),
    margin=dict(t=60, b=40, l=40, r=20),
    height=420,
)
apply_template(fig)
st.plotly_chart(fig, use_container_width=True)

st.divider()
with section_card(
    "Forecast table",
    icon="🗒️",
    subtitle="Rounded point estimates with the confidence band.",
):
    st.dataframe(
        forecast.assign(
            yhat=forecast["yhat"].round(0),
            yhat_lower=forecast["yhat_lower"].round(0),
            yhat_upper=forecast["yhat_upper"].round(0),
        ),
        use_container_width=True,
        hide_index=True,
        column_config={"month": st.column_config.DateColumn("month")},
    )

st.caption(
    "Data ends mid-December 2011 (the final month is partial and excluded "
    "from the forecast series). All figures are synthetic/proxy — illustrative only."
)
ai_caption()
footer()
