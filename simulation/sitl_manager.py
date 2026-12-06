import time

from pymavlink import mavutil


class SITLManager:

    def __init__(self):

        self.connection_string = "udpin:127.0.0.1:14552"

        self.connection = None
        self.system_id = None
        self.component_id = None

    def connect(self, timeout=15):

        self.close()

        self.connection = mavutil.mavlink_connection(
            self.connection_string,
            source_system=245,
            source_component=190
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

                if heartbeat.autopilot != (
                    mavutil.mavlink.MAV_AUTOPILOT_ARDUPILOTMEGA
                ):
                    continue

                self.system_id = heartbeat.get_srcSystem()
                self.component_id = heartbeat.get_srcComponent()

                return True

            raise TimeoutError(
                "ArduPilot heartbeat unavailable"
            )

        except Exception:

            self.close()
            raise

    def receive(self, message_type, timeout=10):

        if self.connection is None:
            raise RuntimeError("SITL is not connected")

        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:

            remaining = deadline - time.monotonic()

            if remaining <= 0:
                break

            message = self.connection.recv_match(
                type=message_type,
                blocking=True,
                timeout=min(1, remaining)
            )

            if message is None:
                continue

            if message.get_srcSystem() != self.system_id:
                continue

            if message.get_srcComponent() != self.component_id:
                continue

            return message

        raise TimeoutError(
            f"Timeout receiving {message_type}"
        )

    def get_flight_state(self):

        heartbeat = self.receive("HEARTBEAT")
        position = self.receive("GLOBAL_POSITION_INT")
        status = self.receive("SYS_STATUS")

        armed = bool(
            heartbeat.base_mode
            & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED
        )

        return {
            "system_id": self.system_id,
            "component_id": self.component_id,
            "armed": armed,
            "flight_mode": mavutil.mode_string_v10(
                heartbeat
            ),
            "system_status": heartbeat.system_status,
            "relative_altitude": (
                position.relative_alt / 1000.0
            ),
            "latitude": position.lat / 1e7,
            "longitude": position.lon / 1e7,
            "battery": status.battery_remaining,
            "communication_errors": status.errors_comm,
            "timestamp": position.time_boot_ms / 1000.0
        }


    def send_command(self, command, params=None, timeout=10):

        if self.connection is None:
            raise RuntimeError("SITL is not connected")

        if timeout <= 0:
            raise ValueError("Timeout must be positive")

        if params is None:
            params = []

        params = list(params)

        if len(params) > 7:
            raise ValueError("Maximum seven command parameters")

        params += [0.0] * (7 - len(params))

        # Clear queued acknowledgements before transmission.
        for _ in range(100):
            pending = self.connection.recv_match(
                type="COMMAND_ACK",
                blocking=False
            )
            if pending is None:
                break

        self.connection.mav.command_long_send(
            self.system_id,
            self.component_id,
            command,
            0,
            *params
        )

        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:

            remaining = deadline - time.monotonic()

            if remaining <= 0:
                break

            ack = self.receive(
                "COMMAND_ACK",
                timeout=remaining
            )

            if ack.command != command:
                continue

            target_system = getattr(ack, "target_system", 0)
            target_component = getattr(ack, "target_component", 0)

            if target_system not in (0, 245):
                continue

            if target_component not in (0, 190):
                continue

            if ack.result == mavutil.mavlink.MAV_RESULT_ACCEPTED:
                return True

            if ack.result == mavutil.mavlink.MAV_RESULT_IN_PROGRESS:
                continue

            raise RuntimeError(
                f"Command {command} rejected: result {ack.result}"
            )

        raise TimeoutError(
            f"Command {command} acknowledgement timed out"
        )


    def set_mode(self, mode, timeout=15):

        if self.connection is None:
            raise RuntimeError("SITL is not connected")

        mode = mode.upper()

        mapping = self.connection.mode_mapping()

        if not mapping or mode not in mapping:
            raise ValueError(f"Unsupported flight mode: {mode}")

        self.send_command(
            mavutil.mavlink.MAV_CMD_DO_SET_MODE,
            [
                mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED,
                mapping[mode]
            ],
            timeout=timeout
        )

        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:

            remaining = deadline - time.monotonic()

            if remaining <= 0:
                break

            heartbeat = self.receive(
                "HEARTBEAT",
                timeout=remaining
            )

            if heartbeat.custom_mode == mapping[mode]:
                return True

        raise TimeoutError(
            f"Flight mode {mode} not confirmed"
        )


    def validate_readiness(self):

        state = self.get_flight_state()

        failures = []

        if state["armed"]:
            failures.append("Vehicle already armed")

        if abs(state["relative_altitude"]) > 0.5:
            failures.append("Vehicle is not near ground")

        if not 30 <= state["battery"] <= 100:
            failures.append("Insufficient or unknown battery")

        if state["communication_errors"] != 0:
            failures.append("Communication errors detected")

        if state["system_status"] != (
            mavutil.mavlink.MAV_STATE_STANDBY
        ):
            failures.append("Autopilot not in standby")

        if state["flight_mode"] != "GUIDED":
            failures.append("Vehicle not in GUIDED mode")

        status = self.receive("SYS_STATUS")

        prearm_mask = (
            mavutil.mavlink.MAV_SYS_STATUS_PREARM_CHECK
        )

        if not status.onboard_control_sensors_present & prearm_mask:
            failures.append("Pre-arm status unavailable")

        elif not status.onboard_control_sensors_health & prearm_mask:
            failures.append("Autopilot pre-arm checks not healthy")

        return {
            "ready": len(failures) == 0,
            "failures": failures,
            "state": state
        }


    def wait_armed_state(self, expected, timeout=10):

        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:

            remaining = deadline - time.monotonic()

            if remaining <= 0:
                break

            heartbeat = self.receive(
                "HEARTBEAT",
                timeout=remaining
            )

            armed = bool(
                heartbeat.base_mode
                & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED
            )

            if armed == expected:
                return True

        raise TimeoutError(
            f"Armed state {expected} not confirmed"
        )

    def arm(self, timeout=10):

        readiness = self.validate_readiness()

        if not readiness["ready"]:
            raise RuntimeError(
                "Pre-flight readiness failed: "
                + "; ".join(readiness["failures"])
            )

        self.send_command(
            mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
            [1, 0],
            timeout=timeout
        )

        return self.wait_armed_state(
            True,
            timeout=timeout
        )

    def disarm(self, timeout=10):

        state = self.get_flight_state()

        if not state["armed"]:
            return True

        if abs(state["relative_altitude"]) > 0.5:
            raise RuntimeError(
                "Disarming rejected: vehicle above ground tolerance"
            )

        self.send_command(
            mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM,
            [0, 0],
            timeout=timeout
        )

        return self.wait_armed_state(
            False,
            timeout=timeout
        )


    def takeoff(self, altitude=10.0, timeout=45):

        if not 1 <= altitude <= 20:
            raise ValueError("Test altitude must be between 1 and 20 metres")

        state = self.get_flight_state()

        if not state["armed"]:
            raise RuntimeError("Vehicle is not armed")

        if state["flight_mode"] != "GUIDED":
            raise RuntimeError("GUIDED mode required")

        self.send_command(
            mavutil.mavlink.MAV_CMD_NAV_TAKEOFF,
            [0, 0, 0, 0, 0, 0, altitude]
        )

        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:

            state = self.get_flight_state()

            if not state["armed"]:
                raise RuntimeError("Vehicle disarmed during takeoff")

            if state["flight_mode"] != "GUIDED":
                raise RuntimeError("Unexpected flight mode")

            current = state["relative_altitude"]

            print(f"Takeoff altitude: {current:.2f} m")

            if abs(current - altitude) <= 0.5:
                return True

            if current > altitude + 2:
                raise RuntimeError("Excessive altitude overshoot")

        raise TimeoutError("Target altitude not reached")

    def hover(self, altitude=10.0, duration=15, tolerance=0.5):

        if duration <= 0 or tolerance <= 0:
            raise ValueError("Invalid hover configuration")

        deadline = time.monotonic() + duration

        samples = []

        while time.monotonic() < deadline:

            state = self.get_flight_state()

            if not state["armed"]:
                raise RuntimeError("Vehicle disarmed during hover")

            if state["flight_mode"] != "GUIDED":
                raise RuntimeError("Unexpected hover flight mode")

            current = state["relative_altitude"]

            samples.append(current)

            print(f"Hover altitude: {current:.3f} m")

            if abs(current - altitude) > tolerance:
                raise RuntimeError("Hover altitude outside tolerance")

            if not 30 <= state["battery"] <= 100:
                raise RuntimeError("Battery threshold violated")

        if not samples:
            raise RuntimeError("No hover samples collected")

        return {
            "samples": len(samples),
            "minimum_altitude": min(samples),
            "maximum_altitude": max(samples),
            "average_altitude": sum(samples) / len(samples)
        }

    def land(self, timeout=60):

        self.set_mode("LAND")

        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:

            state = self.get_flight_state()

            current = state["relative_altitude"]

            print(f"Landing altitude: {current:.3f} m")

            if not state["armed"]:

                if abs(current) <= 0.5:
                    return True

                raise RuntimeError(
                    "Vehicle disarmed outside ground tolerance"
                )

        raise TimeoutError("Landing not confirmed")

    def close(self):

        if self.connection is not None:

            self.connection.close()
            self.connection = None

        self.system_id = None
        self.component_id = None
