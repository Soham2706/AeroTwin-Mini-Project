
import json
import math

import numpy as np
from contextlib import closing

from scipy.spatial.transform import Rotation
from backend.coordinates import local_to_geographic
from simulation.drone_models import get_physics_model

from database.db import get_connection
from database.schema import initialize_database
from analysis.flight_analyzer import analyze_flight


EARTH_RADIUS = 6371000.0


def prepare_telemetry(result, mission):

    df = result["telemetry"].copy()

    raw = result["raw_results"]

    # Convert local coordinates to geographic coordinates
    geographic = local_to_geographic(
        df[["x", "y", "altitude"]].to_numpy(),
        mission["waypoints"][0]
    )
    df["latitude"] = geographic[:, 0]
    df["longitude"] = geographic[:, 1]

    # Convert quaternion to Euler angles
    quaternion = raw["state"]["q"]

    euler = Rotation.from_quat(
        quaternion
    ).as_euler(
        "xyz",
        degrees=True
    )

    df["roll"] = euler[:, 0]
    df["pitch"] = euler[:, 1]
    df["yaw"] = euler[:, 2]

    # Store angular velocity
    angular_velocity = raw["state"]["w"]

    df["angular_velocity_x"] = angular_velocity[:, 0]
    df["angular_velocity_y"] = angular_velocity[:, 1]
    df["angular_velocity_z"] = angular_velocity[:, 2]

    # Store simulated rotor speeds
    rotor_speeds = np.asarray(
        raw["state"]["rotor_speeds"]
    )

    for i in range(rotor_speeds.shape[1]):

        df[f"motor_{i + 1}_rad_s"] = (
            rotor_speeds[:, i]
        )

    # Store commanded motor speeds if available
    commands = raw["control"].get("cmd_motor_speeds")

    if commands is not None:

        commands = np.asarray(commands)

        for i in range(commands.shape[1]):

            df[f"motor_{i + 1}_command"] = (
                commands[:, i]
            )

    # Approximate battery model based on rotor load
    # Assumed hover endurance: 420 seconds
    # This is not calibrated electrical measurement.

    hover_endurance_seconds = 420.0

    if "hover_speed" in result:
        hover_speed = float(result["hover_speed"])
    else:
        params = get_physics_model(
            result.get("model_id", "crazyflie")
        )["parameters"]
        hover_speed = np.sqrt(
            params["mass"] * 9.81 / (params["num_rotors"] * params["k_eta"])
        )

    normalized_power = np.mean(
        (np.abs(rotor_speeds) / hover_speed) ** 3,
        axis=1
    )

    timestamps = df["timestamp"].to_numpy()

    dt = np.diff(timestamps)

    energy_intervals = (
        0.5
        * (normalized_power[1:] + normalized_power[:-1])
        * dt
    )

    cumulative_load = np.concatenate((
        [0.0],
        np.cumsum(energy_intervals)
    ))

    df["estimated_hover_load_seconds"] = cumulative_load

    df["battery"] = np.clip(
        100.0 * (
            1.0 - cumulative_load / hover_endurance_seconds
        ),
        0.0,
        100.0
    )

    return df


