from pathlib import Path
import math
import yaml

DEFAULT_THRESHOLDS = {
    "altitude_deviation": 3.0,
    "battery_low": 20.0,
    "battery_critical": 10.0,
    "high_altitude": 100.0,
    "telemetry_gap": 2.0,
}

CONFIG_PATH = (
    Path(__file__).resolve().parents[1]
    / "config"
    / "anomaly_thresholds.yaml"
)

def load_thresholds(path=None):
    path = Path(path) if path else CONFIG_PATH
    thresholds = DEFAULT_THRESHOLDS.copy()

    if path.exists():
        with path.open(encoding="utf-8") as file:
            custom = yaml.safe_load(file) or {}

        if not isinstance(custom, dict):
            raise ValueError("Invalid threshold configuration")

        for key, value in custom.items():
            if key not in thresholds:
                raise ValueError(f"Unknown threshold: {key}")

            value = float(value)

            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"Invalid threshold: {key}")

            thresholds[key] = value

    if not (
        0 < thresholds["battery_critical"]
        < thresholds["battery_low"] <= 100
    ):
        raise ValueError("Invalid battery thresholds")

    return thresholds
