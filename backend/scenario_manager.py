
import json
import re
from pathlib import Path

from database.schema import initialize_database
from database.repositories import (
    save_scenario as db_save_scenario,
    get_scenarios as db_get_scenarios,
    get_scenario as db_get_scenario,
    delete_scenario as db_delete_scenario
)

BASE_DIR = Path(__file__).resolve().parent.parent
SCENARIO_DIR = BASE_DIR / "data" / "scenarios"

SCENARIO_DIR.mkdir(parents=True, exist_ok=True)


def save_scenario(scenario, db_path=None):

    initialize_database(db_path)

    filename = re.sub(
        r"[^a-zA-Z0-9_-]",
        "_",
        scenario["name"].lower()
    )

    filepath = SCENARIO_DIR / f"{filename}.json"

    db_save_scenario(scenario, db_path)

    with open(filepath, "w", encoding="utf-8") as file:
        json.dump(scenario, file, indent=4)

    return filepath


def load_scenarios(db_path=None):

    initialize_database(db_path)

    records = db_get_scenarios(db_path)

    return [
        record["configuration"]
        for record in records
    ]


def get_scenario(scenario_id, db_path=None):

    initialize_database(db_path)

    return db_get_scenario(scenario_id, db_path)


def delete_scenario(scenario_id, db_path=None):

    initialize_database(db_path)

    scenario = db_get_scenario(scenario_id, db_path)

    if scenario is None:
        return False

    filename = re.sub(
        r"[^a-zA-Z0-9_-]",
        "_",
        scenario["name"].lower()
    )

    filepath = SCENARIO_DIR / f"{filename}.json"

    deleted = db_delete_scenario(scenario_id, db_path)

    if deleted:
        filepath.unlink(missing_ok=True)

    return deleted
