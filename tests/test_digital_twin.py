import pytest

from intelligence.digital_twin import DigitalTwin
from intelligence.flight_assessment import assess_flight
from reports.report_generator import generate_flight_report

def records():
    return [
        {
            "timestamp": 1.0,
            "latitude": 12.97,
            "longitude": 77.59,
            "altitude": 0.0,
            "battery": 90,
        },
        {
            "timestamp": 2.0,
            "latitude": 12.97,
            "longitude": 77.59,
            "altitude": 10.0,
            "battery": 89,
        },
    ]

def test_twin_reconstruction():
    states = DigitalTwin().reconstruct(records())
    assert len(states) == 2
    assert states[1]["elapsed_time"] == 1
    assert states[1]["vertical_speed"] == 10

def test_twin_snapshot():
    state = DigitalTwin().snapshot(records())
    assert state["altitude"] == 10

def test_empty_twin():
    with pytest.raises(ValueError):
        DigitalTwin().reconstruct([])

def test_invalid_timestamp():
    data = records()
    data[1]["timestamp"] = 1

    with pytest.raises(ValueError):
        DigitalTwin().reconstruct(data)

def test_nominal_assessment():
    result = assess_flight(
        records(), {"target_reached": True}
    )
    assert result["status"] == "Nominal"

def test_critical_assessment():
    data = records()
    data[1]["battery"] = 5

    result = assess_flight(
        data, {"target_reached": True}
    )

    assert result["status"] == "Critical"
    assert result["critical_events"] == 1

def test_target_not_reached():
    result = assess_flight(
        records(), {"target_reached": False}
    )
    assert result["status"] == "Needs Review"

def test_pdf_generation():
    metrics = {
        "target_reached": True,
        "maximum_altitude": 10.0,
    }

    assessment = assess_flight(records(), metrics)

    pdf = generate_flight_report(
        1, "Test Flight", metrics, assessment
    )

    assert pdf.startswith(b"%PDF")
    assert len(pdf) > 1000
