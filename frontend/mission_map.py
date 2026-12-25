"""Interactive geographic route editor and live flight map.
Map tiles are context, not a source of terrain physics."""
import math

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from backend.coordinates import local_to_geographic


def _point(latitude, longitude, altitude):
    return {
        "latitude": float(latitude),
        "longitude": float(longitude),
        "altitude": float(altitude),
    }


def waypoint_editor(scenario_id, default_altitude, show_altitude=True):
    """Start empty and let the operator select all route points."""
    prefix = f"route_{scenario_id}"
    points_key = prefix + "_points"
    rev_key = prefix + "_revision"
    clicked_key = prefix + "_last_click"
    st.session_state.setdefault(points_key, [])
    st.session_state.setdefault(rev_key, 0)
    map_epoch=prefix+"_map_epoch"
    st.session_state.setdefault(map_epoch,0)

    def save_points(points):
        st.session_state[points_key] = points
        st.session_state[rev_key] += 1
        if not points:
            st.session_state.pop(clicked_key,None)
            st.session_state[map_epoch]+=1
        st.rerun()

    points = st.session_state[points_key]
    left, right = st.columns([2.15, 1])
    with right:
        st.markdown("#### Waypoint controls")
        altitude = max(0.1, float(default_altitude))
        if show_altitude:
            altitude = st.number_input(
                "Height for new waypoints (m)", min_value=0.1,
                value=altitude, step=0.5, key=prefix + "_altitude"
            )
        with st.expander("Map centre / exact coordinates"):
            lat = st.number_input(
                "Latitude", min_value=-85.0, max_value=85.0,
                value=15.8598, format="%.7f", key=prefix + "_lat",
            )
            lon = st.number_input(
                "Longitude", min_value=-180.0, max_value=180.0,
                value=74.5072, format="%.7f", key=prefix + "_lon",
            )
            zoom = st.slider("Initial map zoom", 2, 22, 19, key=prefix + "_zoom")
            st.caption("Coordinates initially centre the map near Belagavi; no waypoints are preselected.")
            if st.button("Add these coordinates", key=prefix + "_manual"):
                candidate = _point(lat, lon, altitude)
                if not points or candidate != points[-1]:
                    save_points([*points, candidate])
        st.metric("Selected waypoints", len(points))
        undo, clear = st.columns(2)
        if undo.button("Undo last", disabled=not points, key=prefix + "_undo"):
            save_points(points[:-1])
        if clear.button("Clear route", disabled=not points, key=prefix + "_clear"):
            save_points([])
        if len(points) > 1:
            with st.expander("Reorder route"):
                selected = st.selectbox(
                    "Reorder waypoint", list(range(len(points))),
                    format_func=lambda i: f"WP {i + 1}", key=prefix + "_order",
                )
                up, down = st.columns(2)
                if up.button("Move up", disabled=selected == 0, key=prefix + "_up"):
                    reordered = points.copy()
                    reordered[selected-1], reordered[selected] = reordered[selected], reordered[selected-1]
                    save_points(reordered)
                if down.button("Move down", disabled=selected == len(points)-1, key=prefix + "_down"):
                    reordered = points.copy()
                    reordered[selected+1], reordered[selected] = reordered[selected], reordered[selected+1]
                    save_points(reordered)
        st.caption("For a fast evaluation, zoom in and choose points only a few metres apart.")

    with left:
        st.markdown("#### Select waypoints on the map")
        st.caption("Click to append a waypoint. Zoom/pan to any location; the route is entirely user-defined.")
        try:
            import folium
            from streamlit_folium import st_folium

            picker = folium.Map(location=[lat, lon], zoom_start=zoom, tiles=None, max_zoom=22)
            folium.TileLayer(
                "OpenStreetMap", max_zoom=22, max_native_zoom=19,
            ).add_to(picker)
            group = folium.FeatureGroup(name="Selected route")
            coordinates = [[p["latitude"], p["longitude"]] for p in points]
            if len(coordinates) > 1:
                folium.PolyLine(coordinates, color="#00b8a4", weight=4).add_to(group)
            for index, p in enumerate(points, 1):
                folium.CircleMarker(
                    [p["latitude"], p["longitude"]], radius=9,
                    color="#0b4251", fill=True, fill_color="#33d7b0",
                    fill_opacity=1,
                    tooltip=f"WP {index}: {p['altitude']:.1f} m",
                ).add_to(group)

            event = st_folium(
                picker, feature_group_to_add=group,
                key=f"{prefix}_map_{st.session_state[map_epoch]}", use_container_width=True, height=435,
                returned_objects=["last_clicked"],
            ) or {}
            clicked = event.get("last_clicked")
            if clicked:
                signature = (
                    round(float(clicked["lat"]), 9),
                    round(float(clicked["lng"]), 9),
                )
                if signature != st.session_state.get(clicked_key):
                    st.session_state[clicked_key] = signature
                    candidate = _point(*signature, altitude)
                    if not points or candidate != points[-1]:
                        save_points([*points, candidate])
        except ImportError:
            st.info("Map click selection needs folium and streamlit-folium. Exact coordinate entry remains available.")

    # The editor is deliberately applied explicitly: editing an input must not
    # silently overwrite a map click or a previously saved mission.
    with st.expander("Edit waypoint coordinates and heights"):
        st.caption("Edit individual waypoint heights or exact coordinates and apply your changes.")
        edited = st.data_editor(
            pd.DataFrame(points, columns=["latitude", "longitude", "altitude"], dtype=float),
            num_rows="dynamic", hide_index=True, use_container_width=True,
            key=f"{prefix}_table_{st.session_state[rev_key]}",
            column_config={
                "latitude": st.column_config.NumberColumn("Latitude", min_value=-85., max_value=85., format="%.7f", required=True),
                "longitude": st.column_config.NumberColumn("Longitude", min_value=-180., max_value=180., format="%.7f", required=True),
                "altitude": st.column_config.NumberColumn("Altitude (m)", min_value=0.1, format="%.2f", required=True),
            },
        )
        if st.button("Apply table edits", key=prefix + "_apply"):
            if edited.isna().any().any():
                st.error("Complete or delete incomplete waypoint rows.")
            else:
                updated = [_point(r.latitude, r.longitude, r.altitude) for r in edited.itertuples()]
                if updated != points:
                    save_points(updated)
        st.caption("Apply edits before saving. The route begins at the first selected waypoint.")
    return points


