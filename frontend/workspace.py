"""Plain-language workflow on top of the original database and physics modules."""
from collections import Counter
from datetime import datetime
import numpy as np
import pandas as pd
import streamlit as st

from backend.flight_job import FlightJob
from backend.route_selection import open_mission, retire_previous_job
from backend.mission_profiles import PROFILES, build_profile
from simulation.weather import WEATHER, LIGHTING
from backend.mission_manager import validate_mission, estimate_mission, create_mission
from backend.python_mission_manager import geographic_to_local, MAX_SIMULATION_DURATION
from database.repositories import get_scenarios, save_scenario, get_missions, get_simulation_runs, get_flight_analysis
from database.python_runs import get_python_run
from config.settings import get_environments
from simulation.drone_models import DRONE_MODELS
from simulation.world_builder import TERRAIN_OPTIONS
from frontend.mission_map import waypoint_editor, flight_map
from frontend.steady_live import render_monitor
from frontend.flight_animation import add_flight_animation
from frontend.python_simulation import add_terrain_mesh
from analysis.python_experiments import analyze_python_telemetry
from reports.report_generator import generate_flight_report
import plotly.graph_objects as go


def go(page):
    st.session_state["workspace_page"] = page


def _all_missions():
    return [(s, m) for s in get_scenarios() for m in get_missions(s["id"])]


def _python_runs():
    runs = []
    for run in get_simulation_runs():
        analysis = get_flight_analysis(run["id"])
        if analysis and analysis["metrics"].get("simulation_backend") == "RotorPy":
            runs.append((run, analysis["metrics"]))
    return runs


def home():
    st.markdown(
        '<section class="hero"><div class="eyebrow">AEROTWIN / FLIGHT LAB</div>'
        '<h1>Plan it.<br>Fly it. Understand it.</h1>'
        '<p>Test a drone mission virtually before flying in the real world. '
        'Choose a route, watch the simulated aircraft, and learn what happened.</p></section>',
        unsafe_allow_html=True,
    )
    a,b,c=st.columns(3)
    with a:
        st.markdown("### Plan a flight")
        st.write("Choose a drone, weather and route. Click on the map to place waypoints.")
        st.button("Plan a mission", type="primary", use_container_width=True, on_click=go,args=("Plan",),key="home_plan")
    with b:
        st.markdown("### Watch it fly")
        st.write("Start a saved mission and follow the aircraft on the live map and 3D view.")
        st.button("Open flight control",use_container_width=True,on_click=go,args=("Fly",),key="home_fly")
    with c:
        st.markdown("### Understand results")
        st.write("Review accuracy, battery estimates, anomalies and comparison reports.")
        st.button("Review flights",use_container_width=True,on_click=go,args=("Results",),key="home_results")
    missions=_all_missions()
    runs=_python_runs()
    st.divider()
    a,b,c=st.columns(3)
    a.metric("Saved missions", len(missions))
    b.metric("Recorded flights", len(runs))
    c.metric("Completed flights", sum(r["status"]=="Completed" for r,_ in runs))
    st.caption("A simulation-only learning and virtual testing platform. No physical drone is connected.")


def _pick(options, default, label, key):
    keys=list(options)
    return st.selectbox(label, keys, index=keys.index(default) if default in keys else 0,
                        format_func=lambda k: options[k], key=key)


