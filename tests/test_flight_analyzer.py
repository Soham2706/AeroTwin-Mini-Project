import pytest

from analysis.flight_analyzer import analyze_flight


def make_record(timestamp, altitude, battery=90):
    return {
        "timestamp": timestamp,
        "latitude": -35.363262,
        "longitude": 149.165237,
        "altitude": altitude,
        "battery": battery
    }


def test_basic_flight_analysis():

    records = [
        make_record(0, 0, 90),
        make_record(1, 10, 89),
        make_record(2, 10, 88),
        make_record(3, 0, 87)
    ]

    results = analyze_flight(records)

    assert results["sample_count"] == 4
    assert results["duration_seconds"] == 3
    assert results["average_altitude"] == 5
    assert results["maximum_altitude"] == 10
    assert results["path_length"] == pytest.approx(20)
    assert results["battery_consumption"] == 3


def test_target_altitude_reached():

    records = [
        make_record(0, 9.9),
        make_record(1, 10.0),
        make_record(2, 10.1)
    ]

    results = analyze_flight(records)

    assert results["target_reached"] is True
    assert results["target_band_samples"] == 3
    assert results["target_band_mean"] == pytest.approx(10)
    assert results["mean_absolute_altitude_error"] == pytest.approx(
        0.2 / 3
    )


def test_target_altitude_not_reached():

    records = [
        make_record(0, 2),
        make_record(1, 4)
    ]

    results = analyze_flight(records)

    assert results["target_reached"] is False
    assert results["target_band_samples"] == 0
    assert results["target_band_mean"] is None
    assert results["mean_absolute_altitude_error"] is None


def test_insufficient_telemetry():

    with pytest.raises(ValueError):
        analyze_flight([make_record(0, 10)])


def test_duplicate_timestamps():

    records = [
        make_record(1, 5),
        make_record(1, 10)
    ]

    with pytest.raises(ValueError):
        analyze_flight(records)


def test_backward_timestamps():

    records = [
        make_record(2, 5),
        make_record(1, 10)
    ]

    with pytest.raises(ValueError):
        analyze_flight(records)


def test_invalid_target_altitude():

    records = [
        make_record(0, 5),
        make_record(1, 10)
    ]

    with pytest.raises(ValueError):
        analyze_flight(records, target_altitude=-10)


def test_invalid_tolerance():

    records = [
        make_record(0, 5),
        make_record(1, 10)
    ]

    with pytest.raises(ValueError):
        analyze_flight(records, tolerance=0)


def test_nonfinite_telemetry():

    records = [
        make_record(0, 5),
        make_record(1, float("nan"))
    ]

    with pytest.raises(ValueError):
        analyze_flight(records)


def test_sampling_rate():

    records = [
        make_record(0.00, 10),
        make_record(0.25, 10),
        make_record(0.50, 10),
        make_record(0.75, 10),
        make_record(1.00, 10)
    ]

    results = analyze_flight(records)

    assert results["sampling_rate_hz"] == pytest.approx(4)
    assert results["minimum_sample_interval"] == pytest.approx(0.25)
    assert results["maximum_sample_interval"] == pytest.approx(0.25)
