import numpy as np
import pandas as pd

from rotorpy.environments import Environment
from rotorpy.vehicles.multirotor import Multirotor
from rotorpy.controllers.quadrotor_control import SE3Control
from simulation.live_stream import LiveStatePublisher
from simulation.weather import WeatherWind, WEATHER, LIGHTING
from rotorpy.wind.default_winds import ConstantWind

from simulation.drone_models import get_physics_model
from simulation.world_builder import build_world


# ==========================================
# WAYPOINT TRAJECTORY GENERATOR
# ==========================================

class WaypointTrajectory:

    def __init__(self, points, speed=0.5):

        self.points = np.asarray(points, dtype=float)

        distances = np.linalg.norm(
            np.diff(self.points, axis=0),
            axis=1
        )

        self.durations = distances / speed

        self.t_keyframes = np.concatenate(
            ([0.0], np.cumsum(self.durations))
        )

    def update(self, t):

        if t >= self.t_keyframes[-1]:

            return {
                "x": self.points[-1].copy(),
                "x_dot": np.zeros(3),
                "x_ddot": np.zeros(3),
                "x_dddot": np.zeros(3),
                "x_ddddot": np.zeros(3),
                "yaw": 0.0,
                "yaw_dot": 0.0,
                "yaw_ddot": 0.0
            }

        t = max(0.0, t)

        i = np.searchsorted(
            self.t_keyframes,
            t,
            side="right"
        ) - 1

        T = self.durations[i]

        s = np.clip(
            (t - self.t_keyframes[i]) / T,
            0.0,
            1.0
        )

        delta = (
            self.points[i + 1] - self.points[i]
        )

        p = (
            35*s**4
            - 84*s**5
            + 70*s**6
            - 20*s**7
        )

        v = (
            140*s**3
            - 420*s**4
            + 420*s**5
            - 140*s**6
        )

        a = (
            420*s**2
            - 1680*s**3
            + 2100*s**4
            - 840*s**5
        )

        j = (
            840*s
            - 5040*s**2
            + 8400*s**3
            - 4200*s**4
        )

        snap = (
            840
            - 10080*s
            + 25200*s**2
            - 16800*s**3
        )

        return {
            "x": self.points[i] + delta * p,
            "x_dot": delta * v / T,
            "x_ddot": delta * a / T**2,
            "x_dddot": delta * j / T**3,
            "x_ddddot": delta * snap / T**4,
            "yaw": 0.0,
            "yaw_dot": 0.0,
            "yaw_ddot": 0.0
        }


# ==========================================
# ROTORPY SIMULATION MANAGER
# ==========================================

