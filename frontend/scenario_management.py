
import streamlit as st

from config.settings import (
    get_drone_models,
    get_environments
)

from backend.validation import validate_scenario

from backend.scenario_manager import (
    save_scenario,
    delete_scenario
)

from database.repositories import get_scenarios
from database.schema import initialize_database


def show_scenario_management():

    initialize_database()

    st.header("Scenario Management")

    drones = get_drone_models()
    environments = get_environments()

    records = get_scenarios()

    options = {
        record["id"]: record
        for record in records
    }

    selected = st.selectbox(
        "Create or Edit Scenario",
        options=[None] + list(options),
        format_func=lambda value: (
            "Create New Scenario"
            if value is None
            else options[value]["name"]
        )
    )

    existing = (
        options[selected]["configuration"]
        if selected is not None
        else {}
    )

    drone_ids = list(drones)
    environment_ids = list(environments)

    drone_default = existing.get(
        "drone_model",
        st.session_state.get("drone_model", "quadcopter")
    )

    environment_default = existing.get(
        "environment",
        st.session_state.get("environment", "open_field")
    )

    with st.form(f"scenario_form_{selected}"):

        name = st.text_input(
            "Scenario Name",
            value=existing.get("name", ""),
            disabled=selected is not None
        )

        drone = st.selectbox(
            "Drone Model",
            drone_ids,
            index=drone_ids.index(drone_default)
            if drone_default in drone_ids else 0,
            format_func=lambda key: drones[key]["name"]
        )

        environment = st.selectbox(
            "Environment",
            environment_ids,
            index=environment_ids.index(environment_default)
            if environment_default in environment_ids else 0,
            format_func=lambda key: environments[key]["name"]
        )

        altitude = st.number_input(
            "Flight Altitude (m)",
            min_value=1.0,
            value=float(existing.get("altitude", 50))
        )

        speed = st.number_input(
            "Flight Speed (m/s)",
            min_value=0.1,
            value=float(existing.get("speed", 5))
        )

        submitted = st.form_submit_button(
            "Save Scenario"
        )

    if submitted:

        scenario = {
            **existing,
            "name": name.strip(),
            "drone_model": drone,
            "environment": environment,
            "altitude": altitude,
            "speed": speed
        }

        errors = validate_scenario(scenario)

        if errors:
            for error in errors:
                st.error(error)

        else:
            save_scenario(scenario)
            st.session_state["scenario_saved"] = True
            st.rerun()

    if st.session_state.pop("scenario_saved", False):
        st.success("Scenario saved successfully")

    st.divider()
    st.subheader("Saved Scenarios")

    if not records:
        st.info("No scenarios available")

    for record in records:

        with st.expander(record["name"]):

            st.json(record["configuration"])

            confirm = st.checkbox(
                "Confirm deletion",
                key=f'confirm_{record["id"]}'
            )

            if st.button(
                "Delete Scenario",
                key=f'delete_{record["id"]}',
                disabled=not confirm
            ):

                delete_scenario(record["id"])
                st.rerun()
