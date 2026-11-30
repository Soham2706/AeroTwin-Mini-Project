import json
from pathlib import Path

SCENARIO_DIR = Path("data/scenarios")
SCENARIO_DIR.mkdir(parents=True, exist_ok=True)


def save_scenario(scenario):

    filename = scenario["name"].lower().replace(" ", "_")

    filepath = SCENARIO_DIR / f"{filename}.json"

    with open(filepath, "w") as file:
        json.dump(scenario, file, indent=4)

    return filepath


def load_scenarios():

    scenarios = []

    for file in SCENARIO_DIR.glob("*.json"):
        with open(file) as f:
            scenarios.append(json.load(f))

    return scenarios