def plan():
    st.title("Plan a mission")
    st.caption("Choose a drone and flying conditions, then click at least two points on the map. A waypoint is a location the drone should visit.")
    name=st.text_input("Mission name", placeholder="e.g. Campus route", key="plan_name")
    col1,col2=st.columns(2)
    with col1:
        model=_pick({k:v["name"] for k,v in DRONE_MODELS.items()}, "crazyflie", "Drone", "plan_model")
    with col2:
        terrain=_pick(TERRAIN_OPTIONS,"open_field","Flying area","plan_terrain")
    a,b,c=st.columns(3)
    altitude=a.number_input("Height above ground (m)", min_value=0.5,max_value=120.,value=1.,step=.5,key="plan_altitude")
    wind=b.number_input("Wind (m/s)", min_value=0.,max_value=15.,value=0.,step=.5,key="plan_wind")
    speed=c.number_input("Nominal flight speed (m/s)", min_value=.1,max_value=2.,value=.5,step=.1,key="plan_speed")
    profile = _pick(PROFILES, "waypoint", "Mission type", "plan_profile")
    spacing = 2.
    if profile == "survey":
        st.caption("Click the corners of a convex area in order. The displayed sweep route is generated from your boundary at the selected altitude.")
        spacing=st.number_input("Survey line spacing (m)",min_value=.5,max_value=20.,value=2.,step=.5)
    elif profile == "surveillance":
        st.caption("Click perimeter points in order. The route returns to the first waypoint; no camera or target tracking is simulated.")
    with st.expander("Optional weather and lighting"):
        a,b=st.columns(2)
        with a: weather=_pick(WEATHER,"clear","Weather","plan_weather")
        with b: lighting=_pick(LIGHTING,"day","Lighting","plan_lighting")
        st.caption("Rain is represented by a simplified wind disturbance. Lighting changes the visualization, not vehicle physics.")
    selected_points=waypoint_editor("new_plan", altitude, show_altitude=False)
    try:
        points=build_profile(selected_points, profile, spacing)
    except ValueError as exc:
        points=[]
        if len(selected_points)>=2: st.info(str(exc))
    if profile!="waypoint" and points:
        with st.expander("Preview generated flight route",expanded=True):
            st.plotly_chart(flight_map(points),use_container_width=True,key="profile_preview")
            st.caption("This route is derived only from your selected boundary. Review before saving.")
    if len(points)<2:
        st.info(("Select at least two points" if profile=="waypoint" else "Select at least three boundary points")+" to continue. For a quick first flight, make a short 8–10 metre route.")
    else:
        scenario={"name":name.strip() or "Untitled mission", "drone_model":"quadcopter",
                  "environment":terrain if terrain in get_environments() else "open_field",
                  "altitude":altitude,"speed":speed,"physics_model":model,"simulation_terrain":terrain,"wind_speed":wind,
                  "mission_profile":profile,"weather":weather,"lighting":lighting}
        errors=validate_mission(scenario, points)
        distance=None
        if not errors:
            local=geographic_to_local(points)
            segments=np.linalg.norm(np.diff(local,axis=0),axis=1)
            distance=float(segments.sum())
            duration=distance/speed+2.
            if np.any(segments<=.1): errors.append("Consecutive waypoints must be more than 0.1 m apart.")
            if duration>MAX_SIMULATION_DURATION: errors.append(f"Route exceeds the {MAX_SIMULATION_DURATION:.0f} second simulation limit.")
            x,y,z=st.columns(3)
            x.metric("Waypoints",len(points));y.metric("Route length",f"{distance:.1f} m");z.metric("Estimated flight time",f"{duration:.1f} s")
            if duration>60: st.warning("This flight may take several minutes to compute. Short routes are better for a live demo.")
            if not estimate_mission(scenario,points)["within_endurance"]:
                errors.append("The route exceeds the estimated endurance limit.")
        for error in errors: st.error(error)
        if st.button("Save route and open flight control", type="primary", disabled=bool(errors) or not name.strip(),key="save_new_plan"):
            try:
                # Avoid replacing a scenario already associated with historic missions.
                if any(s["name"]==scenario["name"] for s in get_scenarios()):
                    scenario["name"]+=datetime.now().strftime(" · %Y%m%d-%H%M%S-%f")
                scenario_id=save_scenario(scenario)
                mission_id=create_mission(scenario_id,scenario,name.strip(),points)
                open_mission(st.session_state, mission_id)
                # Clear the draft after a successful save, not the stored mission.
                st.session_state["route_new_plan_points"]=[]
                st.session_state["route_new_plan_revision"]=st.session_state.get("route_new_plan_revision",0)+1
                st.session_state["route_new_plan_map_epoch"]=st.session_state.get("route_new_plan_map_epoch",0)+1
                st.session_state.pop("route_new_plan_seen_clicks",None)
                go("Fly")
                st.rerun()
            except Exception as exc: st.error(f"Could not save mission: {exc}")
    with st.expander("Previously saved missions"):
        existing=_all_missions()
        if not existing: st.caption("No saved missions yet.")
        for scenario, mission in existing:
            st.write(f'{mission["name"]} · {len(mission["waypoints"])} waypoints')
            if st.button("Open",key=f"open_saved_{mission['id']}"):
                open_mission(st.session_state, mission["id"]);st.rerun()


