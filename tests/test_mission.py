
import pytest

from backend.mission_manager import (
    calculate_distance,
    calculate_mission_distance,
    validate_mission,
    estimate_mission,
    create_mission
)

from database.schema import initialize_database

from database.repositories import (
    save_scenario,
    get_missions
)

from analysis.energy_analysis import (
    estimate_battery_consumption,
    estimate_remaining_battery
)

from analysis.waypoint_accuracy import (
    calculate_average_waypoint_error
)


@pytest.fixture
def scenario():

    return {
        "name": "Mission Test Scenario",
        "drone_model": "quadcopter",
        "environment": "open_field",
        "altitude": 50,
        "speed": 5
    }


@pytest.fixture
def waypoints():

    return [
        {
            "latitude": 12.970,
            "longitude": 77.590,
            "altitude": 50
        },
        {
            "latitude": 12.971,
            "longitude": 77.591,
            "altitude": 50
        }
    ]


def test_waypoint_distance(waypoints):

    distance = calculate_distance(
        waypoints[0],
        waypoints[1]
    )

    assert 150 < distance < 160


def test_mission_distance(waypoints):

    distance = calculate_mission_distance(
        waypoints
    )

    assert distance > 0


def test_valid_mission(scenario, waypoints):

    assert validate_mission(
        scenario,
        waypoints
    ) == []


def test_insufficient_waypoints(scenario):

    errors = validate_mission(
        scenario,
        []
    )

    assert "At least two waypoints are required" in errors


def test_invalid_latitude(scenario, waypoints):

    waypoints[0]["latitude"] = 100

    errors = validate_mission(
        scenario,
        waypoints
    )

    assert "Waypoint 1: Invalid latitude" in errors


def test_invalid_altitude(scenario, waypoints):

    waypoints[0]["altitude"] = 200

    errors = validate_mission(
        scenario,
        waypoints
    )

    assert "Waypoint 1: Invalid altitude" in errors


def test_mission_estimation(scenario, waypoints):

    result = estimate_mission(
        scenario,
        waypoints
    )

    assert result["waypoint_count"] == 2

    assert result["distance_m"] > 0

    assert result["duration_seconds"] == pytest.approx(
        result["distance_m"] / scenario["speed"],
        abs=0.02
    )

    assert result["within_endurance"] is True


def test_battery_estimation():

    assert estimate_battery_consumption(
        5, 25
    ) == 20

    assert estimate_remaining_battery(
        5, 25
    ) == 80


def test_waypoint_accuracy(waypoints):

    error = calculate_average_waypoint_error(
        waypoints,
        waypoints
    )

    assert error == 0


def test_mission_persistence(
    tmp_path,
    scenario,
    waypoints
):

    db_path = tmp_path / "mission_test.db"

    initialize_database(db_path)

    scenario_id = save_scenario(
        scenario,
        db_path
    )

    mission_id = create_mission(
        scenario_id,
        scenario,
        "Automated Test Mission",
        waypoints,
        db_path
    )

    missions = get_missions(
        scenario_id,
        db_path
    )

    assert len(missions) == 1

    assert missions[0]["id"] == mission_id

    assert missions[0]["name"] == "Automated Test Mission"

    assert missions[0]["waypoints"] == waypoints

    assert missions[0]["status"] == "Pending"


def test_endurance_limit(scenario, waypoints):

    waypoints[1]["latitude"] = 13.5

    result = estimate_mission(
        scenario,
        waypoints
    )

    assert result["within_endurance"] is False

    with pytest.raises(
        ValueError,
        match="Mission exceeds estimated endurance limit"
    ):

        create_mission(
            1,
            scenario,
            "Long Mission",
            waypoints
        )
