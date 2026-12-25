import numpy as np
from simulation.rotorpy_manager import RotorPyManager


def test_live_frames_match_actual_rotorpy_results():
    received = []
    result = RotorPyManager().run_mission(
        [[0, 0, 1], [0.5, 0, 1]], wind_speed=0, mission_speed=0.5,
        sim_rate=50, on_frame=received.append,
    )
    assert len(received) >= 2
    assert received[0]["timestamp"] == 0
    assert np.isclose(received[-1]["timestamp"], result["duration"])
    np.testing.assert_allclose(received[-1]["position"], result["raw_results"]["state"]["x"][-1])
