import streamlit as st
from database.schema import initialize_database
from frontend.workspace import go, home, plan, fly, results
from frontend.python_analysis import show_python_analysis

st.set_page_config(page_title="AeroTwin", page_icon="✈", layout="wide", initial_sidebar_state="collapsed")
initialize_database()
st.session_state.setdefault("workspace_page", "Home")

st.markdown("""
<style>
.block-container{padding-top:2rem;max-width:1250px}
[data-testid="stMetric"]{border:1px solid #273c50;border-radius:12px;padding:14px;background:#101c2a}
[data-testid="stMetricLabel"]{color:#9db2c4}
.hero{padding:3rem 2.3rem;border:1px solid #263b4e;border-radius:15px;
background:radial-gradient(ellipse at 90% 35%,#1d4955 0%,#101f30 35%,#0c1725 74%);
margin:1.1rem 0 1.5rem}
.hero h1{font-size:clamp(2.5rem,5vw,4.8rem);line-height:.99;font-weight:750;letter-spacing:-.05em;margin:.65rem 0 1.1rem}
.hero p{max-width:540px;font-size:1.05rem;line-height:1.6;color:#b9cbd7}
.eyebrow{color:#6ae5d3;font-size:.73rem;letter-spacing:.19em;font-weight:700}
div[data-testid="stButton"] button{border-radius:8px}
</style>
""",unsafe_allow_html=True)

brand, menu = st.columns([1,5], vertical_alignment="center")
with brand:
    st.markdown("### AeroTwin")
with menu:
    labels={"Home":"Home","Plan":"Plan mission","Fly":"Live flight","Results":"Results","Advanced":"Advanced"}
    nav=st.columns([1,1.25,1.2,1,1.1])
    for col,(key,label) in zip(nav,labels.items()):
        with col:
            st.button(label, key="nav_"+key, use_container_width=True,
                      type="primary" if st.session_state["workspace_page"]==key else "secondary",
                      on_click=go,args=(key,))

page=st.session_state["workspace_page"]
job=st.session_state.get("flight_job")
if job and page!="Fly" and job.snapshot()["state"] in ("running","saving"):
    st.info("A virtual flight is still running. Open Live flight to monitor it.")
st.divider()

def advanced():
    st.title("Advanced tools")
    st.caption("Optional tools for repeated experiments, detailed diagnostics and the original MVP. You do not need these to run a normal mission.")
    tools=st.selectbox("Choose a tool",["Compare runs and test anomaly detection","Legacy scenario settings","Legacy drone settings","Legacy environment settings","Legacy simulation monitor (external autopilot)","Legacy telemetry","Legacy performance","Legacy scenario comparison","Digital twin replay","Legacy dashboard"])
    if tools=="Compare runs and test anomaly detection":
        show_python_analysis()
    else:
        if tools=="Legacy scenario settings":
            from frontend.scenario_management import show_scenario_management as call
        elif tools=="Legacy drone settings":
            from frontend.drone_configuration import show_drone_configuration as call
        elif tools=="Legacy environment settings":
            from frontend.environment_configuration import show_environment_configuration as call
        elif tools=="Legacy simulation monitor (external autopilot)":
            from frontend.simulation_monitor import show_simulation_monitor as call
        elif tools=="Legacy telemetry":
            from frontend.telemetry_dashboard import show_telemetry_dashboard as call
        elif tools=="Legacy performance":
            from frontend.performance_dashboard import show_performance_dashboard as call
        elif tools=="Legacy scenario comparison":
            from frontend.comparison_dashboard import show_comparison_dashboard as call
        elif tools=="Digital twin replay":
            from frontend.digital_twin_dashboard import render as call
        else:
            from frontend.dashboard import show_dashboard as call
        st.session_state.setdefault("drone_model","quadcopter")
        st.session_state.setdefault("environment","open_field")
        call()

{"Home":home,"Plan":plan,"Fly":fly,"Results":results,"Advanced":advanced}[page]()
