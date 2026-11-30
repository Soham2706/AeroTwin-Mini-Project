from analysis.performance_engine import (
    mission_completion_rate,
    calculate_average_altitude
)

def test_completion_rate():

    assert mission_completion_rate(8, 10) == 80

def test_average_altitude():

    assert calculate_average_altitude([10, 20, 30]) == 20