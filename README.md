# AeroTwin

Virtual Drone Testing and Intelligent Simulation Platform

## Overview

AeroTwin is a UAV simulation and digital twin research
platform designed for mission planning, automated virtual
flight testing, telemetry monitoring, performance analysis,
and intelligent fault detection.

## Technology Stack

- Python
- Streamlit
- SQLite
- NumPy and Pandas
- Plotly
- ArduPilot SITL
- MAVLink and PyMAVLink
- Webots
- ReportLab
- Pytest
- GitHub Actions
- Ubuntu and WSL2

## Implemented Features

### Mission Planning
- Drone and environment configuration
- Scenario management
- Mission planning and validation
- Waypoint distance estimation
- Battery endurance estimation

### Simulation
- Standalone ArduPilot SITL integration
- Automated takeoff, hover and landing
- Pre-arm readiness validation
- MAVLink communication
- Automatic telemetry collection
- Persistent simulation history

### Performance Analysis
- Altitude and flight stability analysis
- Battery consumption analysis
- Flight path estimation
- Flight comparison
- CSV export

### Digital Twin and Intelligence
- Recorded drone state reconstruction
- Interactive flight replay
- 3D trajectory visualization
- Rule-based anomaly detection
- Configurable anomaly thresholds
- Intelligent flight assessment
- Offline synthetic fault injection
- Automated PDF report generation

## System Architecture

    Streamlit Application
            |
    Simulation Manager
            |
    ArduPilot SITL <--> MAVLink
            |
    Telemetry Collector
            |
    SQLite Database
            |
    Flight Analysis Engine
            |
    Digital Twin and Intelligence
            |
    Visualization and PDF Reports

## Final MVP Validation

Standalone ArduPilot SITL flight test conducted
on December 6, 2026.

| Metric | Result |
|---|---|
| Simulation status | Completed |
| Target altitude | 10 m |
| Maximum altitude | 10.004 m |
| Average hover altitude | 9.989 m |
| Minimum hover altitude | 9.949 m |
| Maximum hover altitude | 10.001 m |
| Hover altitude variation | 0.052 m |
| Recorded duration | 54 seconds |
| Telemetry samples | 217 |
| Sampling frequency | 4 Hz |
| Final relative altitude | 0.013 m |
| Initial battery | 100% |
| Final battery | 89% |
| Automated tests | 73 passing |

These results represent simulated flight performance,
not physical UAV performance.

## Installation

Create a virtual environment:

    python -m venv .venv

Activate on Windows:

    .venv\Scripts\Activate.ps1

Activate on Ubuntu:

    source .venv/bin/activate

Install dependencies:

    python -m pip install -r requirements.txt

## Run Application

    python -m streamlit run app.py

## Standalone SITL Setup

ArduPilot SITL must be installed separately.

Start a simulated quadcopter from the ArduPilot directory:

    python3 Tools/autotest/sim_vehicle.py \
        -v ArduCopter -f quad --no-rebuild

Configure MAVProxy outputs:

    output add 127.0.0.1:14551
    output add 127.0.0.1:14552

Port assignments:

- 14551: Telemetry collection
- 14552: Flight control

Use Simulation Monitor to execute automated hover tests.

Only connect to a local simulated vehicle.
Physical drone operation is outside the MVP scope.

## Run Tests

    python -m pytest tests -v

For environments with conflicting ROS pytest plugins:

    PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q

## Project Structure

    AeroTwin/
    |-- analysis/
    |-- backend/
    |-- config/
    |-- data/
    |-- database/
    |-- frontend/
    |-- intelligence/
    |-- reports/
    |-- simulation/
    |-- telemetry/
    |-- tests/
    |-- app.py
    |-- requirements.txt
    |-- README.md

## Current Limitations

- Webots is installed and communicates with ArduPilot,
  but closed-loop flight validation remains incomplete
  due to sensor and pre-arm readiness issues.
- Automated flight execution supports hover testing.
  Arbitrary waypoint mission execution is not implemented.
- Digital twin reconstruction uses recorded telemetry
  rather than a complete aerodynamic model.
- Intelligent assessment is rule-based, not machine learning.
- Fault injection operates on offline telemetry copies.
- Physical UAV deployment has not been validated.
- Complete dashboard replay and PDF visual verification
  remain pending.

## Future Development

- Complete Webots physics integration
- Autonomous waypoint mission execution
- Real-time digital twin synchronization
- Advanced flight dynamics modeling
- Machine learning-based anomaly detection
- Predictive maintenance
- Multi-drone simulation
- Hardware-in-the-loop testing

## Disclaimer

AeroTwin is an educational and research prototype.
It is not a certified flight control or UAV safety system.

Synthetic fault data is separate from recorded
simulation telemetry and does not represent actual
flight failures.


## Phase 2 — live Python mission control

The earlier SITL/Webots sections above describe the historical MVP. The new
Mission Control page uses RotorPy only; it requires no SITL, PX4, ArduPilot or
Webots process. The legacy modules remain available for compatibility.

### Run (Windows / VS Code)

Activate your existing working virtual environment, then:

```powershell
python -m pip install -r requirements.txt
python -m pytest -q
python -m streamlit run app.py
```

1. Create a **quadcopter** scenario in Scenario Management.
2. In Mission Planner / Mission Design Studio, zoom into the map and click
   individual positions. The route starts empty; no demonstration waypoints
   are inserted. Exact latitude/longitude entry is an alternative. Apply
   table edits before saving. For evaluation, choose an 8–10 m route.
3. Save the mission and open **Mission Control · Live**. Select the saved
   mission, physics model, terrain, wind, speed and physics rate.
