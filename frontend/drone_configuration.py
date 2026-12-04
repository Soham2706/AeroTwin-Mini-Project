
import streamlit as st

from config.settings import get_drone_models


def show_drone_configuration():

    st.header("Drone Configuration")

    models = get_drone_models()

    selected = st.selectbox(
        "Select Drone Model",
        options=list(models.keys()),
        format_func=lambda key: models[key]["name"]
    )

    drone = models[selected]

    st.session_state["drone_model"] = selected

    st.subheader("Drone Specifications")

    col1, col2, col3 = st.columns(3)

    col1.metric("Motors", drone["motors"])
    col2.metric("Mass", f'{drone["mass_kg"]} kg')
    col3.metric("Type", drone["type"])

    col4, col5, col6 = st.columns(3)

    col4.metric(
        "Maximum Speed",
        f'{drone["max_speed"]} m/s'
    )

    col5.metric(
        "Maximum Altitude",
        f'{drone["max_altitude"]} m'
    )

    col6.metric(
        "Flight Time",
        f'{drone["flight_time_minutes"]} min'
    )

    st.metric(
        "Battery Capacity",
        f'{drone["battery_capacity_mah"]} mAh'
    )

    st.success(f'Selected: {drone["name"]}')

    return selected
