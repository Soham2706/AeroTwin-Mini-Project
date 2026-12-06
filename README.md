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
