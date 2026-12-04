
import streamlit as st
import pandas as pd

from database.repositories import (
    get_simulation_runs,
    get_performance_results
)


def show_comparison_dashboard():

    st.header("Scenario Comparison")

    runs = get_simulation_runs()

    completed_runs = [
        run for run in runs
        if run["status"] == "Completed"
    ]

    available = {}

    for run in completed_runs:

        results = get_performance_results(run["id"])

        if results:
            available[run["id"]] = {
                "run": run,
                "performance": results[-1]
            }

    if len(available) < 2:

        st.info(
            "At least two completed simulation runs "
            "with performance results are required."
        )
        return

    selected = st.multiselect(
        "Select Simulation Runs",
        options=list(available),
        format_func=lambda key: (
            f'Run {key} - '
            f'{available[key]["run"]["scenario_name"]}'
        ),
        default=list(available)[:2]
    )

    if len(selected) < 2:
        st.warning("Select at least two runs.")
        return

    comparison = []

    for run_id in selected:

        entry = available[run_id]

        result = entry["performance"]

        comparison.append({
            "Run": f"Run {run_id}",
            "Scenario": entry["run"]["scenario_name"],
            "Mission Completion (%)":
                result["mission_completion"],
            "Average Altitude (m)":
                result["average_altitude"],
            "Altitude Deviation (m)":
                result["altitude_stability"],
            "Flight Distance (m)":
                result["path_length"]
        })

    df = pd.DataFrame(comparison)

    st.subheader("Performance Comparison")

    st.dataframe(
        df,
        hide_index=True,
        use_container_width=True
    )

    metrics = [
        "Mission Completion (%)",
        "Average Altitude (m)",
        "Altitude Deviation (m)",
        "Flight Distance (m)"
    ]

    for metric in metrics:

        st.subheader(metric)

        st.bar_chart(
            df,
            x="Run",
            y=metric
        )

    st.download_button(
        "Download Comparison Report",
        data=df.to_csv(index=False),
        file_name="scenario_comparison.csv",
        mime="text/csv"
    )
