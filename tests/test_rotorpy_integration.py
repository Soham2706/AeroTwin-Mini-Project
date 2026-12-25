import numpy as np
import pytest

from simulation.rotorpy_manager import (
    RotorPyManager,
    WaypointTrajectory
)

from simulation.drone_models import (
    get_physics_model
)

from simulation.world_builder import (
    build_world
)


WAYPOINTS = np.array([
    [0, 0, 1],
    [2, 0, 1],
    [2, 2, 1],
    [0, 2, 1],
    [0, 0, 1]
], dtype=float)


# ==========================================
# TRAJECTORY TESTS
# ==========================================

def test_trajectory_initial_position():

    trajectory = WaypointTrajectory(
        WAYPOINTS,
        speed=0.5
    )

    state = trajectory.update(0.0)

    assert np.allclose(
        state["x"],
        WAYPOINTS[0]
    )


def test_trajectory_final_position():

    trajectory = WaypointTrajectory(
        WAYPOINTS,
        speed=0.5
    )

    state = trajectory.update(
        trajectory.t_keyframes[-1]
    )

    assert np.allclose(
        state["x"],
        WAYPOINTS[-1]
    )

    assert np.allclose(
        state["x_dot"],
        np.zeros(3)
    )


def test_trajectory_duration():

    trajectory = WaypointTrajectory(
        WAYPOINTS,
        speed=0.5
    )

    assert np.isclose(
        trajectory.t_keyframes[-1],
        16.0
    )


# ==========================================
# DRONE MODEL TESTS
# ==========================================

def test_crazyflie_model():

    model = get_physics_model(
        "crazyflie"
    )

    assert model["parameters"]["mass"] > 0

    assert model["parameters"]["num_rotors"] == 4


def test_hummingbird_model():

    model = get_physics_model(
        "hummingbird"
    )

    assert model["parameters"]["mass"] > 0

    assert model["parameters"]["num_rotors"] == 4


def test_models_have_different_physics():

    crazyflie = get_physics_model(
        "crazyflie"
    )

    hummingbird = get_physics_model(
        "hummingbird"
    )

    assert (
        crazyflie["parameters"]["mass"]
        != hummingbird["parameters"]["mass"]
    )


def test_invalid_drone_model():

    with pytest.raises(ValueError):

        get_physics_model(
            "invalid_drone"
        )


# ==========================================
# TERRAIN TESTS
# ==========================================

@pytest.mark.parametrize(
    "terrain",
    [
        "open_field",
        "urban",
        "mountain",
        "forest",
        "windy",
        "collision_test"
    ]
)
def test_terrain_generation(terrain):

    world, obstacles = build_world(
        WAYPOINTS,
        terrain=terrain
    )

    assert world is not None

    assert isinstance(
        obstacles,
        list
    )

    assert len(obstacles) > 0


def test_urban_obstacles():

    _, open_obstacles = build_world(
        WAYPOINTS,
        terrain="open_field"
    )

    _, urban_obstacles = build_world(
        WAYPOINTS,
        terrain="urban"
    )

    assert len(urban_obstacles) > len(
        open_obstacles
    )


# ==========================================
# INPUT VALIDATION TESTS
# ==========================================

def test_invalid_waypoints():

    simulator = RotorPyManager()

    with pytest.raises(ValueError):

        simulator.run_mission(
            [[0, 0, 1]]
        )


def test_duplicate_waypoints():

    simulator = RotorPyManager()

    with pytest.raises(ValueError):

        simulator.run_mission([
            [0, 0, 1],
            [0, 0, 1]
        ])


def test_invalid_speed():

    simulator = RotorPyManager()

    with pytest.raises(ValueError):

        simulator.run_mission(
            WAYPOINTS,
            mission_speed=0.0
        )


# ==========================================
# PHYSICS SIMULATION TESTS
# ==========================================

@pytest.mark.parametrize(
    "model_id",
    [
        "crazyflie",
        "hummingbird"
    ]
)
def test_autonomous_mission(model_id):

    simulator = RotorPyManager()

    result = simulator.run_mission(
        waypoints=WAYPOINTS,
        wind_speed=0.0,
        mission_speed=0.5,
        model_id=model_id,
        terrain="open_field"
    )

    assert result["completed"]

    assert result["completion_rate"] == 100.0

    assert result["final_error"] <= 0.5

    assert result["reached_waypoints"] == 5

    assert result["model_id"] == model_id

    assert len(result["telemetry"]) > 0

    assert np.isfinite(
        result["telemetry"].to_numpy()
    ).all()


# ==========================================
# COLLISION DETECTION TEST
# ==========================================

def test_obstacle_collision():

    simulator = RotorPyManager()

    result = simulator.run_mission(
        waypoints=WAYPOINTS,
        wind_speed=0.0,
        mission_speed=0.5,
        model_id="crazyflie",
        terrain="collision_test"
    )

    assert not result["completed"]

    assert result["duration"] < 18.0

    assert "COLLISION" in (
        result["exit_status"].upper()
    )