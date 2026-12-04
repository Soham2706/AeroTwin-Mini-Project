
import streamlit as st

from database.repositories import (
    get_scenarios,
    get_missions,
    get_simulation_runs
)

def show_simulation_monitor():

    st.header("Simulation Monitor")

    scenarios = get_scenarios()
    runs = get_simulation_runs()

    running = sum(
        run["status"] == "Running"
        for run in runs
    )

    completed = sum(
        run["status"] == "Completed"
        for run in runs
    )

    failed = sum(
        run["status"] == "Failed"
        for run in runs
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Running", running)
    col2.metric("Completed", completed)
    col3.metric("Failed", failed)

    st.divider()

    st.subheader("Simulation Configuration")

    if not scenarios:

        st.warning("Create a scenario first.")
        return

    scenario_options = {
        record["id"]: record
        for record in scenarios
    }

    scenario_id = st.selectbox(
        "Select Scenario",
        options=list(scenario_options),
        format_func=lambda key: (
            scenario_options[key]["name"]
        )
    )

    missions = get_missions(scenario_id)

    if missions:

        mission_options = {
            mission["id"]: mission
            for mission in missions
        }

        mission_id = st.selectbox(
            "Select Mission",
            options=list(mission_options),
            format_func=lambda key: (
                mission_options[key]["name"]
            )
        )

        mission = mission_options[mission_id]

        st.write("Mission Status:", mission["status"])
        st.write(
            "Waypoints:",
            len(mission["waypoints"])
        )

    else:

        st.warning(
            "No missions available for this scenario."
        )

    st.subheader("Simulator Status")

    col1, col2 = st.columns(2)

    col1.warning("Webots: Not Connected")
    col2.warning("ArduPilot: Not Connected")

    st.button(
        "Start Simulation",
        type="primary",
        disabled=True
    )

    st.caption(
        "Simulation controls will be enabled "
        "after simulator integration."
    )

    st.divider()

    st.subheader("Simulation History")

    if runs:

        st.dataframe(
            runs,
            hide_index=True,
            use_container_width=True
        )

    else:

        st.info("No simulation history available.")