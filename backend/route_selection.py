"""Route-editor events and explicit mission handoff, independent of Streamlit."""
import math


def point(latitude, longitude, altitude):
    lat, lon, alt = map(float, (latitude, longitude, altitude))
    if not all(map(math.isfinite, (lat, lon, alt))) or not (-85 <= lat <= 85 and -180 <= lon <= 180 and alt > 0):
        raise ValueError("Enter valid latitude, longitude and positive altitude.")
    return {"latitude": lat, "longitude": lon, "altitude": alt}


def apply_clicks(points, seen, event):
    """Apply every newly received browser click in order, exactly once."""
    updated, acknowledged = list(points), set(seen)
    for click in (event or {}).get("clicks", []):
        click_id = click.get("id")
        if not isinstance(click_id, str) or click_id in acknowledged:
            continue
        acknowledged.add(click_id)
        try:
            candidate = point(click["latitude"], click["longitude"], click["altitude"])
        except (KeyError, TypeError, ValueError):
            continue
        if not updated or candidate != updated[-1]:
            updated.append(candidate)
    return updated, acknowledged


def open_mission(state, mission_id):
    """Select a specific route, retiring an old job only when it is safe."""
    state["preferred_mission"] = mission_id
    state["mission_selection_epoch"] = state.get("mission_selection_epoch", 0) + 1
    job = state.get("flight_job")
    if job is not None and job.snapshot()["state"] not in ("running", "saving"):
        state.pop("flight_job", None)
    state["workspace_page"] = "Fly"


def retire_previous_job(state):
    """After an active job ends, honour a different explicitly queued mission."""
    job = state.get("flight_job")
    desired = state.get("preferred_mission")
    if job is not None and desired is not None and desired != job.mission.get("id"):
        if job.snapshot()["state"] in ("finished", "error", "ready"):
            state.pop("flight_job", None)
            return None
    return job
