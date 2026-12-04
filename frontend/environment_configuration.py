
import streamlit as st

from config.settings import get_environments


def show_environment_configuration():

    st.header("Environment Configuration")

    environments = get_environments()

    selected = st.selectbox(
        "Select Simulation Environment",
        options=list(environments.keys()),
        format_func=lambda key: environments[key]["name"]
    )

    environment = environments[selected]

    st.session_state["environment"] = selected

    st.subheader("Environmental Conditions")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Wind Speed",
        f'{environment["wind_speed"]} m/s'
    )

    col2.metric(
        "Temperature",
        f'{environment["temperature"]} °C'
    )

    col3.metric(
        "Visibility",
        f'{environment["visibility"]} m'
    )

    st.write("Terrain:", environment["terrain"])

    st.write(
        "Obstacle Density:",
        environment["obstacle_density"]
    )

    st.success(f'Selected: {environment["name"]}')

    return selected
