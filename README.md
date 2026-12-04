
# AeroTwin

Virtual Drone Testing and Intelligent Simulation Platform

## Overview

AeroTwin is a UAV simulation and digital twin platform
designed to support mission planning, virtual drone testing,
telemetry monitoring, performance evaluation, and
intelligent fault detection.

## Technology Stack

- Python
- Streamlit
- SQLite
- NumPy and Pandas
- Webots (planned integration)
- ArduPilot SITL (planned integration)
- MAVLink (planned integration)
- Pytest
- GitHub Actions

## Implemented Features

- Drone configuration
- Environment configuration
- Scenario creation and management
- Mission planning and validation
- Waypoint distance estimation
- Battery endurance estimation
- Persistent database storage
- Simulation history dashboard
- Telemetry visualization
- Performance analysis dashboard
- Scenario comparison
- CSV data export
- Automated testing and CI

## Planned Features

- Webots physics simulation
- ArduPilot SITL integration
- Live MAVLink telemetry
- Digital twin synchronization
- Anomaly detection
- Fault injection
- Automated PDF reports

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

## Run Tests

    python -m pytest tests -v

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

## Current Development Status

Application foundation and Streamlit dashboards implemented.

23 automated tests passing.

Simulation integration is under development.

Synthetic dashboard test data is used only for
interface verification and does not represent
actual UAV simulation results.
