import numpy as np

from backend.mission_manager import validate_mission

from simulation.rotorpy_manager import RotorPyManager

from simulation.drone_models import DRONE_MODELS

from simulation.world_builder import TERRAIN_OPTIONS


EARTH_RADIUS = 6371000.0

MAX_SIMULATION_DURATION = 500.0


# ==========================================
# GEOGRAPHIC COORDINATE CONVERSION
# ==========================================

def geographic_to_local(waypoints):

    if len(waypoints) < 2:

        raise ValueError(
            "At least two waypoints required"
        )

    origin_latitude = np.radians(
        float(waypoints[0]["latitude"])
    )

    origin_longitude = np.radians(
        float(waypoints[0]["longitude"])
    )

    local_waypoints = []

    for waypoint in waypoints:

        latitude = np.radians(
            float(waypoint["latitude"])
        )

        longitude = np.radians(
            float(waypoint["longitude"])
        )

        altitude = float(
            waypoint["altitude"]
        )

        longitude_difference = (
            longitude - origin_longitude + np.pi
        ) % (2 * np.pi) - np.pi

        x = (
            EARTH_RADIUS
            * longitude_difference
            * np.cos(origin_latitude)
        )

        y = (
            EARTH_RADIUS
            * (latitude - origin_latitude)
        )

        z = altitude

        local_waypoints.append(
            [x, y, z]
        )

    local_waypoints = np.asarray(
        local_waypoints,
        dtype=float
    )

    if not np.isfinite(
        local_waypoints
    ).all():

        raise ValueError(
            "Invalid local waypoint coordinates"
        )

    return local_waypoints


# ==========================================
# PYTHON MISSION MANAGER
# ==========================================

class PythonMissionManager:

    def __init__(self):

        self.simulator = RotorPyManager()

    def execute(
        self,
        scenario,
        mission,
        wind_speed=0.0,
        mission_speed=0.5,
        model_id="crazyflie",
        terrain="open_field",
        on_frame=None,
        sim_rate=50,
        weather="clear",
        lighting="day"
    ):

        # ==================================
        # SCENARIO AND MISSION VALIDATION
        # ==================================

        if not isinstance(scenario, dict):

            raise ValueError(
                "Invalid scenario configuration"
            )

        if not isinstance(mission, dict):

            raise ValueError(
                "Invalid mission configuration"
            )

        if "waypoints" not in mission:

            raise ValueError(
                "Mission does not contain waypoints"
            )

        errors = validate_mission(
            scenario,
            mission["waypoints"]
        )

        if errors:

            raise ValueError(
                "; ".join(errors)
            )

        # ==================================
        # DRONE CONFIGURATION VALIDATION
        # ==================================

        drone_type = scenario.get(
            "drone_model",
            "quadcopter"
        )

        if drone_type != "quadcopter":

            raise ValueError(
                "The current RotorPy backend supports "
                "quadcopter scenarios only"
            )

        if model_id not in DRONE_MODELS:

            raise ValueError(
                f"Unsupported physics model: {model_id}"
            )

        # ==================================
        # TERRAIN VALIDATION
        # ==================================

        if terrain not in TERRAIN_OPTIONS:

            raise ValueError(
                f"Unsupported terrain: {terrain}"
            )

        # ==================================
        # SIMULATION PARAMETER VALIDATION
        # ==================================

        wind_speed = float(wind_speed)

        mission_speed = float(mission_speed)

        if (
            not np.isfinite(wind_speed)
            or wind_speed < 0
            or wind_speed > 15.0
        ):

            raise ValueError(
                "Wind speed must be between "
                "0 and 15 m/s"
            )

        if (
            not np.isfinite(mission_speed)
            or mission_speed <= 0
            or mission_speed > 2.0
        ):

            raise ValueError(
                "Mission speed must be greater "
                "than 0 and at most 2 m/s"
            )

        # ==================================
        # CONVERT GEOGRAPHIC WAYPOINTS
        # ==================================

        local_waypoints = geographic_to_local(
            mission["waypoints"]
        )

        distances = np.linalg.norm(
            np.diff(
                local_waypoints,
                axis=0
            ),
            axis=1
        )

        if np.any(distances <= 0.1):

            raise ValueError(
                "Consecutive waypoints must be "
                "more than 0.1 metres apart"
            )

        mission_distance = float(
            np.sum(distances)
        )

        estimated_duration = (
            mission_distance / mission_speed
        ) + 2.0

        # ==================================
        # PROTOTYPE SIMULATION TIME LIMIT
        # ==================================

        if (
            estimated_duration
            > MAX_SIMULATION_DURATION
        ):

            raise ValueError(
                f"Estimated simulation duration is "
                f"{estimated_duration:.1f} seconds. "
                f"The prototype limit is "
                f"{MAX_SIMULATION_DURATION:.0f} seconds. "
                "Please use a smaller mission "
                "or increase mission speed."
            )

        # ==================================
        # EXECUTE ROTORPY SIMULATION
        # ==================================

        result = self.simulator.run_mission(
            waypoints=local_waypoints,
            wind_speed=wind_speed,
            mission_speed=mission_speed,
            sim_rate=sim_rate,
            tolerance=0.5,
            model_id=model_id,
            terrain=terrain,
            on_frame=on_frame,
            weather=weather,
            lighting=lighting
        )

        # ==================================
        # ADD MISSION METADATA
        # ==================================

        result.update({

            "scenario_name": scenario.get(
                "name",
                "Unknown Scenario"
            ),

            "mission_name": mission.get(
                "name",
                "Unknown Mission"
            ),

            "scenario_id": mission.get(
                "scenario_id"
            ),

            "mission_id": mission.get("id"),

            "drone_type": drone_type,

            "wind_speed": wind_speed,

            "mission_speed": mission_speed,

            "waypoints": local_waypoints,

            "geographic_waypoints": (
                mission["waypoints"]
            ),

            "planned_distance": mission_distance,

            "sim_rate": sim_rate,
            "mission_profile": scenario.get("mission_profile", "waypoint"),

            "estimated_duration": float(
                estimated_duration
            ),

            "simulation_backend": "RotorPy"
        })

        return result
