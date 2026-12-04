
import pytest
import sqlite3

from database.schema import initialize_database
from database.repositories import (
    save_scenario,
    get_scenario,
    get_scenarios,
    delete_scenario,
    save_mission,
    get_missions,
    create_simulation_run,
    complete_simulation_run,
    get_simulation_runs,
    save_telemetry,
    get_telemetry,
    save_performance_results,
    get_performance_results
)


@pytest.fixture
def db_path(tmp_path):
    path = tmp_path / "test_aerotwin.db"
    initialize_database(path)
    return path


def test_scenario_crud(db_path):

    scenario = {
        "name": "Test Mission",
        "altitude": 50,
        "speed": 5
    }

    scenario_id = save_scenario(scenario, db_path)

    result = get_scenario(scenario_id, db_path)

    assert result["name"] == "Test Mission"
    assert result["configuration"]["altitude"] == 50

    scenario["altitude"] = 75

    updated_id = save_scenario(scenario, db_path)

    assert updated_id == scenario_id
    assert len(get_scenarios(db_path)) == 1

    result = get_scenario(scenario_id, db_path)

    assert result["configuration"]["altitude"] == 75

    assert delete_scenario(scenario_id, db_path)
    assert get_scenario(scenario_id, db_path) is None


def test_mission_storage(db_path):

    scenario_id = save_scenario(
        {"name": "Mission Scenario"},
        db_path
    )

    waypoints = [
        {"latitude": 15.85, "longitude": 74.50, "altitude": 30},
        {"latitude": 15.86, "longitude": 74.51, "altitude": 50}
    ]

    mission_id = save_mission(
        scenario_id,
        "Autonomous Flight",
        waypoints,
        db_path
    )

    missions = get_missions(scenario_id, db_path)

    assert missions[0]["id"] == mission_id
    assert missions[0]["waypoints"] == waypoints
    assert missions[0]["status"] == "Pending"


def test_simulation_run(db_path):

    run_id = create_simulation_run(
        "Test Simulation",
        db_path
    )

    assert run_id > 0

    assert complete_simulation_run(
        run_id,
        "Completed",
        db_path
    )

    runs = get_simulation_runs(db_path)

    assert runs[0]["status"] == "Completed"
    assert runs[0]["end_time"] is not None


def test_telemetry_storage(db_path):

    run_id = create_simulation_run(
        "Telemetry Test",
        db_path
    )

    telemetry = {
        "timestamp": 1.0,
        "latitude": 15.85,
        "longitude": 74.50,
        "altitude": 50.0,
        "battery": 95.0
    }

    save_telemetry(run_id, telemetry, db_path)

    records = get_telemetry(run_id, db_path)

    assert len(records) == 1
    assert records[0]["altitude"] == 50.0
    assert records[0]["battery"] == 95.0


def test_performance_storage(db_path):

    run_id = create_simulation_run(
        "Performance Test",
        db_path
    )

    results = {
        "mission_completion": 100.0,
        "average_altitude": 50.0,
        "altitude_stability": 98.0,
        "path_length": 250.0
    }

    save_performance_results(
        run_id,
        results,
        db_path
    )

    records = get_performance_results(
        run_id,
        db_path
    )

    assert records[0]["mission_completion"] == 100.0
    assert records[0]["path_length"] == 250.0


def test_foreign_key_validation(db_path):

    with pytest.raises(sqlite3.IntegrityError):

        save_mission(
            99999,
            "Invalid Mission",
            [],
            db_path
        )
