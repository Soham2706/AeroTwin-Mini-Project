import streamlit as st

from backend.simulation_manager import SimulationManager

from database.repositories import (
    get_scenarios,
    get_missions,
    get_simulation_runs
)


def show_simulation_monitor():

    st.header("Simulation Monitor")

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

    st.subheader("Simulator Status")

    col1, col2 = st.columns(2)

    col1.info("Webots: Integration Pending")
    col2.success("ArduPilot: Controller Implemented")

    st.caption(
        "Live connectivity and readiness are checked "
        "when a simulation starts."
    )

    st.subheader("Scenario and Mission Planning")

    scenarios = get_scenarios()

    if scenarios:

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

            st.write(
                "Mission Status:",
                mission["status"]
            )

            st.write(
                "Waypoints:",
                len(mission["waypoints"])
            )

        else:
            st.info("No missions for this scenario.")

    else:
        st.info("No saved scenarios available.")

    st.caption(
        "Scenario and mission selections are for planning "
        "only. Waypoint execution is not implemented."
    )

    st.divider()

    st.subheader("Automated SITL Hover Test")

    st.info(
        "This test uses standalone ArduPilot SITL. "
        "Saved drone and environment configurations "
        "are not applied to the simulator yet."
    )

    with st.form("sitl_hover_configuration"):

        run_name = st.text_input(
            "Simulation Name",
            value="Streamlit Automated Hover Test"
        )

        col1, col2, col3 = st.columns(3)

        altitude = col1.number_input(
            "Target Altitude (m)",
            min_value=1.0,
            max_value=20.0,
            value=10.0,
            step=1.0
        )

        duration = col2.number_input(
            "Hover Duration (s)",
            min_value=1,
            max_value=30,
            value=15,
            step=1
        )

        tolerance = col3.number_input(
            "Altitude Tolerance (m)",
            min_value=0.1,
            max_value=1.0,
            value=0.5,
            step=0.1
        )

        confirmed = st.checkbox(
            "I confirm that only local ArduPilot SITL "
            "is connected, with no physical drone."
        )

        submitted = st.form_submit_button(
            "Start Simulation",
            type="primary"
        )

    if submitted:

        if not confirmed:

            st.warning(
                "Confirm the local SITL environment first."
            )

        elif not run_name.strip():

            st.warning("Enter a simulation name.")

        else:

            st.session_state.pop(
                "latest_simulation_result",
                None
            )

            try:

                with st.spinner(
                    "Executing simulated flight, recording "
                    "telemetry and calculating performance..."
                ):

                    manager = SimulationManager()

                    result = manager.run_hover_test(
                        scenario_name=run_name.strip(),
                        altitude=altitude,
                        hover_duration=duration,
                        tolerance=tolerance
                    )

                st.session_state[
                    "latest_simulation_result"
                ] = result

                st.rerun()

            except Exception as error:

                st.error(f"Simulation failed: {error}")

                st.warning(
                    "Check the MAVProxy terminal and "
                    "verify the simulated vehicle state."
                )

    result = st.session_state.get(
        "latest_simulation_result"
    )

    if result:

        st.success(
            f"Simulation Run {result['run_id']} completed."
        )

        metrics = result["metrics"]

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Telemetry Samples",
            result["sample_count"]
        )

        col2.metric(
            "Maximum Altitude",
            f"{metrics['maximum_altitude']:.3f} m"
        )

        col3.metric(
            "Recording Duration",
            f"{metrics['duration_seconds']:.2f} s"
        )

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Target Reached",
            "Yes" if metrics["target_reached"] else "No"
        )

        col2.metric(
            "Battery Decrease",
            f"{metrics['battery_consumption']:.1f} pp"
        )

        col3.metric(
            "Final Armed State",
            "Armed" if result["final_state"]["armed"]
            else "Disarmed"
        )

        with st.expander("Detailed Flight Results"):
            st.json(result)

        st.caption(
            "Open Telemetry, Performance Analysis or "
            "Scenario Comparison for detailed results."
        )

    st.divider()

    st.subheader("Simulation History")

    runs = get_simulation_runs()

    if runs:

        st.dataframe(
            runs,
            hide_index=True,
            use_container_width=True
        )

    else:

        st.info("No simulation history available.")
