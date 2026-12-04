
def estimate_battery_consumption(
    duration_minutes,
    flight_time_minutes
):

    if duration_minutes < 0:
        raise ValueError(
            "Duration cannot be negative"
        )

    if flight_time_minutes <= 0:
        raise ValueError(
            "Flight time must be positive"
        )

    return round(
        duration_minutes / flight_time_minutes * 100,
        2
    )


def estimate_remaining_battery(
    duration_minutes,
    flight_time_minutes
):

    consumed = estimate_battery_consumption(
        duration_minutes,
        flight_time_minutes
    )

    return max(0, round(100 - consumed, 2))


def check_battery_safety(
    remaining_battery,
    minimum_reserve=20
):

    return remaining_battery >= minimum_reserve
