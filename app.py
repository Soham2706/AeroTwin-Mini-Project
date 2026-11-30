import streamlit as st
from database.schema import initialize_database

initialize_database()

st.set_page_config(
    page_title="AeroTwin",
    page_icon="🚁",
    layout="wide"
)

st.title("🚁 AeroTwin")
st.subheader("Virtual Testing for Drone Missions")

st.sidebar.title("AeroTwin Navigation")

page = st.sidebar.radio(
    "Select Module",
    [
        "Dashboard",
        "Drone Configuration",
        "Environment Configuration",
        "Mission Planner",
        "Simulation Monitor",
        "Telemetry",
        "Performance Analysis",
        "Scenario Comparison"
    ]
)

if page == "Dashboard":
    st.header("Project Dashboard")

    col1, col2, col3 = st.columns(3)

    col1.metric("Simulation Runs", "0")
    col2.metric("Active Drones", "0")
    col3.metric("Anomaly Alerts", "0")

    st.info(
        "Welcome to AeroTwin. "
        "Simulation integration will be enabled in the next phase."
    )

elif page == "Drone Configuration":
    st.header("Drone Configuration")

    drone = st.selectbox(
        "Select Drone",
        ["Iris Quadcopter", "Custom Quadcopter"]
    )

    battery = st.selectbox(
        "Battery",
        ["3S", "4S", "6S"]
    )

    payload = st.number_input(
        "Payload (kg)",
        min_value=0.0,
        value=0.5
    )

    st.write({
        "Drone": drone,
        "Battery": battery,
        "Payload": payload
    })

elif page == "Environment Configuration":
    st.header("Environment Configuration")

    terrain = st.selectbox(
        "Terrain",
        ["Flatland", "Mountain", "Urban"]
    )

    weather = st.selectbox(
        "Weather",
        ["Clear", "Windy", "Rain"]
    )

    lighting = st.selectbox(
        "Lighting",
        ["Day", "Night"]
    )

elif page == "Mission Planner":
    st.header("Mission Planner")

    mission = st.selectbox(
        "Mission Type",
        ["Waypoint", "Surveillance", "Survey"]
    )

    altitude = st.number_input(
        "Altitude (m)",
        min_value=1,
        value=20
    )

    speed = st.number_input(
        "Speed (m/s)",
        min_value=1,
        value=5
    )

elif page == "Simulation Monitor":
    st.header("Simulation Monitor")
    st.warning("Webots and ArduPilot integration is pending.")

elif page == "Telemetry":
    st.header("Live Telemetry")
    st.info("Waiting for MAVLink connection.")

elif page == "Performance Analysis":
    st.header("Performance Analysis")

elif page == "Scenario Comparison":
    st.header("Scenario Comparison")