class RotorPyManager:

    def run_mission(
        self,
        waypoints,
        wind_speed=0.0,
        mission_speed=0.5,
        sim_rate=100,
        tolerance=0.5,
        model_id="crazyflie",
        terrain="open_field",
        on_frame=None,
        weather="clear",
        lighting="day"
    ):

        # ==================================
        # INPUT VALIDATION
        # ==================================

        waypoints = np.asarray(
            waypoints,
            dtype=float
        )

        if (
            waypoints.ndim != 2
            or waypoints.shape[1] != 3
            or len(waypoints) < 2
            or not np.isfinite(waypoints).all()
        ):
            raise ValueError(
                "At least two valid 3D waypoints required"
            )

        if np.any(waypoints[:, 2] <= 0):
            raise ValueError(
                "Waypoint altitudes must be positive"
            )

        distances = np.linalg.norm(
            np.diff(waypoints, axis=0),
            axis=1
        )

        if np.any(distances <= 0.1):
            raise ValueError(
                "Consecutive waypoints are too close"
            )

        mission_speed = float(mission_speed)
        wind_speed = float(wind_speed)
        tolerance = float(tolerance)

        if (
            not np.isfinite(mission_speed)
            or mission_speed <= 0
        ):
            raise ValueError(
                "Mission speed must be positive"
            )

        if (
            not np.isfinite(wind_speed)
            or wind_speed < 0
        ):
            raise ValueError(
                "Invalid wind speed"
            )

        if (
            isinstance(sim_rate, bool)
            or not isinstance(sim_rate, (int, np.integer))
            or sim_rate <= 0
        ):
            raise ValueError(
                "Simulation rate must be a positive integer"
            )

        if (
            not np.isfinite(tolerance)
            or tolerance <= 0
        ):
            raise ValueError(
                "Tolerance must be positive"
            )

        # ==================================
        # DRONE PHYSICS CONFIGURATION
        # ==================================

        model = get_physics_model(model_id)

        quad_params = model["parameters"]

        hover_speed = np.sqrt(
            quad_params["mass"] * 9.81
            / (
                quad_params["num_rotors"]
                * quad_params["k_eta"]
            )
        )

        initial_state = {
            "x": waypoints[0].copy(),
            "v": np.zeros(3),
            "q": np.array(
                [0.0, 0.0, 0.0, 1.0]
            ),
            "w": np.zeros(3),
            "wind": np.zeros(3),
            "rotor_speeds": np.full(
                quad_params["num_rotors"],
                hover_speed
            )
        }

        vehicle = Multirotor(
            quad_params,
            initial_state=initial_state
        )

        controller = SE3Control(
            quad_params
        )

        # ==================================
        # TRAJECTORY GENERATION
        # ==================================

        trajectory = WaypointTrajectory(
            points=waypoints,
            speed=mission_speed
        )

        # ==================================
        # ENVIRONMENT CONFIGURATION
        # ==================================

        if weather not in WEATHER or lighting not in LIGHTING:
            raise ValueError("Unsupported weather or lighting")
        wind = ConstantWind(wx=wind_speed, wy=0., wz=0.) if weather == "clear" else WeatherWind(wind_speed, weather)

        world, obstacles = build_world(
            waypoints,
            terrain=terrain
        )

        environment = Environment(
            vehicle=vehicle,
            controller=controller,
            trajectory=trajectory,
            wind_profile=wind,
            world=world,
            sim_rate=sim_rate
        )

        duration = float(
            trajectory.t_keyframes[-1] + 2.0
        )

        # ==================================
        # EXECUTE SIMULATION
        # ==================================

        print("\nStarting AeroTwin simulation...")
        print("Drone model:", model["name"])
        print("Terrain:", terrain)
        print("Mission duration:", duration, "seconds")
        print("Wind speed:", wind_speed, "m/s")

        publisher = None
        if on_frame is not None:
            publisher = LiveStatePublisher(on_frame, duration, hover_speed=hover_speed)
            original_update = controller.update

            def live_update(t, state, flat_output):
                control = original_update(t, state, flat_output)
                publisher.publish(t, state, flat_output)
                return control

            controller.update = live_update

        result = environment.run(
            t_final=duration,
            terminate=False,
            plot=False,
            animate_bool=False,
            verbose=True
        )

        if publisher is not None and len(result["time"]):
            final_state = {
                key: result["state"][key][-1]
                for key in ("x", "v", "q", "rotor_speeds")
            }
            publisher.publish(
                result["time"][-1], final_state,
                {"x": result["flat"]["x"][-1]}, force=True
            )

        # ==================================
        # TELEMETRY EXTRACTION
        # ==================================

        timestamps = np.asarray(
            result["time"]
        )

        position = np.asarray(
            result["state"]["x"]
        )

        velocity = np.asarray(
            result["state"]["v"]
        )

        reference = np.asarray(
            result["flat"]["x"]
        )

        if len(timestamps) == 0:
            raise RuntimeError(
                "Simulation returned no telemetry"
            )

        error = np.linalg.norm(
            position - reference,
            axis=1
        )

        telemetry = pd.DataFrame({
            "timestamp": timestamps,

            "x": position[:, 0],
            "y": position[:, 1],
            "altitude": position[:, 2],

            "vx": velocity[:, 0],
            "vy": velocity[:, 1],
            "vz": velocity[:, 2],

            "speed": np.linalg.norm(
                velocity,
                axis=1
            ),

            "target_x": reference[:, 0],
            "target_y": reference[:, 1],
            "target_z": reference[:, 2],

            "tracking_error": error
        })

        if not np.isfinite(
            telemetry.to_numpy()
        ).all():

            raise RuntimeError(
                "Non-finite simulation results"
            )

        # ==================================
        # PERFORMANCE METRICS
        # ==================================

        final_error = float(
            np.linalg.norm(
                position[-1] - waypoints[-1]
            )
        )

        rmse = float(
            np.sqrt(
                np.mean(error ** 2)
            )
        )

        path_length = float(
            np.sum(
                np.linalg.norm(
                    np.diff(position, axis=0),
                    axis=1
                )
            )
        )

        # ==================================
        # WAYPOINT COMPLETION ANALYSIS
        # ==================================

        waypoint_errors = []

        reached_waypoints = 0

        for index, target_time in enumerate(
            trajectory.t_keyframes
        ):

            if target_time > timestamps[-1] + 1e-8:

                waypoint_errors.append(None)

                continue

            sample_index = int(
                np.argmin(
                    np.abs(
                        timestamps - target_time
                    )
                )
            )

            waypoint_error = float(
                np.linalg.norm(
                    position[sample_index]
                    - waypoints[index]
                )
            )

            waypoint_errors.append(
                waypoint_error
            )

            if waypoint_error <= tolerance:

                reached_waypoints += 1

        total_waypoints = len(waypoints)

        completion_rate = (
            reached_waypoints
            / total_waypoints
        ) * 100.0

        # ==================================
        # EXIT STATUS AND MISSION COMPLETION
        # ==================================

        exit_result = result.get("exit")

        exit_status = getattr(
            exit_result,
            "name",
            str(exit_result)
        )

        normal_exit = exit_status in (
            "TIMEOUT",
            "COMPLETE"
        )

        completed = (
            normal_exit
            and timestamps[-1]
            >= duration - 2 / sim_rate
            and final_error <= tolerance
            and reached_waypoints == total_waypoints
        )

        # ==================================
        # RETURN STRUCTURED RESULTS
        # ==================================

        return {

            "telemetry": telemetry,

            "raw_results": result,

            "completed": bool(completed),

            "duration": float(
                timestamps[-1]
            ),

            "final_error": final_error,

            "rmse": rmse,

            "path_length": path_length,

            "waypoint_errors": waypoint_errors,

            "reached_waypoints": reached_waypoints,

            "total_waypoints": total_waypoints,

            "completion_rate": float(
                completion_rate
            ),

            "physics_model": model["name"],

            "model_id": model_id,

            "terrain": terrain,
            "weather": weather,
            "lighting": lighting,

            "obstacles": obstacles,

            "hover_speed": float(hover_speed),

            "exit_status": exit_status,

            "wind_speed": wind_speed,

            "mission_speed": mission_speed
        }


