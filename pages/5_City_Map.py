"""Geographic view of civic complaints (geolocation / map tracking)."""

from __future__ import annotations

import pandas as pd
import pydeck as pdk
import streamlit as st

from src import config, geo, services, ui
from src.constants import CATEGORIES, PRIORITIES, STATUS_FLOW

ui.init_page("City map", "🗺️")
db = ui.get_db()
user = ui.require_login()
ui.sidebar()

st.title("🗺️ City complaint map")
st.caption("Every dot is a reported issue. Colour indicates priority; size indicates community upvotes.")

PRIORITY_RGB = {
    "Critical": [220, 38, 38, 210],
    "High": [234, 88, 12, 200],
    "Medium": [37, 99, 235, 190],
    "Low": [22, 163, 74, 180],
}

with st.sidebar:
    st.subheader("Map filters")
    status = st.selectbox("Status", ["All", *STATUS_FLOW], key="map_status")
    category = st.selectbox("Category", ["All", *CATEGORIES], key="map_category")
    priority = st.selectbox("Priority", ["All", *PRIORITIES], key="map_priority")

rows = services.list_complaints(
    db,
    status=None if status == "All" else status,
    category=None if category == "All" else category,
    priority=None if priority == "All" else priority,
    order_by="priority",
)
rows = [r for r in rows if r.get("latitude") is not None and r.get("longitude") is not None]

if not rows:
    st.info("No geolocated complaints match the filters.")
    st.stop()

frame = pd.DataFrame(
    [
        {
            "id": r["complaint_id"],
            "title": r["title"],
            "category": r["category"],
            "priority": r["priority"],
            "status": r["status"],
            "latitude": float(r["latitude"]),
            "longitude": float(r["longitude"]),
            "upvotes": int(r.get("upvotes") or 0),
            "color": PRIORITY_RGB.get(r["priority"], [120, 120, 120, 180]),
        }
        for r in rows
    ]
)

layer = pdk.Layer(
    "ScatterplotLayer",
    data=frame,
    get_position=["longitude", "latitude"],
    get_fill_color="color",
    get_radius="200 + upvotes * 40",
    radius_min_pixels=5,
    radius_max_pixels=40,
    pickable=True,
    auto_highlight=True,
)

center_lat = float(frame["latitude"].mean())
center_lon = float(frame["longitude"].mean())
view_state = pdk.ViewState(latitude=center_lat, longitude=center_lon, zoom=11, pitch=0)

deck = pdk.Deck(
    layers=[layer],
    initial_view_state=view_state,
    tooltip={
        "html": "<b>#{id}</b> {title}<br/>{category} · {priority} · {status}"
        "<br/>👍 {upvotes}",
        "style": {"backgroundColor": "#1f2937", "color": "white"},
    },
    map_style="https://basemaps.cartocdn.com/gl/positron-gl-style/style.json",
)
st.pydeck_chart(deck, use_container_width=True)

legend_cols = st.columns(4)
for column, (label, rgb) in zip(
    legend_cols, PRIORITY_RGB.items()
):
    column.markdown(
        f"<span style='color: rgb({rgb[0]},{rgb[1]},{rgb[2]}); font-weight:700'>●</span> {label}",
        unsafe_allow_html=True,
    )

st.caption(
    f"Showing {len(frame)} geolocated complaint(s). "
    f"Map centre: {geo.default_center()[0]:.4f}, {geo.default_center()[1]:.4f} "
    f"({config.SETTINGS.default_city})."
)
