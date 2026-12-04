
import streamlit as st
import pandas as pd

from database.repositories import (
    get_simulation_runs,
    get_telemetry
)

def show_telemetry_dashboard():

    st.header("Telemetry Dashboard")

    runs = get_simulation_runs()

    if not runs:

        st.info("No simulation runs available.")
        return

    run_options = {
        run["id"]: run
        for run in runs
    }

    run_id = st.selectbox(
        "Select Simulation Run",
        options=list(run_options),
        format_func=lambda key: (
            f'Run {key} - '
            f'{run_options[key]["scenario_name"]}'
        )
    )

    if st.button("Refresh Telemetry"):

        st.rerun()

    records = get_telemetry(run_id)

    if not records:

        st.warning(
            "No telemetry recorded for this run."
        )
        return

    df = pd.DataFrame(records)

    latest = df.iloc[-1]

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Altitude",
        f'{latest["altitude"]:.2f} m'
    )

    col2.metric(
        "Battery",
        f'{latest["battery"]:.2f}%'
    )

    col3.metric(
        "Latitude",
        f'{latest["latitude"]:.6f}'
    )

    col4.metric(
        "Longitude",
        f'{latest["longitude"]:.6f}'
    )

    st.subheader("Flight Position")

    st.map(
        df,
        latitude="latitude",
        longitude="longitude"
    )

    st.subheader("Altitude History")

    st.line_chart(
        df,
        x="timestamp",
        y="altitude"
    )

    st.subheader("Battery History")

    st.line_chart(
        df,
        x="timestamp",
        y="battery"
    )

    st.subheader("Raw Telemetry")

    st.dataframe(
        df,
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        "Download Telemetry CSV",
        data=df.to_csv(index=False),
        file_name=f"telemetry_run_{run_id}.csv",
        mime="text/csv"
    )