import pytest

from intelligence.anomaly_detector import AnomalyDetector
from intelligence.fault_injector import FaultInjector
from intelligence.threshold_rules import load_thresholds

def sample(altitude=10, battery=80, timestamp=1):
    return {
        "altitude": altitude,
        "battery": battery,
        "timestamp": timestamp,
    }

def test_thresholds():
    thresholds = load_thresholds()
    assert thresholds["battery_low"] == 20
    assert thresholds["battery_critical"] == 10

def test_normal_telemetry():
    assert AnomalyDetector().detect_events(sample()) == []

def test_low_battery():
    events = AnomalyDetector().detect_events(
        sample(battery=15)
    )
    assert events[0]["code"] == "LOW_BATTERY"

def test_critical_battery():
    events = AnomalyDetector().detect_events(
        sample(battery=5)
    )
    assert events[0]["severity"] == "critical"

def test_high_altitude():
    events = AnomalyDetector().detect_events(
        sample(altitude=120)
    )
    assert events[0]["code"] == "HIGH_ALTITUDE"

def test_negative_altitude_deviation():
    events = AnomalyDetector().detect_events(
        sample(altitude=5),
        target_altitude=10,
    )
    assert events[0]["code"] == "ALTITUDE_DEVIATION"

def test_telemetry_gap():
    events = AnomalyDetector().detect_events(
        sample(timestamp=10),
        previous_timestamp=1,
    )
    assert events[0]["code"] == "TELEMETRY_GAP"

def test_battery_fault():
    records = [sample()]
    result = FaultInjector().inject(
        records, "battery_drop", magnitude=70
    )
    assert result[0]["battery"] == 10
    assert records[0]["battery"] == 80

def test_altitude_spike():
    result = FaultInjector().inject(
        [sample()], "altitude_spike", magnitude=120
    )
    assert result[0]["altitude"] == 130

def test_altitude_drop():
    result = FaultInjector().inject(
        [sample()], "altitude_drop", magnitude=5
    )
    assert result[0]["altitude"] == 5

def test_gap_injection():
    records = [
        sample(timestamp=1),
        sample(timestamp=2),
        sample(timestamp=3),
    ]
    result = FaultInjector().inject(
        records, "telemetry_gap",
        start_index=1, magnitude=5
    )
    assert result[1]["timestamp"] == 7
    assert result[2]["timestamp"] == 8
    assert records[1]["timestamp"] == 2

def test_invalid_fault():
    with pytest.raises(ValueError):
        FaultInjector().inject([sample()], "unknown")

def test_invalid_battery():
    with pytest.raises(ValueError):
        AnomalyDetector().detect_events(
            sample(battery=-1)
        )

def test_flight_analysis():
    records = [
        sample(timestamp=1),
        sample(battery=5, timestamp=2),
    ]
    events = AnomalyDetector().analyze_flight(records)
    assert len(events) == 1
    assert events[0]["code"] == "CRITICAL_BATTERY"
