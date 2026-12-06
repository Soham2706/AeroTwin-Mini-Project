import math


class DigitalTwin:

    def reconstruct(self, records):
        if not records:
            raise ValueError("No telemetry available")

        states = []
        start_time = float(records[0]["timestamp"])
        previous_time = None

        for index, record in enumerate(records):
            timestamp = float(record["timestamp"])
            altitude = float(record["altitude"])
            latitude = float(record["latitude"])
            longitude = float(record["longitude"])
            battery = float(record["battery"])

            values = [
                timestamp, altitude,
                latitude, longitude, battery
            ]

            if not all(math.isfinite(v) for v in values):
                raise ValueError("Invalid telemetry")

            if not -90 <= latitude <= 90:
                raise ValueError("Invalid latitude")

            if not -180 <= longitude <= 180:
                raise ValueError("Invalid longitude")

            if not 0 <= battery <= 100:
                raise ValueError("Invalid battery")

            if previous_time is not None:
                if timestamp <= previous_time:
                    raise ValueError("Invalid timestamp order")

                vertical_speed = (
                    altitude - states[-1]["altitude"]
                ) / (timestamp - previous_time)

            else:
                vertical_speed = None

            states.append({
                "frame": index,
                "elapsed_time": timestamp - start_time,
                "latitude": latitude,
                "longitude": longitude,
                "altitude": altitude,
                "battery": battery,
                "vertical_speed": vertical_speed,
            })

            previous_time = timestamp

        return states

    def snapshot(self, records, frame=-1):
        states = self.reconstruct(records)
        return states[frame]