# ==========================================
# STANDALONE SIMULATION TEST
# ==========================================

if __name__ == "__main__":

    waypoints = [
        [0, 0, 1],
        [2, 0, 1],
        [2, 2, 1],
        [0, 2, 1],
        [0, 0, 1]
    ]

    simulator = RotorPyManager()

    result = simulator.run_mission(
        waypoints=waypoints,
        wind_speed=0.0,
        mission_speed=0.5,
        model_id="crazyflie",
        terrain="open_field"
    )

    print("\n" + "=" * 50)
    print("AEROTWIN SIMULATION RESULTS")
    print("=" * 50)

    print("Drone model:", result["physics_model"])
    print("Terrain:", result["terrain"])
    print("Exit status:", result["exit_status"])
    print("Mission completed:", result["completed"])
    print("Duration:", result["duration"])

    print(
        "Telemetry samples:",
        len(result["telemetry"])
    )

    print(
        "Final position error:",
        result["final_error"],
        "m"
    )

    print(
        "Tracking RMSE:",
        result["rmse"],
        "m"
    )

    print(
        "Flight path length:",
        result["path_length"],
        "m"
    )

    print(
        "Waypoints reached:",
        result["reached_waypoints"],
        "/",
        result["total_waypoints"]
    )

    print(
        "Mission completion:",
        result["completion_rate"],
        "%"
    )

    print("\nLAST FIVE TELEMETRY RECORDS")

    print(
        result["telemetry"].tail()
    )

    print("=" * 50)
