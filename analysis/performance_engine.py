import numpy as np

def mission_completion_rate(
    completed_waypoints,
    total_waypoints
):

    if total_waypoints == 0:
        return 0

    return (
        completed_waypoints / total_waypoints
    ) * 100

def calculate_average_altitude(altitudes):

    if len(altitudes) == 0:
        return 0

    return float(np.mean(altitudes))

def calculate_altitude_stability(altitudes):

    if len(altitudes) < 2:
        return 0

    return float(np.std(altitudes))

def calculate_path_length(positions):

    if len(positions) < 2:
        return 0

    distances = []

    for i in range(1, len(positions)):

        p1 = np.array(positions[i - 1])
        p2 = np.array(positions[i])

        distances.append(np.linalg.norm(p2 - p1))

    return float(sum(distances))