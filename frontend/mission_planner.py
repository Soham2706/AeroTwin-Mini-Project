
import streamlit as st
import pandas as pd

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

    st.header("Autonomous Mission Planner")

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

    st.subheader("Mission Waypoints")

    st.caption(
        "Add, edit or remove waypoints in the table."
    )

    default_waypoints = pd.DataFrame([
        {
            "latitude": 12.9700,
            "longitude": 77.5900,
            "altitude": float(scenario["altitude"])
        },
        {
            "latitude": 12.9710,
            "longitude": 77.5900,
            "altitude": float(scenario["altitude"])
        },
        {
            "latitude": 12.9710,
            "longitude": 77.5910,
            "altitude": float(scenario["altitude"])
        },
        {
            "latitude": 12.9700,
            "longitude": 77.5910,
            "altitude": float(scenario["altitude"])
        }
    ])

    edited_waypoints = st.data_editor(
        default_waypoints,
        num_rows="dynamic",
        hide_index=True,
        use_container_width=True,
        key=f"waypoints_{scenario_id}",
        column_config={
            "latitude": st.column_config.NumberColumn(
                "Latitude",
                min_value=-90.0,
                max_value=90.0,
                format="%.6f",
                required=True
            ),
            "longitude": st.column_config.NumberColumn(
                "Longitude",
                min_value=-180.0,
                max_value=180.0,
                format="%.6f",
                required=True
            ),
            "altitude": st.column_config.NumberColumn(
                "Altitude (m)",
                min_value=1.0,
                required=True
            )
        }
    )

    waypoints = edited_waypoints.to_dict(
        orient="records"
    )

    errors = validate_mission(
        scenario,
        waypoints
    )

    if errors:

        for error in errors:
            st.error(error)

        return

    st.subheader("Waypoint Map")

    st.map(
        edited_waypoints,
        latitude="latitude",
        longitude="longitude"
    )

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
