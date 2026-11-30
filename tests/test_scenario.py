from backend.scenario_manager import (
    save_scenario,
    load_scenarios
)

def test_save_scenario():

    scenario = {
        "name": "Test Mission",
        "altitude": 20,
        "speed": 5
    }

    path = save_scenario(scenario)

    assert path.exists()

def test_load_scenarios():

    scenarios = load_scenarios()

    assert isinstance(scenarios, list)