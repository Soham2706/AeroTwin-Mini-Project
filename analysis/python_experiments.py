
import numpy as np

from intelligence.anomaly_detector import AnomalyDetector
from intelligence.fault_injector import FaultInjector


def analyze_python_telemetry(records):

    detector = AnomalyDetector()

    events = detector.analyze_flight(records)

    tracking_errors = np.asarray([
        row["tracking_error"]
        for row in records
    ])

    # Additional trajectory deviation rule
    for record in records:

        if record["tracking_error"] > 0.5:

            events.append({
                "code": "TRAJECTORY_DEVIATION",
                "severity": "warning",
                "message": "Tracking error exceeds 0.5 m",
                "value": record["tracking_error"],
                "timestamp": record["timestamp"]
            })

    return {
        "total_events": len(events),

        "critical_events": sum(
            event["severity"] == "critical"
            for event in events
        ),

        "warning_events": sum(
            event["severity"] == "warning"
            for event in events
        ),

        "maximum_tracking_error": float(
            np.max(tracking_errors)
        ),

        "tracking_rmse": float(
            np.sqrt(np.mean(tracking_errors ** 2))
        ),

        "events": events
    }


def evaluate_fault_detection(
    records,
    fault_type,
    start_index,
    duration=20
):

    end_index = min(
        start_index + duration,
        len(records)
    )

    if fault_type == "battery_drop":
        magnitude = 100.0
        expected_code = "CRITICAL_BATTERY"

    elif fault_type == "altitude_spike":
        magnitude = 200.0
        expected_code = "HIGH_ALTITUDE"

    else:
        raise ValueError("Unsupported evaluation fault")

    modified = FaultInjector().inject(
        records=records,
        fault_type=fault_type,
        start_index=start_index,
        magnitude=magnitude,
        duration=duration
    )

    detected = AnomalyDetector().analyze_flight(
        modified
    )

    ground_truth = {
        record["timestamp"]
        for record in records[start_index:end_index]
    }

    predicted = {
        event["timestamp"]
        for event in detected
        if event["code"] == expected_code
    }

    tp = len(ground_truth & predicted)
    fp = len(predicted - ground_truth)
    fn = len(ground_truth - predicted)

    tn = len(records) - tp - fp - fn

    precision = (
        tp / (tp + fp)
        if tp + fp else 0.0
    )

    recall = (
        tp / (tp + fn)
        if tp + fn else 0.0
    )

    f1_score = (
        2 * precision * recall /
        (precision + recall)
        if precision + recall else 0.0
    )

    return {
        "fault_type": fault_type,
        "ground_truth_samples": len(ground_truth),
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "true_negatives": tn,
        "precision": precision,
        "recall": recall,
        "f1_score": f1_score,
        "modified_telemetry": modified,
        "detected_events": detected
    }
