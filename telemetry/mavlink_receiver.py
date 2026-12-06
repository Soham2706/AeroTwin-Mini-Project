import time

from pymavlink import mavutil


class MAVLinkReceiver:

    def __init__(self, connection_string="udpin:127.0.0.1:14551"):
        self.connection_string = connection_string
        self.connection = None
        self.system_id = None
        self.component_id = None

    def connect(self, timeout=15):
        self.close()

        self.connection = mavutil.mavlink_connection(
            self.connection_string
        )

        deadline = time.monotonic() + timeout

        try:
            while time.monotonic() < deadline:

                heartbeat = self.connection.recv_match(
                    type="HEARTBEAT",
                    blocking=True,
                    timeout=1
                )

                if heartbeat is None:
                    continue

                if (
                    heartbeat.autopilot
                    == mavutil.mavlink.MAV_AUTOPILOT_INVALID
                ):
                    continue

                self.system_id = heartbeat.get_srcSystem()
                self.component_id = heartbeat.get_srcComponent()

                return True

            raise TimeoutError("No autopilot heartbeat received")

        except Exception:
            self.close()
            raise

    def get_telemetry(self, timeout=10):

        if self.connection is None:
            raise RuntimeError("MAVLink is not connected")

        position = None
        battery = None

        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:

            message = self.connection.recv_match(
                type=["GLOBAL_POSITION_INT", "SYS_STATUS"],
                blocking=True,
                timeout=1
            )

            if message is None:
                continue

            if message.get_srcSystem() != self.system_id:
                continue

            message_type = message.get_type()

            if message_type == "GLOBAL_POSITION_INT":
                position = message

            elif message_type == "SYS_STATUS":
                if 0 <= message.battery_remaining <= 100:
                    battery = message.battery_remaining

            if position is not None and battery is not None:

                return {
                    "timestamp": position.time_boot_ms / 1000.0,
                    "latitude": position.lat / 1e7,
                    "longitude": position.lon / 1e7,
                    "altitude": position.relative_alt / 1000.0,
                    "battery": battery
                }

        raise TimeoutError("Incomplete MAVLink telemetry")

    def close(self):

        if self.connection is not None:
            self.connection.close()
            self.connection = None

        self.system_id = None
        self.component_id = None
