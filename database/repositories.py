
import json
from contextlib import closing
from database.db import get_connection


# ==========================================
# SCENARIO REPOSITORY
# ==========================================

def save_scenario(scenario, db_path=None):

    with closing(get_connection(db_path)) as connection:
        with connection:
            connection.execute("""
                INSERT INTO scenarios (name, configuration)
                VALUES (?, ?)
                ON CONFLICT(name) DO UPDATE SET
                    configuration = excluded.configuration,
                    updated_at = CURRENT_TIMESTAMP
            """, (
                scenario["name"],
                json.dumps(scenario)
            ))

            result = connection.execute(
                "SELECT id FROM scenarios WHERE name = ?",
                (scenario["name"],)
            ).fetchone()

            return result["id"]


def get_scenarios(db_path=None):

    with closing(get_connection(db_path)) as connection:
        rows = connection.execute("""
            SELECT * FROM scenarios ORDER BY id DESC
        """).fetchall()

        return [
            {
                **dict(row),
                "configuration": json.loads(row["configuration"])
            }
            for row in rows
        ]


def get_scenario(scenario_id, db_path=None):

    with closing(get_connection(db_path)) as connection:
        row = connection.execute(
            "SELECT * FROM scenarios WHERE id = ?",
            (scenario_id,)
        ).fetchone()

        if row is None:
            return None

        result = dict(row)
        result["configuration"] = json.loads(
            result["configuration"]
        )

        return result


def delete_scenario(scenario_id, db_path=None):

    with closing(get_connection(db_path)) as connection:
        with connection:
            cursor = connection.execute(
                "DELETE FROM scenarios WHERE id = ?",
                (scenario_id,)
            )

            return cursor.rowcount > 0


# ==========================================
# MISSION REPOSITORY
# ==========================================

def save_mission(scenario_id, name, waypoints, db_path=None):

    with closing(get_connection(db_path)) as connection:
        with connection:
            cursor = connection.execute("""
                INSERT INTO missions
                (scenario_id, name, waypoints, status)
                VALUES (?, ?, ?, ?)
            """, (
                scenario_id,
                name,
                json.dumps(waypoints),
                "Pending"
            ))

            return cursor.lastrowid


def get_missions(scenario_id, db_path=None):

    with closing(get_connection(db_path)) as connection:
        rows = connection.execute("""
            SELECT * FROM missions
            WHERE scenario_id = ?
            ORDER BY id DESC
        """, (scenario_id,)).fetchall()

        return [
            {
                **dict(row),
                "waypoints": json.loads(row["waypoints"])
            }
            for row in rows
        ]


# ==========================================
# SIMULATION REPOSITORY
# ==========================================

def create_simulation_run(scenario_name, db_path=None):

    with closing(get_connection(db_path)) as connection:
        with connection:
            cursor = connection.execute("""
                INSERT INTO simulation_runs
                (scenario_name, status, start_time)
                VALUES (?, ?, CURRENT_TIMESTAMP)
            """, (scenario_name, "Running"))

            return cursor.lastrowid


def complete_simulation_run(
    run_id, status="Completed", db_path=None
):

    with closing(get_connection(db_path)) as connection:
        with connection:
            cursor = connection.execute("""
                UPDATE simulation_runs
                SET status = ?,
                    end_time = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (status, run_id))

            return cursor.rowcount > 0


def get_simulation_runs(db_path=None):

    with closing(get_connection(db_path)) as connection:
        rows = connection.execute("""
            SELECT * FROM simulation_runs
            ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]


# ==========================================
# TELEMETRY REPOSITORY
# ==========================================

def save_telemetry(run_id, telemetry, db_path=None):

    with closing(get_connection(db_path)) as connection:
        with connection:
            cursor = connection.execute("""
                INSERT INTO telemetry
                (
                    run_id,
                    timestamp,
                    latitude,
                    longitude,
                    altitude,
                    battery
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                run_id,
                telemetry["timestamp"],
                telemetry["latitude"],
                telemetry["longitude"],
                telemetry["altitude"],
                telemetry["battery"]
            ))

            return cursor.lastrowid


def get_telemetry(run_id, db_path=None):

    with closing(get_connection(db_path)) as connection:
        rows = connection.execute("""
            SELECT * FROM telemetry
            WHERE run_id = ?
            ORDER BY timestamp
        """, (run_id,)).fetchall()

        return [dict(row) for row in rows]


# ==========================================
# PERFORMANCE REPOSITORY
# ==========================================

def save_performance_results(run_id, results, db_path=None):

    with closing(get_connection(db_path)) as connection:
        with connection:
            cursor = connection.execute("""
                INSERT INTO performance_results
                (
                    run_id,
                    mission_completion,
                    average_altitude,
                    altitude_stability,
                    path_length
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                run_id,
                results["mission_completion"],
                results["average_altitude"],
                results["altitude_stability"],
                results["path_length"]
            ))

            return cursor.lastrowid


def get_performance_results(run_id, db_path=None):

    with closing(get_connection(db_path)) as connection:
        rows = connection.execute("""
            SELECT * FROM performance_results
            WHERE run_id = ?
            ORDER BY id DESC
        """, (run_id,)).fetchall()

        return [dict(row) for row in rows]


def save_flight_analysis(run_id, results, db_path=None):

    import json

    metrics = json.dumps(results, allow_nan=False)

    with closing(get_connection(db_path)) as connection:
        with connection:

            connection.execute("""
                INSERT INTO flight_analysis_results
                    (run_id, metrics)
                VALUES (?, ?)
                ON CONFLICT(run_id) DO UPDATE SET
                    metrics = excluded.metrics,
                    updated_at = CURRENT_TIMESTAMP
            """, (run_id, metrics))

            row = connection.execute("""
                SELECT id
                FROM flight_analysis_results
                WHERE run_id = ?
            """, (run_id,)).fetchone()

            return row["id"]


def get_flight_analysis(run_id, db_path=None):

    import json

    with closing(get_connection(db_path)) as connection:

        row = connection.execute("""
            SELECT *
            FROM flight_analysis_results
            WHERE run_id = ?
        """, (run_id,)).fetchone()

        if row is None:
            return None

        result = dict(row)
        result["metrics"] = json.loads(result["metrics"])

        return result
