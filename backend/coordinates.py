"""Inverse of AeroTwin's local east/north tangent-plane coordinates."""
import math
import numpy as np

EARTH_RADIUS = 6371000.0


def local_to_geographic(points, origin):
    """Return latitude/longitude pairs from local metre positions."""
    points = np.asarray(points, dtype=float)
    if points.ndim != 2 or points.shape[1] < 2 or not np.isfinite(points).all():
        raise ValueError("Expected finite local positions")
    lat, lon = float(origin["latitude"]), float(origin["longitude"])
    scale = math.cos(math.radians(lat))
    if not math.isfinite(scale) or abs(scale) < 1e-6:
        raise ValueError("Unsupported polar coordinates")
    latitude = lat + np.degrees(points[:, 1] / EARTH_RADIUS)
    longitude = (lon + np.degrees(points[:, 0] / (EARTH_RADIUS * scale)) + 180) % 360 - 180
    return np.column_stack((latitude, longitude))
