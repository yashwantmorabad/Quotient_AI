"""Page 5 — Territory Map: country-level revenue choropleth (Folium)."""

from __future__ import annotations

import json
from pathlib import Path

import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from src.app_state import missing_artifact_guard
from src.auth import ROLE_MANAGER, require_login
from src.config import COUNTRY_NAME_FIXES, RETAIL_COUNTRY
from src.ui import ai_caption, footer, inject_css, kpi_card, page_header, section_card

PAGE_ID = "5_Territory_Map"
PAGE_TITLE = "Territory Map"
PAGE_ICON = "🗺️"
PAGE_SECTION = "Sales Manager"
PAGE_ROLES = (ROLE_MANAGER,)

inject_css()
user = require_login(roles=PAGE_ROLES)
if user is None:
    st.stop()

missing_artifact_guard()

ROOT = Path(__file__).resolve().parents[1]
geojson_path = ROOT / "world_countries.geojson"

page_header(
    "🗺️",
    "Territory Map",
    "Country-level revenue choropleth (Online Retail proxy data). "
    "**Country-level only** — no finer geography exists in the source data.",
)

with open(geojson_path) as fh:
    world = json.load(fh)
geojson_names = {f["properties"]["name"] for f in world["features"]}

country = pd.read_csv(RETAIL_COUNTRY)
country["map_name"] = (
    country["territory"].map(COUNTRY_NAME_FIXES).fillna(country["territory"])
)

mapped = country[country["map_name"].isin(geojson_names)]
unmapped = country[~country["map_name"].isin(geojson_names)]

k1, k2 = st.columns(2)
with k1:
    kpi_card("Territories in data", f"{len(country)}")
with k2:
    kpi_card("Shown on map", f"{len(mapped)}")

if not unmapped.empty:
    st.error(
        "These territories could not be matched to a country boundary and are not "
        "shown on the map: " + ", ".join(sorted(unmapped["territory"])),
        icon="🚫",
    )

st.divider()

with section_card(
    "Revenue by country",
    icon="🌍",
    subtitle="Choropleth is country-level only. Revenue is synthetic proxy data.",
):
    m = folium.Map(location=[20, 0], zoom_start=2)
    folium.Choropleth(
        geo_data=world,
        data=mapped,
        columns=["map_name", "revenue"],
        key_on="feature.properties.name",
        fill_color="YlOrRd",
        fill_opacity=0.7,
        line_opacity=0.3,
        nan_fill_color="lightgray",
        name="revenue",
    ).add_to(m)

    folium.GeoJson(
        world,
        name="boundaries",
        highlight_function=lambda x: {"weight": 2, "color": "#333"},
        tooltip=folium.GeoJsonTooltip(fields=["name"], aliases=["Country"]),
    ).add_to(m)

    st_folium(m, width="stretch", height=520, returned_objects=[])

ai_caption(
    "Choropleth is country-level only. Revenue is synthetic proxy data — illustrative, not real territory performance."
)
footer()
