
import streamlit as st

from database.repositories import (
    get_scenarios,
    get_simulation_runs,
    get_missions
)


def show_dashboard():

    st.header("Project Dashboard")

    scenarios = get_scenarios()
    runs = get_simulation_runs()

    missions = [
        mission
        for scenario in scenarios
        for mission in get_missions(scenario["id"])
    ]

    completed = sum(
        run["status"] == "Completed"
        for run in runs
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Saved Scenarios", len(scenarios))
    col2.metric("Planned Missions", len(missions))
    col3.metric("Simulation Runs", len(runs))
    col4.metric("Completed Runs", completed)

    st.divider()

    st.subheader("Platform Components")

    col1, col2, col3 = st.columns(3)

    col1.success("Database: Available")
    col2.info("Webots: Integration Pending")
    col3.success("ArduPilot: SITL Controller Implemented")

    st.subheader("Recent Scenarios")

    if scenarios:

        st.dataframe(
            [
                {
                    "Scenario": record["name"],
                    "Drone": record["configuration"].get(
                        "drone_model", "quadcopter"
                    ),
                    "Environment": record["configuration"].get(
                        "environment", "open_field"
                    ),
                    "Altitude (m)": record["configuration"].get(
                        "altitude"
                    ),
                    "Speed (m/s)": record["configuration"].get(
                        "speed"
                    )
                }
                for record in scenarios[:5]
            ],
            hide_index=True,
            use_container_width=True
        )

    else:

        st.info("No scenarios available.")

    st.subheader("Recent Simulation Runs")

    if runs:

        st.dataframe(
            runs[:5],
            hide_index=True,
            use_container_width=True
        )

    else:

        st.info("No simulation runs recorded yet.")