def fly():
    st.title("Live flight")
    job=retire_previous_job(st.session_state)
    if job is not None:
        status=job.snapshot()["state"]
        if status in ("running","saving"):
            st.caption(f'Flying: {job.mission["name"]}')
            if st.session_state.get("preferred_mission") != job.mission.get("id"):
                st.info("Your newly selected mission is queued for selection after this flight finishes.")
            render_monitor(job, st.session_state.get("flight_tiles", True))
            return
        if status in ("finished","error"):
            st.caption(f'Last flight: {job.mission["name"]}')
            render_monitor(job, st.session_state.get("flight_tiles", True))
            snapshot=job.snapshot()
            a,b=st.columns(2)
            if snapshot["result"] and a.button("Review flight results",type="primary",use_container_width=True):
                st.session_state["preferred_run"]=snapshot["result"]["run_id"];go("Results");st.rerun()
            if b.button("Start another flight",use_container_width=True):
                st.session_state.pop("flight_job",None);st.rerun()
            return
    missions={m["id"]:(s,m) for s,m in _all_missions()}
    if not missions:
        st.info("Save a route before starting a flight.")
        st.button("Plan a mission",type="primary",on_click=go,args=("Plan",))
        return
    ids=list(missions)
    desired=st.session_state.get("preferred_mission")
    def mission_label(mid):
        mission = missions[mid][1]
        origin = mission["waypoints"][0] if mission["waypoints"] else None
        location = f" · {origin['latitude']:.5f}, {origin['longitude']:.5f}" if origin else ""
        return f"{mission['name']} · #{mid}{location}"
    mid=st.selectbox("Choose a saved mission",ids,index=ids.index(desired) if desired in ids else None,
        format_func=mission_label,key=f"fly_selection_{st.session_state.get('mission_selection_epoch',0)}",
        placeholder="Select the route you want to fly")
    if mid is None:
        st.info("Choose a saved mission or plan a new route.")
        st.button("Plan a mission",on_click=go,args=("Plan",))
        return
    record,mission=missions[mid];scenario=record["configuration"]
    if scenario.get("drone_model","quadcopter")!="quadcopter":
        st.warning("This saved route uses a legacy aircraft category. Create a quadcopter mission to run the Python simulator.")
        return
    model=scenario.get("physics_model","crazyflie")
    terrain=scenario.get("simulation_terrain",scenario.get("environment","open_field"))
    speed=float(np.clip(scenario.get("speed",.5),.1,2.))
    wind=float(np.clip(scenario.get("wind_speed",get_environments().get(terrain,{}).get("wind_speed",0.)),0,15))
    weather=scenario.get("weather","clear")
    lighting=scenario.get("lighting","day")
    with st.expander("Change flying conditions (optional)"):
        model=_pick({k:v["name"] for k,v in DRONE_MODELS.items()},model,"Drone",f"fly_model_{mid}")
        terrain=_pick(TERRAIN_OPTIONS,terrain,"Flying area",f"fly_terrain_{mid}")
        wind=st.number_input("Wind (m/s)",0.,15.,wind,.5,key=f"fly_wind_{mid}")
        speed=st.number_input("Nominal speed (m/s)",.1,2.,speed,.1,key=f"fly_speed_{mid}")
        weather=_pick(WEATHER,weather,"Weather",f"fly_weather_{mid}")
        lighting=_pick(LIGHTING,lighting,"Lighting",f"fly_lighting_{mid}")
        rate=st.selectbox("Physics updates per second",[50,100],key=f"fly_rate_{mid}")
        tiles=st.checkbox("Online geographic map",True,key=f"fly_tiles_{mid}")
    if len(mission["waypoints"]) < 2:
        st.error("This saved mission does not have two waypoints. Plan a new route.");return
    origin=mission["waypoints"][0]
    st.caption(f"Mission #{mid} · Start coordinate: {origin['latitude']:.7f}, {origin['longitude']:.7f}")
    local=geographic_to_local(mission["waypoints"])
    distance=float(np.linalg.norm(np.diff(local,axis=0),axis=1).sum())
    duration=distance/speed+2
    a,b,c=st.columns(3)
    a.metric("Route length",f"{distance:.1f} m");b.metric("Estimated flight time",f"{duration:.1f} s");c.metric("Waypoints",len(local))
    st.write(f"{DRONE_MODELS[model]['name']} · {TERRAIN_OPTIONS[terrain]} · wind {wind:.1f} m/s · {PROFILES.get(scenario.get('mission_profile','waypoint'),'Waypoint flight')}")
    st.plotly_chart(flight_map(mission["waypoints"],tiles=tiles),use_container_width=True,key=f"preview_{mid}")
    if duration>60: st.warning("Long routes may take several minutes to calculate.")
    if st.button("Start simulation",type="primary",disabled=duration>MAX_SIMULATION_DURATION):
        options={"model_id":model,"terrain":terrain,"wind_speed":wind,"mission_speed":speed,"sim_rate":rate,"weather":weather,"lighting":lighting}
        st.session_state["preferred_mission"]=mid
        job=FlightJob(scenario,mission,options);st.session_state["flight_job"]=job
        st.session_state["flight_tiles"]=tiles
        job.start();st.rerun()


