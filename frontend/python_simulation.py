from collections import Counter
import numpy as np
import streamlit as st
import plotly.graph_objects as go

from database.repositories import (
    get_scenarios,
    get_missions
)

from frontend.flight_animation import add_flight_animation
from frontend.live_console import LiveFlightConsole
from frontend.mission_map import flight_map
from simulation.world_builder import build_world

from config.settings import get_environments

from simulation.drone_models import DRONE_MODELS
from simulation.world_builder import TERRAIN_OPTIONS

from database.python_runs import save_python_run
from analysis.python_experiments import analyze_python_telemetry
from reports.report_generator import generate_flight_report

from backend.python_mission_manager import (
    PythonMissionManager, geographic_to_local
)


# ==========================================
# 3D TERRAIN VISUALIZATION
# ==========================================

def add_terrain_mesh(fig, obstacles):

    for index, obstacle in enumerate(obstacles):

        xmin, xmax, ymin, ymax, zmin, zmax = (
            obstacle["extents"]
        )

        fig.add_trace(
            go.Mesh3d(
                x=[
                    xmin, xmax, xmax, xmin,
                    xmin, xmax, xmax, xmin
                ],
                y=[
                    ymin, ymin, ymax, ymax,
                    ymin, ymin, ymax, ymax
                ],
                z=[
                    zmin, zmin, zmin, zmin,
                    zmax, zmax, zmax, zmax
                ],

                i=[0, 0, 4, 4, 0, 0, 1, 1, 2, 2, 3, 3],
                j=[1, 2, 5, 6, 1, 5, 2, 6, 3, 7, 0, 4],
                k=[2, 3, 6, 7, 5, 4, 6, 5, 7, 6, 4, 7],

                color=obstacle.get(
                    "color",
                    "#64748B"
                ),

                opacity=0.45,
                flatshading=True,

                name=obstacle.get(
                    "label",
                    f"Obstacle {index + 1}"
                ),

                showlegend=False
            )
        )


# ==========================================
# PYTHON SIMULATION PAGE
# ==========================================

