import time

from telemetry.mavlink_receiver import MAVLinkReceiver
from database.repositories import save_telemetry


class TelemetryCollector:

    def __init__(
        self,
        connection_string="udpin:127.0.0.1:14551",
        db_path=None
    ):
        self.receiver = MAVLinkReceiver(connection_string)
        self.db_path = db_path

    def collect(self, run_id, duration=30):

        if duration <= 0:
            raise ValueError("Duration must be positive")

        sample_count = 0
        last_timestamp = None

        try:
            self.receiver.connect()

            deadline = time.monotonic() + duration

            while time.monotonic() < deadline:

                remaining = deadline - time.monotonic()

                if remaining <= 0:
                    break

                try:
                    telemetry = self.receiver.get_telemetry(
                        timeout=min(remaining, 5)
                    )
                except TimeoutError:
                    if time.monotonic() >= deadline:
                        break
                    raise

                timestamp = telemetry["timestamp"]

                if last_timestamp is not None:
                    if timestamp < last_timestamp:
                        raise RuntimeError(
                            "Autopilot timestamp moved backwards"
                        )

                    if timestamp == last_timestamp:
                        continue

                save_telemetry(
                    run_id,
                    telemetry,
                    self.db_path
                )

                last_timestamp = timestamp
                sample_count += 1

            return sample_count

        finally:
            self.receiver.close()

    def collect_until_stopped(
        self,
        run_id,
        stop_event,
        ready_event,
        max_duration=180
    ):

        if max_duration <= 0:
            raise ValueError("Maximum duration must be positive")

        sample_count = 0
        last_timestamp = None

        try:

            self.receiver.connect()

            deadline = time.monotonic() + max_duration

            while not stop_event.is_set():

                remaining = deadline - time.monotonic()

                if remaining <= 0:
                    raise TimeoutError(
                        "Maximum telemetry duration exceeded"
                    )

                try:

                    telemetry = self.receiver.get_telemetry(
                        timeout=min(remaining, 5)
                    )

                except TimeoutError:

                    if stop_event.is_set():
                        break

                    raise

                timestamp = telemetry["timestamp"]

                if last_timestamp is not None:

                    if timestamp < last_timestamp:
                        raise RuntimeError(
                            "Autopilot timestamp moved backwards"
                        )

                    if timestamp == last_timestamp:
                        continue

                save_telemetry(
                    run_id,
                    telemetry,
                    self.db_path
                )

                last_timestamp = timestamp
                sample_count += 1

                ready_event.set()

            return sample_count

        finally:

            self.receiver.close()