4. Execute once. The live map and local 3D view update from actual solver
   state during execution (throttled to avoid rendering each integration step).
   After completion, review the final map, replay, metrics, CSV and PDF.
5. Open Intelligent Flight Experiments to compare saved runs or evaluate
   synthetic faults. Use matching mission/model/terrain/speed/rate to isolate wind.

Map tiles require internet access. Exact-coordinate entry and the local 3D
simulation work without tiles; disable online tiles in Mission Control if
necessary. The visual map is geographic context, not real terrain data.

### Objective coverage and boundaries

| Objective area | Implementation |
|---|---|
| Drone selection | Crazyflie and Hummingbird dynamics; generic configuration retained |
| Environment | Constant wind and simplified obstacle worlds; map is contextual |
| Mission planning | User-selected geographic waypoints, altitude and ordered route |
| Autonomous execution | SE3 controller with live simulated position and attitude |
| Telemetry | Recorded position, velocity, orientation, motor controls and estimated battery |
| Performance | Waypoint completion, tracking RMSE, error, distance, stability and duration |
| Intelligent assessment | Rule-based events and offline synthetic fault injection |
| Comparison and reporting | Saved run comparisons, CSV and PDF |

The virtual vehicle begins in hover at its first waypoint; no physical
aircraft is connected. There is no automatic obstacle avoidance, calibrated
electrical battery model, realistic weather/terrain reconstruction or real
autopilot firmware in the Python-only simulation. New stored runs record
the selected physics model, terrain and simulation frequency; historical
runs created by earlier code may contain hardcoded Crazyflie metadata.
The original backend and original tests are retained; validate the new
branch on the target Windows laptop before the review.

**Repository hygiene:** the previous phase-2 commit contains a tracked
`.venv-phase2/` directory. New named virtual environments are ignored;
the existing tracked directory is intentionally not deleted in this upgrade
to avoid removing a student's local environment on checkout. Untrack it in
a separate housekeeping commit after backing up the local environment.


## Beginner workspace and stable live monitoring

Use the five-button menu: **Home → Plan mission → Live flight → Results**.
**Advanced** contains the original configuration, external-autopilot and
diagnostic modules plus scenario comparison and fault-injection experiments.
The main path no longer requires a separate generic scenario setup.

The Plan page starts with no waypoints. In waypoint mode, every waypoint
is user selected. Area survey mode creates parallel sweeps from a user-selected
convex boundary (preview before saving). Perimeter observation closes a
user-selected boundary, returning to its first point; there is no camera
or target tracking. Choose altitude, wind, drone and terrain. Optional
weather modes apply repeatable gust disturbances rather than real rain
aerodynamics. Day/night changes the schematic visualization only.

When starting a simulation, the worker thread owns RotorPy and the SQLite
write; it does not call Streamlit. The live page polls the most recent
snapshot at 0.75 s intervals. A single persistent browser component updates
the existing map marker/trail and a local schematic canvas; it no longer
recreates two Plotly charts at each physics callback. Navigation does not
interrupt a running job. If Leaflet/online tiles are unavailable, a local
route view remains available. A browser refresh or server stop may lose
the session view; completed runs are still in SQLite if saved.

### Chapter 4 synopsis objective traceability

1. Configurable tests: physical Crazyflie/Hummingbird, selected terrain,
   nominal speed, wind and mission type; weather is a gust proxy, lighting
   is presentation-only.
2. Autonomous missions: waypoint, convex-area survey, closed perimeter
   observation from user inputs. All use the RotorPy SE3 controller in place
   of the synopsis's SITL/Webots stack. No camera/surveillance sensing model.
3. Stored telemetry: actual simulated pose, velocity, motor output/commands,
   rotor-load battery estimate; SQLite + CSV.
4. Metrics: completion, tracking error, final error, path length, altitude
   variation, estimated battery use and equivalent hover-load seconds
   (energy proxy, not measured Joules).
5. Anomalies: explainable threshold rules and synthetic sensor-data fault
   injection, in Results and Advanced; not automatic failure classification.
6. Comparisons: re-fly the same saved mission with optional conditions;
   compare metrics and critical/warning counts in Advanced.
7. Results: interactive recorded geographic map, optional 3D replay,
   telemetry charts, flight trajectory PDF, comparison CSV/PDF.
8. Extensible architecture: scenario/route design, simulation, worker,
   persistence, analysis and rendering remain separate. ML and hardware
   integration are future work.

Guide approval of the changed simulation stack and reduced weather,
lighting, camera and energy fidelity remains required. Do not claim exact
SITL/Webots implementation or real-world flight validation.

Run: `python -m pytest -q` and `node tests/test_live_widget.js` (optional
Node test for the update protocol). The browser visual and target Windows
environment still require a live smoke test.

### Map selection and mission identity

The map starts with zero selected waypoints. Belagavi is only the initial
map viewport, not an inserted coordinate. Pan/zoom or change the map centre
to any location, click to add numbered waypoints, and use Fit selected route
to focus the map. Exact waypoint inputs start blank. Browser click batches
are acknowledged by ID so reruns do not replay or drop rapid clicks.

Save route and open flight control selects that exact saved mission. A
finished previous flight is retired from the live workspace (its saved
results remain in SQLite). If a flight is running, it is allowed to finish
before the newly selected mission is offered. The selector, preview and live
monitor show the saved mission ID and starting coordinate; their maps use
OpenStreetMap and the same saved route. Geographic position is derived from
the first saved waypoint, not a separate default city.

Run `node tests/test_waypoint_widget.js` to check the browser event protocol
without network tiles. The map still needs internet for imagery and Leaflet;
manual coordinates and the local simulation remain available offline.
