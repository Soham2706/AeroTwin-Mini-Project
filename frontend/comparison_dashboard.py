import streamlit as st
import pandas as pd

from database.repositories import (
    get_simulation_runs,
    get_performance_results,
    get_flight_analysis
)


def show_comparison_dashboard():

    st.header("Scenario Comparison")

    mode = st.radio(
        "Comparison Type",
        ["Recorded Flight Analysis", "Mission Performance"],
        horizontal=True
    )

    runs = get_simulation_runs()

    completed_runs = [
        run for run in runs
        if run["status"] == "Completed"
    ]

    available = {}

    for run in completed_runs:

        run_id = run["id"]

        if mode == "Recorded Flight Analysis":

            analysis = get_flight_analysis(run_id)

            if analysis:
                available[run_id] = {
                    "run": run,
                    "metrics": analysis["metrics"]
                }

        else:

            results = get_performance_results(run_id)

            if results:
                available[run_id] = {
                    "run": run,
                    "metrics": results[0]
                }

    st.metric("Available Completed Runs", len(available))

    if len(available) < 2:

        st.info(
            "At least two completed runs with "
            "matching analysis types are required."
        )

        return

    selected = st.multiselect(
        "Select Simulation Runs",
        options=list(available),
        format_func=lambda key: (
            f'Run {key} - '
            f'{available[key]["run"]["scenario_name"]}'
        ),
        default=list(available)[:2],
        key=f"comparison_{mode}"
    )

    if len(selected) < 2:
        st.warning("Select at least two runs.")
        return

    comparison = []

    for run_id in selected:

        entry = available[run_id]
        metrics = entry["metrics"]

        row = {
            "Run": f"Run {run_id}",
            "Scenario": entry["run"]["scenario_name"],
            "Average Altitude (m)":
                metrics["average_altitude"],
            "Overall Altitude Deviation (m)":
                metrics["altitude_stability"],
            "Flight Distance (m)":
                metrics["path_length"]
        }

        if mode == "Recorded Flight Analysis":

            row.update({
                "Duration (s)":
                    metrics["duration_seconds"],
                "Telemetry Samples":
                    metrics["sample_count"],
                "Sampling Rate (Hz)":
                    metrics["sampling_rate_hz"],
                "Target Altitude (m)":
                    metrics["target_altitude"],
                "Target Reached":
                    metrics["target_reached"],
                "Target-Band Deviation (m)":
                    metrics["target_band_deviation"],
                "Mean Altitude Error (m)":
                    metrics["mean_absolute_altitude_error"],
                "Battery Decrease (pp)":
                    metrics["battery_consumption"]
            })

        else:

            row["Mission Completion (%)"] = (
                metrics["mission_completion"]
            )

        comparison.append(row)

    df = pd.DataFrame(comparison)

    st.subheader("Performance Comparison")

    st.dataframe(
        df,
        hide_index=True,
        use_container_width=True
    )

    if mode == "Recorded Flight Analysis":

        st.caption(
            "Compare flights with similar objectives, "
            "durations and operating conditions. "
            "Missing target-band measurements are "
            "not treated as zero."
        )

        chart_metrics = [
            "Duration (s)",
            "Flight Distance (m)",
            "Sampling Rate (Hz)",
            "Target-Band Deviation (m)",
            "Mean Altitude Error (m)",
            "Battery Decrease (pp)"
        ]

    else:

        chart_metrics = [
            "Mission Completion (%)",
            "Average Altitude (m)",
            "Overall Altitude Deviation (m)",
            "Flight Distance (m)"
        ]

    for metric in chart_metrics:

        st.subheader(metric)

        chart_df = df[["Run", metric]].dropna()

        if chart_df.empty:
            st.info("No measurements available.")
            continue

        st.bar_chart(
            chart_df,
            x="Run",
            y=metric
        )

    st.download_button(
        "Download Comparison Report",
        data=df.to_csv(index=False),
        file_name="scenario_comparison.csv",
        mime="text/csv"
    )
