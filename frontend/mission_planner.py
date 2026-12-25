
import streamlit as st
from frontend.mission_map import waypoint_editor

from database.repositories import (
    get_scenarios,
    get_missions
)

from backend.mission_manager import (
    validate_mission,
    estimate_mission,
    create_mission
)


def show_mission_planner():

    st.header("Mission Design Studio")

    scenarios = get_scenarios()

    if not scenarios:
        st.warning(
            "Create a scenario before planning a mission."
        )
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

    scenario = scenario_options[
        scenario_id
    ]["configuration"]

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Drone",
        scenario.get("drone_model", "quadcopter")
    )

    col2.metric(
        "Environment",
        scenario.get("environment", "open_field")
    )

    col3.metric(
        "Altitude",
        f'{scenario["altitude"]} m'
    )

    col4.metric(
        "Speed",
        f'{scenario["speed"]} m/s'
    )

    st.divider()

    mission_name = st.text_input(
        "Mission Name",
        value="Test Mission",
        key=f"mission_name_{scenario_id}"
    )

    waypoints = waypoint_editor(scenario_id, scenario["altitude"])

    if len(waypoints) < 2:
        st.info("Select at least two waypoints to estimate and save a mission.")
        show_saved_missions(scenario_id)
        return

    errors = validate_mission(scenario, waypoints)
    if errors:
        for error in errors:
            st.error(error)
        show_saved_missions(scenario_id)
        return

    st.subheader("Mission Estimation")

    estimate = estimate_mission(
        scenario,
        waypoints
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Waypoints",
        estimate["waypoint_count"]
    )

    col2.metric(
        "Distance",
        f'{estimate["distance_m"]:.2f} m'
    )

    col3.metric(
        "Duration",
        f'{estimate["duration_minutes"]:.2f} min'
    )

    col4.metric(
        "Estimated Battery Usage",
        f'{estimate["estimated_battery_usage"]:.2f}%'
    )

    battery_usage = estimate[
        "estimated_battery_usage"
    ]

    st.progress(
        min(1.0, max(0.0, battery_usage / 100))
    )

    if estimate["within_endurance"]:

        st.success(
            "Mission is within estimated endurance limits."
        )

    else:

        st.error(
            "Mission exceeds the estimated battery limit."
        )

    if st.button(
        "Save Mission",
        type="primary",
        disabled=not estimate["within_endurance"]
    ):

        try:

            mission_id = create_mission(
                scenario_id,
                scenario,
                mission_name,
                waypoints
            )

            st.success(
                f"Mission saved successfully. ID: {mission_id}"
            )

        except ValueError as error:

            st.error(str(error))

    show_saved_missions(scenario_id)


def show_saved_missions(scenario_id):

    st.divider()

    st.subheader("Saved Missions")

    missions = get_missions(scenario_id)

    if not missions:

        st.info(
            "No missions saved for this scenario."
        )

    for mission in missions:

        with st.expander(
            f'{mission["name"]} — {mission["status"]}'
        ):

            st.write("Mission ID:", mission["id"])

            st.dataframe(
                mission["waypoints"],
                hide_index=True,
                use_container_width=True
            )

