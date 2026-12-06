import pytest
import sqlite3

from database.schema import initialize_database
from database.repositories import (
    create_simulation_run,
    save_flight_analysis,
    get_flight_analysis,
    save_performance_results,
    get_performance_results
)


@pytest.fixture
def db_path(tmp_path):

    path = tmp_path / "test_flight_analysis.db"
    initialize_database(path)

    return path


def test_flight_analysis_persistence(db_path):

    run_id = create_simulation_run(
        "Test Flight", db_path
    )

    metrics = {
        "sample_count": 354,
        "target_reached": True,
        "average_altitude": 3.151,
        "path_length": 20.238
    }

    analysis_id = save_flight_analysis(
        run_id, metrics, db_path
    )

    stored = get_flight_analysis(run_id, db_path)

    assert stored["id"] == analysis_id
    assert stored["run_id"] == run_id
    assert stored["metrics"] == metrics


def test_missing_flight_analysis(db_path):

    run_id = create_simulation_run(
        "No Analysis", db_path
    )

    assert get_flight_analysis(run_id, db_path) is None


def test_flight_analysis_update(db_path):

    run_id = create_simulation_run(
        "Update Test", db_path
    )

    first_id = save_flight_analysis(
        run_id,
        {"sample_count": 100},
        db_path
    )

    second_id = save_flight_analysis(
        run_id,
        {"sample_count": 200},
        db_path
    )

    assert first_id == second_id

    stored = get_flight_analysis(run_id, db_path)

    assert stored["metrics"]["sample_count"] == 200

    with sqlite3.connect(db_path) as connection:
        count = connection.execute(
            "SELECT COUNT(*) FROM flight_analysis_results"
        ).fetchone()[0]

    assert count == 1


def test_flight_analysis_foreign_key(db_path):

    with pytest.raises(sqlite3.IntegrityError):

        save_flight_analysis(
            999999,
            {"sample_count": 100},
            db_path
        )


def test_nonfinite_metrics_rejected(db_path):

    run_id = create_simulation_run(
        "Invalid Metrics", db_path
    )

    with pytest.raises(ValueError):

        save_flight_analysis(
            run_id,
            {"average_altitude": float("nan")},
            db_path
        )


def test_nullable_metrics(db_path):

    run_id = create_simulation_run(
        "Target Not Reached", db_path
    )

    metrics = {
        "target_reached": False,
        "target_band_mean": None
    }

    save_flight_analysis(run_id, metrics, db_path)

    stored = get_flight_analysis(run_id, db_path)

    assert stored["metrics"] == metrics


def test_backward_compatibility(db_path):

    run_id = create_simulation_run(
        "Compatibility Test", db_path
    )

    mission_metrics = {
        "mission_completion": 100,
        "average_altitude": 10,
        "altitude_stability": 0.1,
        "path_length": 20
    }

    save_performance_results(
        run_id, mission_metrics, db_path
    )

    save_flight_analysis(
        run_id,
        {"sample_count": 354},
        db_path
    )

    mission = get_performance_results(run_id, db_path)
    flight = get_flight_analysis(run_id, db_path)

    assert mission[0]["mission_completion"] == 100
    assert flight["metrics"]["sample_count"] == 354


def test_schema_initialization_preserves_data(db_path):

    run_id = create_simulation_run(
        "Schema Test", db_path
    )

    save_flight_analysis(
        run_id,
        {"sample_count": 354},
        db_path
    )

    initialize_database(db_path)

    stored = get_flight_analysis(run_id, db_path)

    assert stored["metrics"]["sample_count"] == 354
