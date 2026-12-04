
import streamlit as st
import pandas as pd

from database.repositories import (
    get_simulation_runs,
    get_performance_results
)


def show_performance_dashboard():

    st.header("Flight Performance Analysis")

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

    results = get_performance_results(run_id)

    if not results:
        st.warning(
            "Performance analysis is not available "
            "for this simulation run."
        )
        return

    result = results[-1]

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Mission Completion",
        f'{result["mission_completion"]:.2f}%'
    )

    col2.metric(
        "Average Altitude",
        f'{result["average_altitude"]:.2f} m'
    )

    col3.metric(
        "Altitude Deviation",
        f'{result["altitude_stability"]:.2f} m'
    )

    col4.metric(
        "Flight Distance",
        f'{result["path_length"]:.2f} m'
    )

    st.subheader("Mission Completion")

    completion = result["mission_completion"]

    st.progress(
        min(1.0, max(0.0, completion / 100))
    )

    if completion >= 100:
        st.success("All mission waypoints completed.")

    else:
        st.warning("Mission completion is below 100%.")

    st.subheader("Performance Records")

    df = pd.DataFrame(results)

    st.dataframe(
        df,
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        "Download Performance Report",
        data=df.to_csv(index=False),
        file_name=f"performance_run_{run_id}.csv",
        mime="text/csv"
    )
