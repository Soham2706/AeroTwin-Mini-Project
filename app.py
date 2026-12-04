
import streamlit as st

from database.schema import initialize_database

from database.repositories import (
    get_scenarios,
    get_simulation_runs
)
from frontend.mission_planner import (
    show_mission_planner
)
from frontend.drone_configuration import (
    show_drone_configuration
)

from frontend.environment_configuration import (
    show_environment_configuration
)

from frontend.scenario_management import (
    show_scenario_management
)


st.set_page_config(
    page_title="AeroTwin",
    page_icon="🚁",
    layout="wide"
)

initialize_database()


# Session state

if "drone_model" not in st.session_state:
    st.session_state["drone_model"] = "quadcopter"

if "environment" not in st.session_state:
    st.session_state["environment"] = "open_field"


# Application header

st.title("🚁 AeroTwin")
st.caption(
    "Virtual Drone Testing and Intelligent Simulation Platform"
)


# Sidebar navigation

st.sidebar.title("AeroTwin")
st.sidebar.caption("Version 1.0 — Prototype")

page = st.sidebar.radio(
    "Select Module",
    [
        "Dashboard",
        "Drone Configuration",
        "Environment Configuration",
        "Scenario Management",
        "Mission Planner",
        "Simulation Monitor",
        "Telemetry",
        "Performance Analysis",
        "Scenario Comparison"
    ]
)

st.sidebar.divider()

st.sidebar.success("Database Connected")

st.sidebar.write(
    "Selected Drone:",
    st.session_state["drone_model"]
)

st.sidebar.write(
    "Environment:",
    st.session_state["environment"]
)


# Dashboard

if page == "Dashboard":

    st.header("Project Dashboard")

    scenarios = get_scenarios()
    runs = get_simulation_runs()

    completed = sum(
        run["status"] == "Completed"
        for run in runs
    )

    running = sum(
        run["status"] == "Running"
        for run in runs
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Saved Scenarios", len(scenarios))
    col2.metric("Simulation Runs", len(runs))
    col3.metric("Completed Runs", completed)
    col4.metric("Running Simulations", running)

    st.divider()

    st.subheader("Recent Scenarios")

    if scenarios:

        st.dataframe(
            [
                {
                    "Name": record["name"],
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
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("Create your first simulation scenario.")

    st.subheader("Recent Simulation Runs")

    if runs:

        st.dataframe(
            runs[:5],
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No simulation runs recorded yet.")


# Configuration modules

elif page == "Drone Configuration":

    show_drone_configuration()


elif page == "Environment Configuration":

    show_environment_configuration()


elif page == "Scenario Management":

    show_scenario_management()


# Upcoming modules

# Mission Planner

elif page == "Mission Planner":

    show_mission_planner()


elif page == "Simulation Monitor":

    st.header("Simulation Monitor")
    st.warning("Webots and ArduPilot integration is pending.")


elif page == "Telemetry":

    st.header("Live Telemetry")
    st.info("Waiting for MAVLink integration.")


elif page == "Performance Analysis":

    st.header("Performance Analysis")
    st.info("Performance dashboard integration is pending.")


elif page == "Scenario Comparison":

    st.header("Scenario Comparison")
    st.info("Simulation comparison integration is pending.")
