from copy import deepcopy
import math

class FaultInjector:

    SUPPORTED_FAULTS = (
        "battery_drop",
        "altitude_spike",
        "altitude_drop",
        "telemetry_gap",
    )

    def inject(
        self,
        records,
        fault_type,
        start_index=0,
        magnitude=10.0,
        duration=5,
    ):
        if fault_type not in self.SUPPORTED_FAULTS:
            raise ValueError("Unsupported fault type")

        if not records:
            raise ValueError("No telemetry records")

        if not isinstance(start_index, int):
            raise ValueError("Invalid start index")

        if not 0 <= start_index < len(records):
            raise ValueError("Invalid start index")

        if not isinstance(duration, int) or duration <= 0:
            raise ValueError("Invalid fault duration")

        magnitude = float(magnitude)

        if not math.isfinite(magnitude) or magnitude <= 0:
            raise ValueError("Invalid fault magnitude")

        result = deepcopy(records)
        end_index = min(start_index + duration, len(result))

        if fault_type == "telemetry_gap":
            if start_index == 0:
                raise ValueError("Gap must follow an existing sample")

            for record in result[start_index:]:
                record["timestamp"] += magnitude

            return result

        for record in result[start_index:end_index]:

            if fault_type == "battery_drop":
                record["battery"] = max(
                    0.0,
                    record["battery"] - magnitude,
                )

            elif fault_type == "altitude_spike":
                record["altitude"] += magnitude

            elif fault_type == "altitude_drop":
                record["altitude"] -= magnitude

        return result
