from collections import Counter

from intelligence.anomaly_detector import AnomalyDetector


def assess_flight(records, metrics):
    if not records:
        raise ValueError("No telemetry available")

    events = AnomalyDetector().analyze_flight(records)

    counts = Counter(
        event["code"] for event in events
    )

    critical = sum(
        event["severity"] == "critical"
        for event in events
    )

    warnings = sum(
        event["severity"] == "warning"
        for event in events
    )

    recommendations = []

    if not metrics.get("target_reached", False):
        recommendations.append(
            "Review takeoff and altitude control."
        )

    deviation = metrics.get("target_band_deviation")

    if deviation is not None and deviation > 0.3:
        recommendations.append(
            "Review altitude stability and controller tuning."
        )

    if counts["CRITICAL_BATTERY"] or counts["LOW_BATTERY"]:
        recommendations.append(
            "Review battery capacity and flight endurance."
        )

    if counts["HIGH_ALTITUDE"]:
        recommendations.append(
            "Review altitude limits and flight commands."
        )

    if counts["TELEMETRY_GAP"]:
        recommendations.append(
            "Investigate telemetry interruptions."
        )

    if counts["ALTITUDE_DEVIATION"]:
        recommendations.append(
            "Investigate unexpected altitude deviations."
        )

    if critical:
        status = "Critical"

    elif warnings or recommendations:
        status = "Needs Review"

    else:
        status = "Nominal"
        recommendations.append(
            "No configured anomaly rules were triggered."
        )

    return {
        "status": status,
        "critical_events": critical,
        "warning_events": warnings,
        "total_events": len(events),
        "event_counts": dict(counts),
        "recommendations": recommendations,
        "events": events,
        "method": "Rule-based assessment",
    }
