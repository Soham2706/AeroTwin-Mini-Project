
import math

from config.settings import get_drone_model
from backend.validation import validate_scenario
from database.repositories import save_mission


def calculate_distance(point1, point2):

    earth_radius = 6371000

    lat1 = math.radians(point1["latitude"])
    lat2 = math.radians(point2["latitude"])

    delta_lat = lat2 - lat1

    delta_lon = math.radians(
        point2["longitude"] - point1["longitude"]
    )

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(delta_lon / 2) ** 2
    )

    a = max(0, min(1, a))

    horizontal_distance = (
        2 * earth_radius * math.asin(math.sqrt(a))
    )

    altitude_difference = (
        point2["altitude"] - point1["altitude"]
    )

    return math.hypot(
        horizontal_distance,
        altitude_difference
    )


def calculate_mission_distance(waypoints):

    return sum(
        calculate_distance(
            waypoints[i - 1],
            waypoints[i]
        )
        for i in range(1, len(waypoints))
    )


def validate_mission(scenario, waypoints):

    errors = validate_scenario(scenario)

    if len(waypoints) < 2:
        errors.append(
            "At least two waypoints are required"
        )

    drone = get_drone_model(
        scenario.get("drone_model", "quadcopter")
    )

    if drone is None:
        return errors

    for index, waypoint in enumerate(waypoints, 1):

        latitude = waypoint.get("latitude")
        longitude = waypoint.get("longitude")
        altitude = waypoint.get("altitude")

        values = [latitude, longitude, altitude]

        if not all(
            isinstance(v, (int, float))
            and not isinstance(v, bool)
            and math.isfinite(v)
            for v in values
        ):
            errors.append(
                f"Waypoint {index}: Invalid numeric values"
            )
            continue

        if not -90 <= latitude <= 90:
            errors.append(
                f"Waypoint {index}: Invalid latitude"
            )

        if not -180 <= longitude <= 180:
            errors.append(
                f"Waypoint {index}: Invalid longitude"
            )

        if not 0 < altitude <= drone["max_altitude"]:
            errors.append(
                f"Waypoint {index}: Invalid altitude"
            )

    return errors


def estimate_mission(scenario, waypoints):

    errors = validate_mission(scenario, waypoints)

    if errors:
        raise ValueError("; ".join(errors))

    distance = calculate_mission_distance(waypoints)

    speed = scenario["speed"]

    duration_seconds = distance / speed

    drone = get_drone_model(
        scenario.get("drone_model", "quadcopter")
    )

    endurance_seconds = (
        drone["flight_time_minutes"] * 60
    )

    battery_usage = (
        duration_seconds / endurance_seconds
    ) * 100

    return {
        "waypoint_count": len(waypoints),
        "distance_m": round(distance, 2),
        "duration_seconds": round(duration_seconds, 2),
        "duration_minutes": round(
            duration_seconds / 60, 2
        ),
        "estimated_battery_usage": round(
            battery_usage, 2
        ),
        "within_endurance": battery_usage <= 80
    }


def create_mission(
    scenario_id,
    scenario,
    name,
    waypoints,
    db_path=None
):

    if not isinstance(name, str) or not name.strip():
        raise ValueError("Mission name is required")

    estimate = estimate_mission(
        scenario,
        waypoints
    )

    if not estimate["within_endurance"]:
        raise ValueError(
            "Mission exceeds estimated endurance limit"
        )

    mission_id = save_mission(
        scenario_id,
        name.strip(),
        waypoints,
        db_path
    )

    return mission_id
