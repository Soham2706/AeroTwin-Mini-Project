"""One persistent browser view per flight, driven by a non-UI worker."""
from pathlib import Path
import numpy as np
import streamlit as st
from streamlit.components.v1 import declare_component
from backend.coordinates import local_to_geographic
from backend.python_mission_manager import geographic_to_local
from simulation.world_builder import build_world

_widget = declare_component("aerotwin_live_widget", path=str(Path(__file__).with_name("live_widget")))


def make_payload(job, snapshot, tiles=True):
    mission = job.mission
    route = geographic_to_local(mission["waypoints"])
    trail = np.asarray(snapshot["trail"], dtype=float).reshape(-1, 3)
    current = snapshot["latest"]
    origin = mission["waypoints"][0]
    _, obstacles = build_world(route, job.options["terrain"])
    return {
        "route_key": str(id(job)),
        "geo_route": [[p["latitude"], p["longitude"]] for p in mission["waypoints"]],
        "geo_trail": local_to_geographic(trail, origin).tolist() if len(trail) else [],
        "geo_position": local_to_geographic([current["position"]], origin)[0].tolist() if current else None,
        "local_route": route.tolist(), "local_trail": trail.tolist(),
        "position": current["position"].tolist() if current else None,
        "quaternion": current["quaternion"].tolist() if current else None,
        "timestamp": current["timestamp"] if current else 0.,
        "obstacles": obstacles,
        "tiles": tiles,
        "lighting": job.options.get("lighting","day"),
    }


def render_monitor(job, tiles=True):
    origin = job.mission["waypoints"][0]
    st.caption(f"Mission #{job.mission.get('id', '—')} · Start coordinate: {origin['latitude']:.7f}, {origin['longitude']:.7f}")
    initial = job.snapshot()
    polling = initial["state"] in ("running", "saving")

    @st.fragment(run_every=0.75 if polling else None)
    def monitor():
        state = job.snapshot()
        latest = state["latest"]
        status = state["state"]
        if status == "error":
            st.error(f"Simulation could not finish: {state['error']}")
        elif status == "finished":
            result = state["result"]
            if result["completed"]:
                st.success(f"Mission completed • {result['completion_rate']:.0f}% of waypoints reached")
            else:
                st.warning(f"Flight ended • {result['exit_status']} • {result['completion_rate']:.0f}% reached")
        elif status == "saving":
            st.info("Flight ended. Saving your results…")
        else:
            st.info("Flight in progress · simulated aircraft · you may open another menu while it runs.")
        if latest:
            fraction = min(1., max(0., latest["timestamp"] / latest["planned_duration"]))
            # No fake progress for an early collision.
            st.progress(fraction, text=f"{latest['timestamp']:.1f} / {latest['planned_duration']:.1f} simulated seconds")
            a, b, c, d = st.columns(4)
            a.metric("Height", f"{latest['position'][2]:.2f} m")
            b.metric("Speed", f"{np.linalg.norm(latest['velocity']):.2f} m/s")
            c.metric("Off course", f"{latest['tracking_error']:.3f} m")
            battery = latest["estimated_battery"]
            d.metric("Battery (estimate)", f"{battery:.1f}%" if battery is not None else "—")
        else:
            st.progress(0., text="Waiting for the first simulated position")
        st.caption(f"Processing time: {state['elapsed']:.0f} s")
        _widget(payload=make_payload(job, state, tiles), key=f"stable_live_{id(job)}", default=None)
        if polling and status in ("finished", "error"):
            st.rerun()

    monitor()
