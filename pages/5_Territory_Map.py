"""Page 5 — Territory Map: country-level revenue choropleth (Folium)."""

import json
from pathlib import Path

import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from src.app_state import (
    load_customers,
    missing_artifact_guard,
    render_disclaimer,
)
from src.config import COUNTRY_NAME_FIXES, RETAIL_COUNTRY

missing_artifact_guard()
render_disclaimer()

st.title("🗺️ Territory Map")
st.caption("Country-level revenue choropleth (Online Retail proxy data). "
           "**Country-level only** — no finer geography exists in the source data.")

ROOT = Path(__file__).resolve().parents[1]
geojson_path = ROOT / "world_countries.geojson"
with open(geojson_path) as fh:
    world = json.load(fh)
geojson_names = {f["properties"]["name"] for f in world["features"]}

country = pd.read_csv(RETAIL_COUNTRY)
country["map_name"] = country["territory"].map(COUNTRY_NAME_FIXES).fillna(country["territory"])

mapped = country[country["map_name"].isin(geojson_names)]
unmapped = country[~country["map_name"].isin(geojson_names)]

c1, c2 = st.columns(2)
c1.metric("Territories in data", f"{len(country)}")
c2.metric("Shown on map", f"{len(mapped)}")

if not unmapped.empty:
    st.warning("These territories could not be matched to a country boundary and "
               "are not shown on the map: " + ", ".join(sorted(unmapped["territory"])))
st.caption("Choropleth is country-level only. Revenue is synthetic proxy data — "
           "illustrative, not real territory performance.")

st.divider()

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
    world, name="boundaries",
    highlight_function=lambda x: {"weight": 2, "color": "#333"},
    tooltip=folium.GeoJsonTooltip(fields=["name"], aliases=["Country"]),
).add_to(m)

st_folium(m, width="stretch", height=520, returned_objects=[])
