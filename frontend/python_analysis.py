
import streamlit as st
import pandas as pd
from reports.report_generator import generate_comparison_report

from database.repositories import (
    get_simulation_runs,
    get_flight_analysis
)

from database.python_runs import get_python_run

from analysis.python_experiments import (
    analyze_python_telemetry,
    evaluate_fault_detection
)


def show_python_analysis():

    st.header("Intelligent Flight Experiments")

    runs = get_simulation_runs()

    available = {}

    for run in runs:

        analysis = get_flight_analysis(run["id"])

        if not analysis:
            continue

        metrics = analysis["metrics"]

        if metrics.get("simulation_backend") == "RotorPy":

            available[run["id"]] = {
                "run": run,
                "metrics": metrics
            }

    if not available:
        st.warning(
            "Execute and save a Python simulation first."
        )
        return

    selected_id = st.selectbox(
        "Select Python Simulation",
        list(available.keys()),
        format_func=lambda run_id: (
            f'Run {run_id} - '
            f'{available[run_id]["run"]["scenario_name"]}'
        )
    )

    details = get_python_run(selected_id)

    if details is None:
        st.error("Detailed telemetry unavailable.")
        return

    records = details["telemetry"]

    if len(records) < 2:
        st.error("Insufficient telemetry.")
        return

    anomaly_tab, fault_tab, comparison_tab = st.tabs([
        "Anomaly Detection",
        "Fault Injection & Validation",
        "Scenario Comparison"
    ])

    # ==========================================
    # ANOMALY DETECTION
    # ==========================================

    with anomaly_tab:

        analysis = analyze_python_telemetry(records)

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Events",
            analysis["total_events"]
        )

        col2.metric(
            "Critical Events",
            analysis["critical_events"]
        )

        col3.metric(
            "Warnings",
            analysis["warning_events"]
        )

        if analysis["total_events"] == 0:
            st.success("No configured anomalies detected")
        else:
            st.warning("Flight anomalies detected")

        st.metric(
            "Maximum Tracking Error",
            f'{analysis["maximum_tracking_error"]:.4f} m'
        )

        if analysis["events"]:

            st.dataframe(
                pd.DataFrame(analysis["events"]),
                use_container_width=True
            )

        st.caption(
            "Explainable rule-based analysis of "
            "simulation telemetry."
        )

    # ==========================================
    # FAULT INJECTION
    # ==========================================

    with fault_tab:

        st.warning(
            "Offline synthetic sensor-data faults. "
            "Original records and drone dynamics "
            "are not modified."
        )

        fault_type = st.selectbox(
            "Select Fault",
            ["battery_drop", "altitude_spike"]
        )

        start_index = st.slider(
            "Fault Start Sample",
            min_value=0,
            max_value=len(records) - 1,
            value=len(records) // 2
        )

        duration = st.number_input(
            "Fault Duration (samples)",
            min_value=1,
            max_value=len(records) - start_index,
            value=min(
                20,
                len(records) - start_index
            )
        )

        if st.button("Evaluate Fault Detection"):

            result = evaluate_fault_detection(
                records=records,
                fault_type=fault_type,
                start_index=start_index,
                duration=int(duration)
            )

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Precision",
                f'{result["precision"] * 100:.2f}%'
            )

            col2.metric(
                "Recall",
                f'{result["recall"] * 100:.2f}%'
            )

            col3.metric(
                "F1 Score",
                f'{result["f1_score"]:.3f}'
            )

            confusion = pd.DataFrame(
                [
                    [
                        result["true_positives"],
                        result["false_negatives"]
                    ],
                    [
                        result["false_positives"],
                        result["true_negatives"]
                    ]
                ],
                index=[
                    "Actual Fault",
                    "Actual Normal"
                ],
                columns=[
                    "Predicted Fault",
                    "Predicted Normal"
                ]
            )

            st.subheader("Confusion Matrix")
            st.dataframe(confusion)

            field = (
                "battery"
                if fault_type == "battery_drop"
                else "altitude"
            )

            plot_data = pd.DataFrame({
                "timestamp": [
                    row["timestamp"]
                    for row in records
                ],
                "Original": [
                    row[field]
                    for row in records
                ],
                "Fault Injected": [
                    row[field]
                    for row in result["modified_telemetry"]
                ]
            })

            st.subheader("Original vs Fault Injected")

            st.line_chart(
                plot_data.set_index("timestamp")
            )

            st.caption(
                "Metrics evaluate the selected detector "
                "against deliberately injected faults."
            )

    # ==========================================
    # SCENARIO COMPARISON
    # ==========================================

    with comparison_tab:

        st.subheader("Comparative Flight Analysis")

        selected_runs = st.multiselect(
            "Select Runs to Compare",
            options=list(available.keys()),
            default=list(available.keys())[:2],
            format_func=lambda run_id:
                f"Run {run_id}"
        )

        if len(selected_runs) < 2:
            st.info("Select at least two simulation runs.")
            return

        rows = []
        signatures = []

        for run_id in selected_runs:

            entry = available[run_id]
            metrics = entry["metrics"]

            run_details = get_python_run(run_id)

            if run_details is None:
                continue

            signatures.append((
                run_details["mission"]["waypoints"],
                metrics["mission_speed"],
                metrics["physics_model"],
                metrics.get("terrain", "legacy"),
                metrics.get("sim_rate", "legacy"),
                metrics.get("weather","legacy"),
                metrics.get("lighting","legacy")
            ))

            alerts=analyze_python_telemetry(run_details["telemetry"])
            rows.append({
                "Run": f"Run {run_id}",

                "Status": entry["run"]["status"],
                "Physics Model": metrics["physics_model"],
                "Terrain": metrics.get("terrain", "Not recorded"),
                "Physics Hz": metrics.get("sim_rate", "Not recorded"),
                "Weather": metrics.get("weather", "Not recorded"),
                "Lighting": metrics.get("lighting", "Not recorded"),
                "Critical Alerts": alerts["critical_events"],
                "Warning Alerts": alerts["warning_events"],

                "Wind Speed (m/s)":
                    metrics["wind_speed"],

                "Mission Speed (m/s)":
                    metrics["mission_speed"],

                "Mission Completion (%)":
                    metrics["mission_completion"],

                "Tracking RMSE (m)":
                    metrics["tracking_rmse"],

                "Final Error (m)":
                    metrics["final_position_error"],

                "Flight Distance (m)":
                    metrics["path_length"],

                "Flight Duration (s)":
                    metrics["duration_seconds"],

                "Estimated Battery Used (pp)":
                    metrics["battery_consumption"]
            })

        if len(rows) < 2:
            st.warning("Insufficient detailed run data.")
            return

        if any(
            signature != signatures[0]
            for signature in signatures[1:]
        ):
            st.warning(
                "The selected runs have different missions, "
                "speeds, models, terrains, weather, lighting or physics rates. Differences cannot be "
                "attributed solely to wind."
            )

        df = pd.DataFrame(rows)

        st.dataframe(
            df,
            use_container_width=True
        )

        chart_columns = [
            "Mission Completion (%)",
            "Tracking RMSE (m)",
            "Final Error (m)",
            "Estimated Battery Used (pp)"
        ]

        for column in chart_columns:

            st.subheader(column)

            st.bar_chart(
                df.set_index("Run")[column]
            )

        st.download_button(
            "Download Comparison CSV",
            data=df.to_csv(index=False),
            file_name="aerotwin_experiment_comparison.csv",
            mime="text/csv"
        )


        st.download_button(
            "Download Comparison PDF", data=generate_comparison_report(rows),
            file_name="aerotwin_comparison.pdf", mime="application/pdf"
        )
