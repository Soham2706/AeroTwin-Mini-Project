from database.db import get_connection

def initialize_database():

    connection = get_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS simulation_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scenario_name TEXT,
            status TEXT,
            start_time TEXT,
            end_time TEXT
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS telemetry (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id INTEGER,
            timestamp REAL,
            latitude REAL,
            longitude REAL,
            altitude REAL,
            battery REAL,
            FOREIGN KEY(run_id) REFERENCES simulation_runs(id)
        )
    """)

    connection.commit()
    connection.close()