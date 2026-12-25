"""Render live RotorPy snapshots on the Streamlit script thread."""
import time
from collections import deque

import numpy as np
import plotly.graph_objects as go
import streamlit as st
from scipy.spatial.transform import Rotation

from frontend.flight_animation import generate_drone_geometry, create_drone_traces
from frontend.mission_map import flight_map


class LiveFlightConsole:
    def __init__(self, waypoints, local, model_id, obstacles, terrain_renderer, tiles=True):
        self.waypoints = waypoints
        self.local = local
        self.model_id = model_id
        self.obstacles = obstacles
        self.terrain_renderer = terrain_renderer
        self.tiles = tiles
        self.trail = deque(maxlen=600)
        self.sequence = 0
        self.started = time.monotonic()
        self.failed = False
        self.token = str(time.time_ns())
        st.markdown("### Live mission operations")
        self.status = st.empty()
        self.status.info("Initializing physics engine...")
        self.progress = st.progress(0.0)
        self.metrics = st.empty()
        a, b = st.columns(2)
        with a:
            st.markdown("#### Geographic tracking")
            self.map = st.empty()
        with b:
            st.markdown("#### Live 3D flight")
            self.scene = st.empty()
        self.notice = st.empty()

    def __call__(self, snapshot):
        if self.failed:
            return
        try:
            self._render(snapshot)
        except Exception as exc:
            self.failed = True
            self.notice.warning(f"Live display stopped: {exc}. Physics calculation continues.")

    def _render(self, frame):
        position = frame["position"]
        self.trail.append(position.copy())
        trail = np.asarray(self.trail)
        self.sequence += 1
        t = frame["timestamp"]
        elapsed = time.monotonic() - self.started
        self.status.info(f"SIMULATING • {t:.2f} s / {frame['planned_duration']:.2f} s simulated • {elapsed:.0f} s wall time")
        self.progress.progress(min(1., max(0., t / frame["planned_duration"])))
        attitude = Rotation.from_quat(frame["quaternion"]).as_euler("xyz", degrees=True)
        with self.metrics.container():
            a, b, c, d = st.columns(4)
            a.metric("Altitude", f"{position[2]:.2f} m")
            b.metric("Velocity", f"{np.linalg.norm(frame['velocity']):.2f} m/s")
            c.metric("Tracking error", f"{frame['tracking_error']:.3f} m")
            d.metric("Estimated battery", f"{frame['estimated_battery']:.1f}%"
                     if frame["estimated_battery"] is not None else "N/A")
            st.caption(f"Roll {attitude[0]:.1f}°  •  Pitch {attitude[1]:.1f}°  •  Yaw {attitude[2]:.1f}°")
        self.map.plotly_chart(
            flight_map(self.waypoints, trail, live=True, tiles=self.tiles),
            use_container_width=True, key=f"live_map_{self.token}_{self.sequence}",
        )

        fig = go.Figure()
        self.terrain_renderer(fig, self.obstacles)
        fig.add_trace(go.Scatter3d(
            x=self.local[:,0], y=self.local[:,1], z=self.local[:,2],
            mode="lines+markers", line=dict(color="#FBBF24", dash="dash"),
            marker=dict(size=4, color="#FBBF24"), name="Planned",
        ))
        fig.add_trace(go.Scatter3d(
            x=trail[:,0], y=trail[:,1], z=trail[:,2], mode="lines",
            line=dict(color="#33D7B0", width=6), name="Actual",
        ))
        geometry = generate_drone_geometry(position, attitude, self.model_id)
        for trace in create_drone_traces(geometry):
            fig.add_trace(trace)
        fig.update_layout(
            template="plotly_dark", height=405, margin=dict(l=0,r=0,t=5,b=0),
            scene=dict(xaxis_title="East (m)", yaxis_title="North (m)", zaxis_title="Altitude (m)", aspectmode="data"),
            uirevision="live-local", showlegend=False,
        )
        self.scene.plotly_chart(fig, use_container_width=True,
                                key=f"live_scene_{self.token}_{self.sequence}")

    def finish(self, result):
        message = f"Physics finished • {result['exit_status']} • {result['completion_rate']:.1f}% waypoints reached"
        if result["completed"]:
            self.status.success(message)
        else:
            self.status.warning(message)
