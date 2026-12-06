import math

from intelligence.threshold_rules import load_thresholds

class AnomalyDetector:

    def __init__(self, config_path=None):
        self.thresholds = load_thresholds(config_path)

    def detect_events(
        self,
        telemetry,
        target_altitude=None,
        previous_timestamp=None,
    ):
        events = []
        timestamp = telemetry.get("timestamp")

        def add(code, severity, message, value):
            events.append({
                "code": code,
                "severity": severity,
                "message": message,
                "value": value,
                "timestamp": timestamp,
            })

        altitude = float(telemetry["altitude"])
        battery = float(telemetry["battery"])

        if (
            not math.isfinite(altitude)
            or not math.isfinite(battery)
            or not 0 <= battery <= 100
        ):
            raise ValueError("Invalid telemetry values")

        if altitude > self.thresholds["high_altitude"]:
            add(
                "HIGH_ALTITUDE",
                "critical",
                "High altitude detected",
                altitude,
            )

        if battery <= self.thresholds["battery_critical"]:
            add(
                "CRITICAL_BATTERY",
                "critical",
                "Critical battery detected",
                battery,
            )

        elif battery <= self.thresholds["battery_low"]:
            add(
                "LOW_BATTERY",
                "warning",
                "Low battery detected",
                battery,
            )

        deviation = telemetry.get("altitude_deviation")

        if target_altitude is not None:
            deviation = altitude - float(target_altitude)

        if deviation is not None:
            deviation = abs(float(deviation))

            if not math.isfinite(deviation):
                raise ValueError("Invalid altitude deviation")

            if deviation > self.thresholds["altitude_deviation"]:
                add(
                    "ALTITUDE_DEVIATION",
                    "warning",
                    "Altitude deviation detected",
                    deviation,
                )

        if timestamp is not None and previous_timestamp is not None:
            gap = float(timestamp) - float(previous_timestamp)

            if not math.isfinite(gap) or gap <= 0:
                raise ValueError("Invalid telemetry timestamp order")

            if gap > self.thresholds["telemetry_gap"]:
                add(
                    "TELEMETRY_GAP",
                    "warning",
                    "Telemetry interruption detected",
                    gap,
                )

        return events

    def detect(self, telemetry):
        return [
            event["message"]
            for event in self.detect_events(telemetry)
        ]

    def analyze_flight(self, records):
        events = []
        previous_timestamp = None

        for record in records:
            events.extend(
                self.detect_events(
                    record,
                    previous_timestamp=previous_timestamp,
                )
            )

            previous_timestamp = record.get("timestamp")

        return events
