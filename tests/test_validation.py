from backend.validation import validate_scenario

def test_valid_scenario():

    data = {
        "name": "Mission 1",
        "altitude": 20,
        "speed": 5
    }

    assert validate_scenario(data) == []

def test_invalid_altitude():

    data = {
        "name": "Mission 1",
        "altitude": 0,
        "speed": 5
    }

    assert len(validate_scenario(data)) > 0