def flight_map(waypoints, trail=None, live=False, tiles=True):
    """Display route and ACTUAL simulated positions, never future samples."""
    lat = [p["latitude"] for p in waypoints]
    lon = [p["longitude"] for p in waypoints]
    span = max(np.ptp(lat), np.ptp(lon), 0.000035)
    zoom = float(np.clip(math.log2(360 / span) - 1.9, 2, 20))
    fig = go.Figure()
    fig.add_trace(go.Scattermap(
        lat=lat, lon=lon, mode="markers+lines+text",
        name="Planned waypoints", text=[str(i+1) for i in range(len(lat))],
        textposition="top center", marker=dict(size=12, color="#FBBF24"),
        line=dict(width=3, color="#FBBF24"),
    ))
    if trail is not None and len(trail):
        geographic = local_to_geographic(trail, waypoints[0])
        fig.add_trace(go.Scattermap(
            lat=geographic[:, 0], lon=geographic[:, 1],
            mode="lines", line=dict(width=4, color="#33D7B0"),
            name="Actual flight",
        ))
        fig.add_trace(go.Scattermap(
            lat=[geographic[-1, 0]], lon=[geographic[-1, 1]],
            mode="markers+text", marker=dict(size=18, color="#38BDF8"),
            text=["DRONE" if live else "FINAL"], textposition="top right",
            name="Current vehicle" if live else "Final position",
        ))
    fig.update_layout(
        template="plotly_dark", height=405,
        map=dict(style="carto-darkmatter" if tiles else "white-bg",
                 center=dict(lat=float(np.mean(lat)), lon=float(np.mean(lon))), zoom=zoom),
        margin=dict(l=0, r=0, t=5, b=0),
        legend=dict(orientation="h", y=0.01, bgcolor="rgba(12,22,35,.8)"),
        uirevision="flight-map",
    )
    return fig
