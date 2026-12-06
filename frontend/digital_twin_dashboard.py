import math

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from database.repositories import (
    get_simulation_runs,
    get_telemetry,
    get_flight_analysis,
)

from intelligence.digital_twin import DigitalTwin
from intelligence.flight_assessment import assess_flight
from intelligence.fault_injector import FaultInjector
from reports.report_generator import generate_flight_report

def render():

    st.title("Digital Twin & Intelligence")

    st.caption(
        "Recorded flight reconstruction, anomaly analysis "
        "and offline fault simulation."
    )

    runs = [
        run for run in get_simulation_runs()
        if run["status"] == "Completed"
        and get_flight_analysis(run["id"]) is not None
    ]

    if not runs:
        st.info("No analyzed simulation runs available.")
        return

    selected = st.selectbox(
        "Select recorded simulation",
        runs,
        format_func=lambda run: (
            f'Run {run["id"]} - {run["scenario_name"]}'
        ),
    )

    run_id = selected["id"]
    records = get_telemetry(run_id)
    metrics = get_flight_analysis(run_id)

    if len(records) < 2:
        st.warning("Insufficient telemetry.")
        return

    try:
        states = DigitalTwin().reconstruct(records)
        assessment = assess_flight(records, metrics)
    except (ValueError, KeyError) as error:
        st.error(str(error))
        return

    df = pd.DataFrame(states)

    lat0 = df["latitude"].iloc[0]
    lon0 = df["longitude"].iloc[0]

    df["north"] = (
        df["latitude"] - lat0
    ) * 111320

    df["east"] = (
        df["longitude"] - lon0
    ) * 111320 * math.cos(math.radians(lat0))

    replay_tab, analysis_tab, fault_tab, report_tab = st.tabs([
        "Digital Twin",
        "Intelligent Analysis",
        "Fault Injection",
        "Flight Report",
    ])

    with replay_tab:

        frame = st.slider(
            "Replay frame",
            0,
            len(states) - 1,
            len(states) - 1,
            key=f"twin_frame_{run_id}",
        )

        state = states[frame]
        point = df.iloc[frame]

        a, b, c, d = st.columns(4)

        a.metric(
            "Altitude",
            f'{state["altitude"]:.2f} m',
        )

        b.metric(
            "Battery",
            f'{state["battery"]:.1f}%',
        )

        speed = state["vertical_speed"]

        c.metric(
            "Vertical speed",
            f"{speed:.2f} m/s"
            if speed is not None else "N/A",
        )

        d.metric(
            "Elapsed time",
            f'{state["elapsed_time"]:.1f} s',
        )

        fig = go.Figure()

        fig.add_trace(go.Scatter3d(
            x=df["east"],
            y=df["north"],
            z=df["altitude"],
            mode="lines",
            name="Recorded trajectory",
            line=dict(color="#64748b", width=4),
        ))

        fig.add_trace(go.Scatter3d(
            x=df["east"].iloc[:frame + 1],
            y=df["north"].iloc[:frame + 1],
            z=df["altitude"].iloc[:frame + 1],
            mode="lines",
            name="Replay trajectory",
            line=dict(color="#2563eb", width=6),
        ))

        fig.add_trace(go.Scatter3d(
            x=[point["east"]],
            y=[point["north"]],
            z=[point["altitude"]],
            mode="markers",
            name="Drone position",
            marker=dict(
                size=7,
                color="#ef4444",
                symbol="diamond",
            ),
        ))

        fig.update_layout(
            height=500,
            scene=dict(
                xaxis_title="East (m)",
                yaxis_title="North (m)",
                zaxis_title="Relative altitude (m)",
                aspectmode="data",
            ),
            margin=dict(l=0, r=0, t=20, b=0),
        )

        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Flight profile")

        st.line_chart(
            df.set_index("elapsed_time")["altitude"]
        )

        st.caption(
            "Position reconstructed from recorded telemetry. "
            "Horizontal coordinates use a local approximation."
        )

    with analysis_tab:

        status = assessment["status"]

        if status == "Critical":
            st.error("Flight assessment: Critical")

        elif status == "Needs Review":
            st.warning("Flight assessment: Needs Review")

        else:
            st.success("Flight assessment: Nominal")

        a, b, c = st.columns(3)

        a.metric(
            "Total events",
            assessment["total_events"],
        )

        b.metric(
            "Warnings",
            assessment["warning_events"],
        )

        c.metric(
            "Critical events",
            assessment["critical_events"],
        )

        st.subheader("Recommendations")

        for recommendation in assessment["recommendations"]:
            st.write("- " + recommendation)

        st.subheader("Detected anomaly events")

        if assessment["events"]:
            st.dataframe(
                pd.DataFrame(assessment["events"]),
                use_container_width=True,
            )
        else:
            st.info("No configured anomaly rules triggered.")

        st.caption(
            "Explainable rule-based assessment, "
            "not a real-world safety certification."
        )

    with fault_tab:

        st.warning(
            "Offline synthetic testing only. "
            "Original telemetry and the active simulator "
            "are not modified."
        )

        fault = st.selectbox(
            "Fault type",
            FaultInjector.SUPPORTED_FAULTS,
        )

        minimum_index = 1 if fault == "telemetry_gap" else 0

        start = st.slider(
            "Fault start frame",
            minimum_index,
            len(records) - 1,
            max(minimum_index, len(records) // 2),
            key=f"fault_start_{run_id}_{fault}",
        )

        unit = {
            "battery_drop": "percentage points",
            "altitude_spike": "metres",
            "altitude_drop": "metres",
            "telemetry_gap": "seconds",
        }[fault]

        magnitude = st.number_input(
            f"Fault magnitude ({unit})",
            min_value=0.1,
            max_value=200.0,
            value=80.0 if fault == "battery_drop" else 10.0,
            key=f"magnitude_{fault}",
        )

        duration = 1

        if fault != "telemetry_gap":
            duration = st.number_input(
                "Duration (samples)",
                min_value=1,
                max_value=len(records),
                value=min(10, len(records)),
                step=1,
            )

        if st.button("Analyze synthetic fault"):

            modified = FaultInjector().inject(
                records,
                fault,
                start_index=start,
                magnitude=magnitude,
                duration=int(duration),
            )

            synthetic = assess_flight(modified, metrics)

            st.subheader("Synthetic anomaly results")

            a, b = st.columns(2)

            a.metric(
                "Original events",
                assessment["total_events"],
            )

            b.metric(
                "Synthetic events",
                synthetic["total_events"],
            )

            if synthetic["events"]:
                st.dataframe(
                    pd.DataFrame(synthetic["events"]),
                    use_container_width=True,
                )
            else:
                st.info(
                    "The injected fault did not trigger "
                    "the configured anomaly rules."
                )

            field = (
                "battery" if fault == "battery_drop"
                else "timestamp" if fault == "telemetry_gap"
                else "altitude"
            )

            comparison = pd.DataFrame({
                "Original": [
                    record[field] for record in records
                ],
                "Synthetic": [
                    record[field] for record in modified
                ],
            })

            st.line_chart(comparison)

            st.caption(
                "Synthetic anomaly counts use modified telemetry. "
                "Flight performance metrics remain those of "
                "the original recorded run."
            )

    with report_tab:

        st.subheader("Download flight analysis report")

        pdf = generate_flight_report(
            run_id,
            selected["scenario_name"],
            metrics,
            assessment,
        )

        st.download_button(
            "Download PDF Report",
            data=pdf,
            file_name=f"aerotwin_flight_{run_id}.pdf",
            mime="application/pdf",
        )

        st.json(metrics)
