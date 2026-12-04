
import math

from config.settings import (
    get_drone_models,
    get_environments,
    DEFAULT_DRONE,
    DEFAULT_ENVIRONMENT
)


def is_positive_number(value):

    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and value > 0
    )


def validate_scenario(data):

    errors = []

    name = data.get("name")
    altitude = data.get("altitude", 0)
    speed = data.get("speed", 0)

    drone_id = data.get("drone_model", DEFAULT_DRONE)

    environment_id = data.get(
        "environment",
        DEFAULT_ENVIRONMENT
    )

    drones = get_drone_models()
    environments = get_environments()

    if not isinstance(name, str) or not name.strip():
        errors.append("Scenario name is required")

    if not is_positive_number(altitude):
        errors.append("Altitude must be positive")

    if not is_positive_number(speed):
        errors.append("Speed must be positive")

    if drone_id not in drones:

        errors.append("Invalid drone model")

    else:

        drone = drones[drone_id]

        if is_positive_number(altitude):
            if altitude > drone["max_altitude"]:
                errors.append(
                    "Altitude exceeds drone limit"
                )

        if is_positive_number(speed):
            if speed > drone["max_speed"]:
                errors.append(
                    "Speed exceeds drone limit"
                )

    if environment_id not in environments:
        errors.append("Invalid environment")

    return errors
