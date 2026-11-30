import sqlite3

def test_database_creation():

    connection = sqlite3.connect(":memory:")

    connection.execute("""
        CREATE TABLE simulation_runs (
            id INTEGER PRIMARY KEY,
            scenario_name TEXT,
            status TEXT
        )
    """)

    connection.execute("""
        INSERT INTO simulation_runs
        (scenario_name, status)
        VALUES (?, ?)
    """, ("Test Mission", "Completed"))

    result = connection.execute(
        "SELECT scenario_name FROM simulation_runs"
    ).fetchone()

    assert result[0] == "Test Mission"

    connection.close()