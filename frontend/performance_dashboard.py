import streamlit as st
import pandas as pd

from database.repositories import (
    get_simulation_runs,
    get_performance_results,
    get_flight_analysis,
    get_telemetry
)


def show_recorded_flight_analysis(run_id, analysis):

    metrics = analysis["metrics"]

    st.subheader("Recorded Flight Performance")

    st.caption(
        "Calculated from recorded simulation telemetry."
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Recording Duration",
        f'{metrics["duration_seconds"]:.2f} s'
    )

    col2.metric(
        "Telemetry Samples",
        metrics["sample_count"]
    )

    col3.metric(
        "Sampling Rate",
        f'{metrics["sampling_rate_hz"]:.2f} Hz'
    )

    col4.metric(
        "Flight Distance",
        f'{metrics["path_length"]:.2f} m'
    )

    st.subheader("Altitude Performance")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Target Altitude",
        f'{metrics["target_altitude"]:.2f} m'
    )

    col2.metric(
        "Average Altitude",
        f'{metrics["average_altitude"]:.2f} m'
    )

    col3.metric(
        "Maximum Altitude",
        f'{metrics["maximum_altitude"]:.3f} m'
    )

    col4.metric(
        "Overall Altitude Deviation",
        f'{metrics["altitude_stability"]:.3f} m'
    )

    if metrics["target_reached"]:

        st.success("Target altitude band reached.")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Target-Band Mean",
            f'{metrics["target_band_mean"]:.3f} m'
        )

        col2.metric(
            "Target-Band Deviation",
            f'{metrics["target_band_deviation"]:.4f} m'
        )

        col3.metric(
            "Mean Absolute Error",
            f'{metrics["mean_absolute_altitude_error"]:.4f} m'
        )

    else:
        st.warning("Target altitude band was not reached.")

    st.subheader("Battery Performance")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Initial Battery",
        f'{metrics["initial_battery"]:.1f}%'
    )

    col2.metric(
        "Final Battery",
        f'{metrics["final_battery"]:.1f}%'
    )

    col3.metric(
        "Battery Decrease",
        f'{metrics["battery_consumption"]:.1f} pp'
    )

    st.caption("pp = percentage points")

    st.subheader("Telemetry Quality")

    col1, col2 = st.columns(2)

    col1.metric(
        "Minimum Sample Interval",
        f'{metrics["minimum_sample_interval"]:.3f} s'
    )

    col2.metric(
        "Maximum Sample Interval",
        f'{metrics["maximum_sample_interval"]:.3f} s'
    )

    records = get_telemetry(run_id)

    if records:

        df = pd.DataFrame(records)

        df["elapsed_time"] = (
            df["timestamp"] - df["timestamp"].iloc[0]
        )

        df["target_altitude"] = metrics["target_altitude"]

        st.subheader("Altitude Tracking")

        st.line_chart(
            df,
            x="elapsed_time",
            y=["altitude", "target_altitude"]
        )

        st.subheader("Battery Consumption")

        st.line_chart(
            df,
            x="elapsed_time",
            y="battery"
        )

    st.subheader("Detailed Flight Metrics")

    metrics_df = pd.DataFrame([
        {"Metric": key, "Value": str(value)}
        for key, value in metrics.items()
    ])

    st.dataframe(
        metrics_df,
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        "Download Flight Analysis",
        data=pd.DataFrame([metrics]).to_csv(index=False),
        file_name=f"flight_analysis_run_{run_id}.csv",
        mime="text/csv"
    )


def show_mission_performance(run_id, results):

    result = results[0]

    st.subheader("Mission Performance")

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

    completion = result["mission_completion"]

    st.progress(
        min(1.0, max(0.0, completion / 100))
    )

    if completion >= 100:
        st.success("All mission waypoints completed.")
    else:
        st.warning("Mission completion is below 100%.")

    df = pd.DataFrame(results)

    st.dataframe(
        df,
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        "Download Mission Performance",
        data=df.to_csv(index=False),
        file_name=f"performance_run_{run_id}.csv",
        mime="text/csv"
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

    flight_analysis = get_flight_analysis(run_id)

    mission_results = get_performance_results(run_id)

    if not flight_analysis and not mission_results:

        st.warning(
            "Performance analysis is not available "
            "for this simulation run."
        )

        return

    if flight_analysis:
        show_recorded_flight_analysis(
            run_id,
            flight_analysis
        )

    if mission_results:
        show_mission_performance(
            run_id,
            mission_results
        )