def show_python_simulation():

    st.header("Mission Control")
    st.caption("SIMULATED FLIGHT OPERATIONS  •  RotorPy / SE3 / local physics")

    st.success(
        "RotorPy simulation backend available"
    )

    st.caption(
        "Python-based autonomous drone simulation "
        "with configurable physics models, terrain "
        "and environmental disturbances."
    )

    # ==========================================
    # SCENARIO SELECTION
    # ==========================================

    scenarios = get_scenarios()

    if not scenarios:
        st.warning("Create a scenario first.")
        return

    scenario_options = {
        item["id"]: item
        for item in scenarios
    }

    scenario_id = st.selectbox(
        "Select Scenario",
        options=list(scenario_options),
        format_func=lambda key:
            scenario_options[key]["name"]
    )

    scenario = scenario_options[
        scenario_id
    ]["configuration"]

    # ==========================================
    # MISSION SELECTION
    # ==========================================

    missions = get_missions(scenario_id)

    if not missions:
        st.warning("Create a mission first.")
        return

    mission_options = {
        item["id"]: item
        for item in missions
    }

    mission_id = st.selectbox(
        "Select Mission",
        options=list(mission_options),
        format_func=lambda key:
            mission_options[key]["name"],
        key=f"python_mission_{scenario_id}"
    )

    mission = mission_options[mission_id]
    local = geographic_to_local(mission["waypoints"])
    mission_distance = float(np.linalg.norm(np.diff(local, axis=0), axis=1).sum())
    route1, route2, route3 = st.columns(3)
    route1.metric("Route legs", len(local) - 1)
    route2.metric("Planned distance", f"{mission_distance:.2f} m")
    route3.metric("Saved mission", mission["name"])

    # ==========================================
    # ENVIRONMENT CONFIGURATION
    # ==========================================

    environments = get_environments()

    environment = environments.get(
        scenario.get("environment"),
        {}
    )

    default_wind = float(
        environment.get("wind_speed", 0.0)
    )

    st.subheader("Simulation Configuration")

    # ==========================================
    # DRONE MODEL SELECTION
    # ==========================================

    model_col, terrain_col = st.columns(2)

    model_id = model_col.selectbox(
        "Drone Physics Model",
        options=list(DRONE_MODELS.keys()),
        format_func=lambda key:
            DRONE_MODELS[key]["name"],
        key=f"python_model_{scenario_id}"
    )

    terrain_keys = list(
        TERRAIN_OPTIONS.keys()
    )

    default_terrain = scenario.get(
        "environment",
        "open_field"
    )

    if default_terrain not in terrain_keys:
        default_terrain = "open_field"

    terrain = terrain_col.selectbox(
        "Simulation Terrain",
        options=terrain_keys,
        index=terrain_keys.index(
            default_terrain
        ),
        format_func=lambda key:
            TERRAIN_OPTIONS[key],
        key=f"python_terrain_{scenario_id}"
    )

    # ==========================================
    # DRONE SPECIFICATIONS
    # ==========================================

    selected_model = DRONE_MODELS[model_id]

    parameters = selected_model["parameters"]

    with st.expander(
        "Selected Drone Specifications"
    ):

        spec1, spec2, spec3 = st.columns(3)

        spec1.metric(
            "Drone Model",
            selected_model["name"]
        )

        spec2.metric(
            "Mass",
            f'{parameters["mass"] * 1000:.1f} g'
        )

        spec3.metric(
            "Number of Motors",
            int(parameters["num_rotors"])
        )

        st.write("Flight Controller: SE3")

        st.write("Physics Engine: RotorPy")

    # ==========================================
    # WIND AND SPEED CONFIGURATION
    # ==========================================

    col1, col2 = st.columns(2)

    wind_speed = col1.number_input(
        "Simulation Wind Speed (m/s)",
        min_value=0.0,
        max_value=15.0,
        value=min(
            15.0,
            max(0.0, default_wind)
        ),
        step=0.5,
        key=f"python_wind_{scenario_id}"
    )

    mission_speed = col2.number_input(
        "Simulation Mission Speed (m/s)",
        min_value=0.1,
        max_value=2.0,
        value=min(
            2.0,
            max(
                0.1,
                float(
                    scenario.get("speed", 0.5)
                )
            )
        ),
        step=0.1,
        key=f"python_speed_{scenario_id}"
    )

    st.info(
        "The simulation applies the selected drone "
        "physics model, simplified terrain geometry, "
        "constant wind and nominal mission speed."
    )

    rate_col, tile_col = st.columns(2)
    sim_rate = rate_col.select_slider(
        "Physics frequency (Hz)", options=[50, 100], value=50,
        key=f"physics_rate_{scenario_id}"
    )
    tiles = tile_col.checkbox("Online map tiles", value=True, key=f"map_tiles_{scenario_id}")
    estimated_seconds = mission_distance / mission_speed + 2.0
    st.metric("Estimated simulated duration", f"{estimated_seconds:.1f} s")
    if estimated_seconds > 60:
        st.warning("This route may take several minutes to compute. Use a short route for a live review.")
    with st.expander("Route preview", expanded=False):
        st.plotly_chart(
            flight_map(mission["waypoints"], tiles=tiles),
            use_container_width=True, key=f"route_preview_{mission_id}"
        )

    result_key = (
        f"python_result_{scenario_id}_{mission_id}"
    )

    # ==========================================
    # EXECUTE AUTONOMOUS MISSION
    # ==========================================

    if st.button(
        "Execute Autonomous Mission",
        type="primary"
    ):

        st.session_state.pop(
            result_key,
            None
        )

        try:

            with st.spinner(
                "Executing physics simulation "
                "and storing telemetry..."
            ):

                manager = PythonMissionManager()
                _, obstacles = build_world(local, terrain)
                console = LiveFlightConsole(
                    mission["waypoints"], local, model_id, obstacles,
                    add_terrain_mesh, tiles=tiles
                )

                result = manager.execute(
                    scenario=scenario,
                    mission=mission,
                    wind_speed=wind_speed,
                    mission_speed=mission_speed,
                    model_id=model_id,
                    terrain=terrain,
                    sim_rate=sim_rate,
                    on_frame=console
                )
                console.finish(result)

                # Save simulation results

                run_id, telemetry, metrics = (
                    save_python_run(
                        result=result,
                        scenario=scenario,
                        mission=mission
                    )
                )

                result["run_id"] = run_id
                result["telemetry"] = telemetry
                result["metrics"] = metrics

                st.session_state[
                    result_key
                ] = result

        except Exception as error:

            st.error(
                f"Simulation error: {error}"
            )

            st.exception(error)

    # ==========================================
    # LOAD SIMULATION RESULTS
    # ==========================================

    result = st.session_state.get(
        result_key
    )

    if result is None:
        return

    if (
        "run_id" not in result
        or "model_id" not in result
        or "terrain" not in result
    ):

        st.warning(
            "This result was generated using "
            "an older simulation version. "
            "Execute the mission again."
        )

        return

    # Check whether configuration has changed

    if (
        result["model_id"] != model_id
        or result["terrain"] != terrain
        or result.get("sim_rate", 50) != sim_rate
        or not np.isclose(
            result["wind_speed"],
            wind_speed
        )
        or not np.isclose(
            result["mission_speed"],
            mission_speed
        )
    ):

        st.warning(
            "Simulation configuration has changed. "
            "The results below belong to the "
            "previous execution."
        )

    telemetry = result["telemetry"]

    waypoints = np.asarray(
        result["waypoints"],
        dtype=float
    )

    metrics = result["metrics"]

    # ==========================================
    # MISSION STATUS
    # ==========================================

    if result["completed"]:

        st.success(
            "Autonomous mission completed"
        )

    else:

        st.warning(
            "Mission did not meet "
            "completion criteria"
        )

    # ==========================================
    # SIMULATION METADATA
    # ==========================================

    st.subheader("Simulation Results")

    st.info(
        f'Simulation Run ID: {result["run_id"]}'
    )

    metadata1, metadata2, metadata3 = (
        st.columns(3)
    )

    metadata1.write("**Drone Model**")

    metadata1.write(
        result["physics_model"]
    )

    metadata2.write("**Terrain**")

    metadata2.write(
        TERRAIN_OPTIONS.get(
            result["terrain"],
            result["terrain"]
        )
    )

    metadata3.write(
        "**Simulation Exit Status**"
    )

    metadata3.write(
        result.get(
            "exit_status",
            "Unknown"
        )
    )

    st.caption(
        f'Executed wind: {result["wind_speed"]} m/s | '
        f'Nominal speed: {result["mission_speed"]} m/s'
    )

    # ==========================================
    # PERFORMANCE METRICS
    # ==========================================

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Mission Completion",
        f'{result["completion_rate"]:.1f}%'
    )

    col2.metric(
        "Tracking RMSE",
        f'{result["rmse"]:.4f} m'
    )

    col3.metric(
        "Final Position Error",
        f'{result["final_error"]:.4f} m'
    )

    col4.metric(
        "Telemetry Samples",
        len(telemetry)
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Flight Duration",
        f'{result["duration"]:.2f} s'
    )

    col2.metric(
        "Flight Distance",
        f'{result["path_length"]:.2f} m'
    )

    col3.metric(
        "Average Altitude",
        f'{metrics["average_altitude"]:.2f} m'
    )

    col4.metric(
        "Estimated Battery",
        f'{metrics["final_battery"]:.2f}%'
    )

    st.caption(
        "Battery values are estimated using "
        "a simplified rotor-load model."
    )

    # ==========================================
    # WAYPOINT COMPLETION
    # ==========================================

    st.subheader("Waypoint Completion")

    st.progress(
        min(
            1.0,
            max(
                0.0,
                result["completion_rate"] / 100.0
            )
        )
    )

    st.write(
        f'{result["reached_waypoints"]} / '
        f'{result["total_waypoints"]} '
        f'waypoints reached'
    )

    # ==========================================
    # INTERACTIVE 3D FLIGHT SIMULATION
    # ==========================================

    st.subheader("Recorded geographic flight")
    recorded = telemetry[["x", "y", "altitude"]].to_numpy()
    stride = max(1, len(recorded) // 500)
    indices = np.unique(np.r_[np.arange(0, len(recorded), stride), len(recorded)-1])
    st.plotly_chart(
        flight_map(mission["waypoints"], recorded[indices], tiles=tiles),
        use_container_width=True, key=f'recorded_map_{result["run_id"]}'
    )

    st.subheader(
        "Interactive 3D Flight Simulation"
    )

    enable_animation = st.checkbox(
        "Enable Drone Animation",
        value=True,
        key=f'flight_animation_{result["run_id"]}'
    )

    fig = go.Figure()

    # Render terrain geometry

    add_terrain_mesh(
        fig,
        result.get("obstacles", [])
    )

    # Planned trajectory

    fig.add_trace(
        go.Scatter3d(
            x=waypoints[:, 0],
            y=waypoints[:, 1],
            z=waypoints[:, 2],

            mode="markers+lines",

            name="Planned Waypoints",

            marker=dict(
                size=5,
                color="orange"
            ),

            line=dict(
                color="orange",
                dash="dash"
            )
        )
    )

    # Actual flight path

    fig.add_trace(
        go.Scatter3d(
            x=telemetry["x"],
            y=telemetry["y"],
            z=telemetry["altitude"],

            mode="lines",

            name="Actual Flight",

            line=dict(
                color="#00C896",
                width=6
            )
        )
    )

    # Starting position

    fig.add_trace(
        go.Scatter3d(
            x=[telemetry["x"].iloc[0]],
            y=[telemetry["y"].iloc[0]],
            z=[telemetry["altitude"].iloc[0]],

            mode="markers",

            name="Start Position",

            marker=dict(
                size=8,
                color="#3B82F6"
            )
        )
    )

    # Final position

    fig.add_trace(
        go.Scatter3d(
            x=[telemetry["x"].iloc[-1]],
            y=[telemetry["y"].iloc[-1]],
            z=[telemetry["altitude"].iloc[-1]],

            mode="markers",

            name="Final Position",

            marker=dict(
                size=8,
                color=(
                    "#22C55E"
                    if result["completed"]
                    else "#EF4444"
                )
            )
        )
    )

    # Configure 3D scene

    fig.update_layout(
        template="plotly_dark",

        height=650,

        scene=dict(
            xaxis_title="East (m)",

            yaxis_title="North (m)",

            zaxis_title="Altitude (m)",

            aspectmode="data",

            camera=dict(
                eye=dict(
                    x=1.6,
                    y=1.6,
                    z=1.2
                )
            )
        ),

        margin=dict(
            l=0,
            r=0,
            b=0,
            t=30
        )
    )

    # ==========================================
    # ANIMATED DRONE VISUALIZATION
    # ==========================================

    if enable_animation:

        try:

            fig = add_flight_animation(
                fig=fig,
                telemetry=telemetry,
                model_id=result["model_id"],
                max_frames=160
            )

            st.caption(
                "Use Play, Pause, Restart and the "
                "timeline slider to inspect the flight. "
                "Drone geometry is enlarged for "
                "visual clarity."
            )

        except ValueError as error:

            st.warning(
                f"Animation unavailable: {error}"
            )

    st.plotly_chart(
        fig,
        use_container_width=True,
        key=f'flight_visualization_{result["run_id"]}'
    )

    # ==========================================
    # TELEMETRY VISUALIZATION
    # ==========================================

    trajectory_tab, dynamics_tab, energy_tab = (
        st.tabs([
            "Flight Telemetry",
            "Drone Dynamics",
            "Energy & Tracking"
        ])
    )

    indexed_telemetry = telemetry.set_index(
        "timestamp"
    )

    # ==========================================
    # FLIGHT TELEMETRY TAB
    # ==========================================

    with trajectory_tab:

        st.subheader("Altitude Tracking")

        st.line_chart(
            indexed_telemetry[
                ["altitude", "target_z"]
            ]
        )

        st.subheader("Velocity Components")

        st.line_chart(
            indexed_telemetry[
                ["vx", "vy", "vz"]
            ]
        )

        st.subheader("Flight Speed")

        st.line_chart(
            indexed_telemetry[
                ["speed"]
            ]
        )

        st.subheader("Position Tracking")

        st.line_chart(
            indexed_telemetry[
                ["x", "target_x"]
            ]
        )

        st.line_chart(
            indexed_telemetry[
                ["y", "target_y"]
            ]
        )

    # ==========================================
    # DRONE DYNAMICS TAB
    # ==========================================

    with dynamics_tab:

        st.subheader(
            "Drone Attitude (Degrees)"
        )

        st.line_chart(
            indexed_telemetry[
                ["roll", "pitch", "yaw"]
            ]
        )

        st.subheader("Angular Velocity")

        st.line_chart(
            indexed_telemetry[
                [
                    "angular_velocity_x",
                    "angular_velocity_y",
                    "angular_velocity_z"
                ]
            ]
        )

        st.subheader("Motor Speeds (rad/s)")

        motor_columns = [
            column
            for column in telemetry.columns
            if column.startswith("motor_")
            and column.endswith("_rad_s")
        ]

        if motor_columns:

            st.line_chart(
                indexed_telemetry[
                    motor_columns
                ]
            )

        else:

            st.info(
                "Motor speed data unavailable."
            )

        st.subheader("Motor Control Commands")

        command_columns = [
            column
            for column in telemetry.columns
            if column.startswith("motor_")
            and column.endswith("_command")
        ]

        if command_columns:

            st.line_chart(
                indexed_telemetry[
                    command_columns
                ]
            )

        else:

            st.info(
                "Motor commands unavailable."
            )

    # ==========================================
    # ENERGY AND TRACKING TAB
    # ==========================================

    with energy_tab:

        st.subheader(
            "Estimated Battery Level"
        )

        st.line_chart(
            indexed_telemetry[
                ["battery"]
            ]
        )

        st.caption(
            "Estimated battery model, not "
            "measured electrical consumption."
        )

        st.subheader(
            "Trajectory Tracking Error"
        )

        st.line_chart(
            indexed_telemetry[
                ["tracking_error"]
            ]
        )

        col1, col2 = st.columns(2)

        col1.metric(
            "Maximum Tracking Error",

            f'{telemetry["tracking_error"].max():.4f} m'
        )

        col2.metric(
            "Mean Tracking Error",

            f'{telemetry["tracking_error"].mean():.4f} m'
        )

    # ==========================================
    # TELEMETRY TABLE
    # ==========================================

    st.subheader("Recorded Telemetry")

    with st.expander(
        "View Complete Telemetry Data"
    ):

        st.dataframe(
            telemetry,
            use_container_width=True
        )

    # ==========================================
    # DOWNLOAD TELEMETRY
    # ==========================================

    st.download_button(
        label="Download Telemetry CSV",

        data=telemetry.to_csv(
            index=False
        ),

        file_name=(
            f'aerotwin_run_{result["run_id"]}.csv'
        ),

        mime="text/csv"
    )

    with st.expander("Mission report and rule-based assessment"):
        analysis = analyze_python_telemetry(telemetry.to_dict("records"))
        events = analysis["events"]
        assessment = {
            "status": "Critical" if analysis["critical_events"] else (
                "Needs Review" if analysis["warning_events"] or not result["completed"] else "Nominal"
            ),
            "method": "RotorPy telemetry rules; simulated flight only",
            "critical_events": analysis["critical_events"],
            "warning_events": analysis["warning_events"],
            "total_events": analysis["total_events"],
            "event_counts": dict(Counter(e["code"] for e in events)),
            "recommendations": [
                "Review tracking error and simulation exit status before interpreting mission success.",
                "Battery consumption is a simplified estimate, not a measured electrical result.",
            ],
        }
        st.write(f"Assessment: {assessment['status']} • {assessment['total_events']} rule events")
        pdf = generate_flight_report(
            result["run_id"], result["scenario_name"], metrics, assessment
        )
        st.download_button(
            "Download mission report (PDF)", data=pdf,
            file_name=f'aerotwin_mission_{result["run_id"]}.pdf', mime="application/pdf"
        )

    st.success(
        "Simulation results stored "
        "in the SQLite database."
    )
