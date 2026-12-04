
from backend.mission_manager import calculate_distance


def calculate_waypoint_error(planned, actual):

    return calculate_distance(planned, actual)


def calculate_average_waypoint_error(
    planned_waypoints,
    actual_waypoints
):

    if len(planned_waypoints) != len(actual_waypoints):
        raise ValueError(
            "Waypoint counts must match"
        )

    if not planned_waypoints:
        return 0.0

    errors = [
        calculate_waypoint_error(planned, actual)
        for planned, actual in zip(
            planned_waypoints,
            actual_waypoints
        )
    ]

    return round(sum(errors) / len(errors), 2)