def results():
    st.title("Flight results")
    runs={r["id"]:(r,m) for r,m in _python_runs()}
    if not runs:
        st.info("Run a mission to generate a flight report.")
        st.button("Open flight control",on_click=go,args=("Fly",))
        return
    ids=list(runs);desired=st.session_state.get("preferred_run")
    selected=st.selectbox("Recorded flight",ids,index=ids.index(desired) if desired in ids else 0,
        format_func=lambda k:runs[k][0]["scenario_name"],key=f"result_selection_{desired}")
    run,metrics=runs[selected];details=get_python_run(selected)
    if details is None: st.warning("Detailed flight records are unavailable.");return
    df=pd.DataFrame(details["telemetry"])
    if df.empty: st.warning("No flight samples saved.");return
    a,b,c,d=st.columns(4)
    a.metric("Waypoints reached",f'{metrics["mission_completion"]:.1f}%')
    b.metric("Average tracking error (RMSE)",f'{metrics["tracking_rmse"]:.3f} m')
    c.metric("Distance flown",f'{metrics["path_length"]:.2f} m')
    d.metric("Battery used (estimate)",f'{metrics["battery_consumption"]:.1f}%')
    st.caption(f"{run['status']} · {metrics.get('physics_model','Unknown model')} · {metrics.get('terrain','Terrain not recorded')}")
    with st.expander("More performance measurements"):
        a,b,c=st.columns(3)
        a.metric("Final position error", f"{metrics['final_position_error']:.3f} m")
        b.metric("Height variation (stability)", f"{metrics['altitude_stability']:.3f} m")
        load=metrics.get("estimated_hover_load_seconds")
        c.metric("Energy proxy", f"{load:.1f} hover-s" if load is not None else "Not recorded")
        st.caption("Energy proxy measures equivalent hover-load seconds, not electrical joules.")
    route=details["mission"]["waypoints"]
    path=df[["x","y","altitude"]].to_numpy()
    stride=max(1,len(path)//500);idx=np.unique(np.r_[np.arange(0,len(path),stride),len(path)-1])
    map_tab,telemetry_tab,report_tab=st.tabs(["Flight path","Telemetry","Assessment & report"])
    with map_tab:
        st.plotly_chart(flight_map(route,path[idx]),use_container_width=True,key=f"result_map_{selected}")
        if st.checkbox("Show 3D replay",value=False,key=f"replay_{selected}"):
            fig=go.Figure();add_terrain_mesh(fig,metrics.get("obstacles",[]))
            planned=geographic_to_local(route)
            fig.add_trace(go.Scatter3d(x=planned[:,0],y=planned[:,1],z=planned[:,2],mode="lines+markers",name="Planned"))
            fig.add_trace(go.Scatter3d(x=df.x,y=df.y,z=df.altitude,mode="lines",name="Actual"))
            fig.update_layout(template="plotly_dark",height=500,scene=dict(aspectmode="data"))
            try: fig=add_flight_animation(fig,df,metrics.get("model_id","crazyflie"),max_frames=100)
            except ValueError as exc: st.warning(str(exc))
            st.plotly_chart(fig,use_container_width=True,key=f"replay_plot_{selected}")
    with telemetry_tab:
        st.caption("Height is measured above the simulated ground. Tracking error is the distance from the requested path.")
        indexed=df.set_index("timestamp")
        for cols in (["altitude","target_z"],["speed"],["tracking_error"],["battery"]):
            if all(c in indexed for c in cols): st.line_chart(indexed[cols])
        with st.expander("Advanced attitude, velocity and motor telemetry"):
            cols=[c for c in indexed if c in ("roll","pitch","yaw","vx","vy","vz","angular_velocity_x","angular_velocity_y","angular_velocity_z") or c.startswith("motor_")]
            if cols: st.line_chart(indexed[cols])
            st.dataframe(df,use_container_width=True,hide_index=True)
        st.download_button("Download telemetry (CSV)",df.to_csv(index=False),f"flight_{selected}.csv","text/csv")
    with report_tab:
        summary=analyze_python_telemetry(details["telemetry"])
        events=summary["events"];status="Review required" if events or run["status"]!="Completed" else "Nominal"
        st.write(f"Assessment: **{status}**")
        a,b=st.columns(2);a.metric("Critical alerts",summary["critical_events"]);b.metric("Warnings",summary["warning_events"])
        counts=dict(Counter(e["code"] for e in events))
        if counts: st.dataframe([{"Alert":k,"Count":v} for k,v in counts.items()],hide_index=True,use_container_width=True)
        else: st.success("No configured rules triggered.")
        report=generate_flight_report(selected,run["scenario_name"],metrics,{"status":status,"method":"Simulated telemetry rule assessment","critical_events":summary["critical_events"],"warning_events":summary["warning_events"],"total_events":len(events),"event_counts":counts,"recommendations":["Review mission accuracy and flight alerts. Battery consumption is estimated."]}, planned_path=geographic_to_local(route), actual_path=path[idx])
        st.download_button("Download flight report (PDF)",report,f"flight_{selected}.pdf","application/pdf",type="primary")
        st.caption("These results describe a virtual flight, not a real aircraft or safety certification.")
