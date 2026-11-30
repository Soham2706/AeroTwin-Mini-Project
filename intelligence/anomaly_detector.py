class AnomalyDetector:

    def __init__(self):

        self.thresholds = {
            "altitude_deviation": 3.0,
            "battery_low": 20.0,
            "high_altitude": 100.0
        }

    def detect(self, telemetry):

        alerts = []

        if telemetry["altitude"] > self.thresholds["high_altitude"]:
            alerts.append("High altitude detected")

        if telemetry["battery"] < self.thresholds["battery_low"]:
            alerts.append("Low battery detected")

        if telemetry["altitude_deviation"] > self.thresholds["altitude_deviation"]:
            alerts.append("Altitude deviation detected")

        return alerts