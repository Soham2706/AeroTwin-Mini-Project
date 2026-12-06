import numpy as np

from backend.mission_manager import calculate_mission_distance


def analyze_flight(records, target_altitude=10.0, tolerance=0.5):

    if len(records) < 2:
        raise ValueError("At least two telemetry records required")

    if not np.isfinite(target_altitude) or target_altitude <= 0:
        raise ValueError("Invalid target altitude")

    if not np.isfinite(tolerance) or tolerance <= 0:
        raise ValueError("Invalid altitude tolerance")

    timestamps = np.array(
        [r["timestamp"] for r in records],
        dtype=float
    )

    altitudes = np.array(
        [r["altitude"] for r in records],
        dtype=float
    )

    batteries = np.array(
        [r["battery"] for r in records],
        dtype=float
    )

    if not all(
        np.all(np.isfinite(values))
        for values in (timestamps, altitudes, batteries)
    ):
        raise ValueError("Invalid telemetry values")

    intervals = np.diff(timestamps)

    if np.any(intervals <= 0):
        raise ValueError("Telemetry timestamps must increase")

    duration = float(timestamps[-1] - timestamps[0])

    target_mask = (
        np.abs(altitudes - target_altitude) <= tolerance
    )

    target_samples = altitudes[target_mask]

    positions = [
        {
            "latitude": r["latitude"],
            "longitude": r["longitude"],
            "altitude": r["altitude"]
        }
        for r in records
    ]

    results = {
        "sample_count": len(records),
        "duration_seconds": duration,
        "sampling_rate_hz": (len(records) - 1) / duration,
        "average_altitude": float(np.mean(altitudes)),
        "minimum_altitude": float(np.min(altitudes)),
        "maximum_altitude": float(np.max(altitudes)),
        "altitude_stability": float(np.std(altitudes)),
        "path_length": calculate_mission_distance(positions),
        "initial_battery": float(batteries[0]),
        "final_battery": float(batteries[-1]),
        "battery_consumption": float(
            batteries[0] - batteries[-1]
        ),
        "target_altitude": target_altitude,
        "target_reached": bool(np.any(target_mask)),
        "target_band_samples": int(len(target_samples)),
        "minimum_sample_interval": float(np.min(intervals)),
        "maximum_sample_interval": float(np.max(intervals))
    }

    if len(target_samples):
        results.update({
            "target_band_mean": float(np.mean(target_samples)),
            "target_band_deviation": float(np.std(target_samples)),
            "mean_absolute_altitude_error": float(
                np.mean(np.abs(target_samples - target_altitude))
            ),
            "maximum_target_band_error": float(
                np.max(np.abs(target_samples - target_altitude))
            )
        })
    else:
        results.update({
            "target_band_mean": None,
            "target_band_deviation": None,
            "mean_absolute_altitude_error": None,
            "maximum_target_band_error": None
        })

    return results
