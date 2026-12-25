
import streamlit as st

from database.schema import initialize_database

from config.settings import (
    APP_NAME,
    APP_VERSION,
    DEFAULT_DRONE,
    DEFAULT_ENVIRONMENT
)

from frontend.dashboard import show_dashboard
from frontend.drone_configuration import show_drone_configuration
from frontend.environment_configuration import show_environment_configuration
from frontend.scenario_management import show_scenario_management
from frontend.mission_planner import show_mission_planner
from frontend.simulation_monitor import show_simulation_monitor
from frontend.telemetry_dashboard import show_telemetry_dashboard
from frontend.performance_dashboard import show_performance_dashboard
from frontend.comparison_dashboard import show_comparison_dashboard
from frontend.digital_twin_dashboard import render as show_digital_twin_dashboard
from frontend.python_simulation import show_python_simulation
from frontend.python_analysis import show_python_analysis

# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

st.set_page_config(
    page_title=APP_NAME,
    page_icon="🚁",
    layout="wide"
)

# ==========================================
# DATABASE INITIALIZATION
# ==========================================

initialize_database()

# ==========================================
# SESSION STATE
# ==========================================

if "drone_model" not in st.session_state:
    st.session_state["drone_model"] = DEFAULT_DRONE

if "environment" not in st.session_state:
    st.session_state["environment"] = DEFAULT_ENVIRONMENT

# ==========================================
# APPLICATION HEADER
# ==========================================

st.markdown(
    """<div style="border:1px solid #29465c;border-radius:16px;padding:20px 24px;
    background:linear-gradient(110deg,#13283a,#0c1726);margin-bottom:12px">
    <div style="font-size:12px;letter-spacing:3px;color:#33D7B0">AEROTWIN / UAV SIMULATION</div>
    <div style="font-size:34px;font-weight:700;color:#E4EDF5">Mission Operations Platform</div>
    </div>""",
    unsafe_allow_html=True
)

st.caption(
    "Virtual Drone Testing and Intelligent Simulation Platform"
)

# ==========================================
# APPLICATION MODULES
# ==========================================

PAGES = {
    "Dashboard": show_dashboard,

    "Drone Configuration": show_drone_configuration,

    "Environment Configuration": show_environment_configuration,

    "Scenario Management": show_scenario_management,

    "Mission Planner": show_mission_planner,

    "Mission Control · Live": show_python_simulation,

    "Intelligent Flight Experiments": show_python_analysis,

    "Simulation Monitor": show_simulation_monitor,

    "Telemetry": show_telemetry_dashboard,

    "Performance Analysis": show_performance_dashboard,

    "Scenario Comparison": show_comparison_dashboard,

    "Digital Twin & Intelligence": show_digital_twin_dashboard
}

# ==========================================
# SIDEBAR NAVIGATION
# ==========================================

st.sidebar.title("AeroTwin")
st.sidebar.caption("SIMULATION / MISSION OPERATIONS")

st.sidebar.caption(
    f"Version {APP_VERSION} | Prototype"
)

page = st.sidebar.radio(
    "Select Module",
    options=list(PAGES.keys())
)

# ==========================================
# RENDER SELECTED PAGE
# ==========================================

PAGES[page]()

# ==========================================
# SIDEBAR SYSTEM STATUS
# ==========================================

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

st.sidebar.divider()

st.sidebar.caption(
    "AeroTwin | Intelligent UAV Simulation"
)