def save_python_run(
    result,
    scenario,
    mission,
    db_path=None
):

    initialize_database(db_path)

    telemetry = prepare_telemetry(
        result,
        mission
    )

    records = telemetry.to_dict(
        orient="records"
    )

    metrics = analyze_flight(
        records,
        target_altitude=float(
            mission["waypoints"][0]["altitude"]
        ),
        tolerance=0.5
    )

    metrics.update({
        "simulation_backend": "RotorPy",
        "physics_model": result.get("physics_model", "Crazyflie quadrotor"),
        "model_id": result.get("model_id", "crazyflie"),
        "terrain": result.get("terrain", "open_field"),
        "weather": result.get("weather", "clear"),
        "lighting": result.get("lighting", "day"),
        "mission_profile": result.get("mission_profile", "waypoint"),
        "estimated_hover_load_seconds": float(telemetry["estimated_hover_load_seconds"].iloc[-1]),
        "exit_status": result.get("exit_status", "Unknown"),
        "sim_rate": result.get("sim_rate", 100),
        "obstacles": result.get("obstacles", []),
        "mission_completion": result["completion_rate"],
        "tracking_rmse": result["rmse"],
        "final_position_error": result["final_error"],
        "waypoints_reached": result["reached_waypoints"],
        "total_waypoints": result["total_waypoints"],
        "wind_speed": result["wind_speed"],
        "mission_speed": result["mission_speed"],
        "path_length": result["path_length"],
        "battery_model": (
            "Estimated rotor-load model; "
            "assumed hover endurance 420 seconds"
        )
    })

    status = (
        "Completed"
        if result["completed"]
        else "Failed"
    )

    run_name = (
        f'{scenario["name"]} | '
        f'{mission["name"]} | '
        f'RotorPy | {result.get("physics_model", "Crazyflie")} | '
        f'{result.get("terrain", "open_field")} | Wind {result["wind_speed"]} m/s | '
        'Estimated battery'
    )

    with closing(
        get_connection(db_path)
    ) as connection:

        with connection:

            # Additional table for detailed telemetry
            connection.execute("""
                CREATE TABLE IF NOT EXISTS python_run_details (
                    run_id INTEGER PRIMARY KEY,
                    scenario_json TEXT NOT NULL,
                    mission_json TEXT NOT NULL,
                    telemetry_json TEXT NOT NULL,
                    FOREIGN KEY(run_id)
                        REFERENCES simulation_runs(id)
                        ON DELETE CASCADE
                )
            """)

            # Register simulation run
            cursor = connection.execute("""
                INSERT INTO simulation_runs (
                    scenario_name,
                    status,
                    start_time,
                    end_time
                )
                VALUES (
                    ?, ?,
                    CURRENT_TIMESTAMP,
                    CURRENT_TIMESTAMP
                )
            """, (
                run_name,
                status
            ))

            run_id = cursor.lastrowid

            # Preserve compatibility with legacy dashboards
            connection.executemany("""
                INSERT INTO telemetry (
                    run_id,
                    timestamp,
                    latitude,
                    longitude,
                    altitude,
                    battery
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, [
                (
                    run_id,
                    record["timestamp"],
                    record["latitude"],
                    record["longitude"],
                    record["altitude"],
                    record["battery"]
                )
                for record in records
            ])

            # Store detailed Python telemetry
            connection.execute("""
                INSERT INTO python_run_details (
                    run_id,
                    scenario_json,
                    mission_json,
                    telemetry_json
                )
                VALUES (?, ?, ?, ?)
            """, (
                run_id,
                json.dumps(scenario),
                json.dumps(mission),
                telemetry.to_json(orient="records")
            ))

            # Store detailed flight analysis
            connection.execute("""
                INSERT INTO flight_analysis_results (
                    run_id,
                    metrics
                )
                VALUES (?, ?)
            """, (
                run_id,
                json.dumps(metrics, allow_nan=False)
            ))

            # Store mission performance
            connection.execute("""
                INSERT INTO performance_results (
                    run_id,
                    mission_completion,
                    average_altitude,
                    altitude_stability,
                    path_length
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                run_id,
                result["completion_rate"],
                metrics["average_altitude"],
                metrics["altitude_stability"],
                result["path_length"]
            ))

    return run_id, telemetry, metrics


def get_python_run(run_id, db_path=None):

    with closing(
        get_connection(db_path)
    ) as connection:

        exists = connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name = 'python_run_details'
        """).fetchone()

        if exists is None:
            return None

        row = connection.execute("""
            SELECT *
            FROM python_run_details
            WHERE run_id = ?
        """, (run_id,)).fetchone()

        if row is None:
            return None

        return {
            "run_id": row["run_id"],
            "scenario": json.loads(row["scenario_json"]),
            "mission": json.loads(row["mission_json"]),
            "telemetry": json.loads(row["telemetry_json"])
        }

