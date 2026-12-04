
import math
from pathlib import Path

from database.schema import initialize_database

from database.repositories import (
    save_scenario,
    create_simulation_run,
    complete_simulation_run,
    save_telemetry,
    save_performance_results
)


DB_PATH = Path("data/dashboard_test.db")

initialize_database(DB_PATH)


def generate_test_run(name, environment, deviation):

    scenario = {
        "name": name,
        "drone_model": "quadcopter",
        "environment": environment,
        "altitude": 50,
        "speed": 5
    }

    save_scenario(scenario, DB_PATH)

    run_id = create_simulation_run(
        name,
        DB_PATH
    )

    for i in range(60):

        telemetry = {
            "timestamp": float(i),
            "latitude": 12.970 + i * 0.00001,
            "longitude": 77.590 + i * 0.00001,
            "altitude": 50 + deviation * math.sin(i),
            "battery": 100 - i * 0.2
        }

        save_telemetry(
            run_id,
            telemetry,
            DB_PATH
        )

    results = {
        "mission_completion": 100 if deviation < 1 else 85,
        "average_altitude": 50,
        "altitude_stability": deviation / math.sqrt(2),
        "path_length": 91.6
    }

    save_performance_results(
        run_id,
        results,
        DB_PATH
    )

    complete_simulation_run(
        run_id,
        "Completed",
        DB_PATH
    )

    print(f"TEST run created: {run_id}")


generate_test_run(
    "TEST - Open Field",
    "open_field",
    0.5
)

generate_test_run(
    "TEST - Windy Environment",
    "windy",
    3.0
)

print("Synthetic dashboard test data generated.")
