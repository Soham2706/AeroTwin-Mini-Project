def validate_scenario(data):

    errors = []

    if not data.get("name"):
        errors.append("Scenario name is required")

    if data.get("altitude", 0) <= 0:
        errors.append("Altitude must be positive")

    if data.get("speed", 0) <= 0:
        errors.append("Speed must be positive")

    return errors