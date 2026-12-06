import time

from threading import Event, Lock
from concurrent.futures import ThreadPoolExecutor

from simulation.sitl_manager import SITLManager
from telemetry.telemetry_collector import TelemetryCollector
from analysis.flight_analyzer import analyze_flight

from database.schema import initialize_database

from database.repositories import (
    create_simulation_run,
    complete_simulation_run,
    get_telemetry,
    save_flight_analysis
)


_simulation_lock = Lock()


class SimulationManager:

    def __init__(self, db_path=None):

        self.db_path = db_path

    def run_hover_test(
        self,
        scenario_name="Automated SITL Hover Test",
        altitude=10.0,
        hover_duration=15,
        tolerance=0.5
    ):

        if not 1 <= altitude <= 20:
            raise ValueError("Invalid test altitude")

        if not 1 <= hover_duration <= 30:
            raise ValueError("Invalid hover duration")

        if not 0.1 <= tolerance <= 1:
            raise ValueError("Invalid altitude tolerance")

        if not _simulation_lock.acquire(blocking=False):
            raise RuntimeError("Another simulation is running")

        try:
            return self._execute(
                scenario_name,
                altitude,
                hover_duration,
                tolerance
            )

        finally:
            _simulation_lock.release()

    def _execute(
        self,
        scenario_name,
        altitude,
        hover_duration,
        tolerance
    ):

        initialize_database(self.db_path)

        run_id = create_simulation_run(
            scenario_name,
            self.db_path
        )

        controller = SITLManager()

        collector = TelemetryCollector(
            db_path=self.db_path
        )

        stop_event = Event()
        ready_event = Event()

        flight_started = False
        landed = False

        try:

            controller.connect()

            initial = controller.get_flight_state()

            if initial["armed"]:
                raise RuntimeError("Vehicle already armed")

            if abs(initial["relative_altitude"]) > 0.5:
                raise RuntimeError("Vehicle not near ground")

            with ThreadPoolExecutor(max_workers=1) as executor:

                future = executor.submit(
                    collector.collect_until_stopped,
                    run_id,
                    stop_event,
                    ready_event,
                    180
                )

                def check_collector():

                    if future.done():

                        future.result()

                        raise RuntimeError(
                            "Telemetry collector stopped unexpectedly"
                        )

                try:

                    deadline = time.monotonic() + 25

                    while not ready_event.wait(0.2):

                        check_collector()

                        if time.monotonic() >= deadline:
                            raise TimeoutError(
                                "Telemetry readiness timeout"
                            )

                    check_collector()

                    print("Telemetry recording started")

                    controller.set_mode("GUIDED")

                    check_collector()

                    readiness = controller.validate_readiness()

                    if not readiness["ready"]:
                        raise RuntimeError(
                            str(readiness["failures"])
                        )

                    flight_started = True

                    controller.arm()

                    check_collector()

                    controller.takeoff(altitude=altitude)

                    check_collector()

                    hover = controller.hover(
                        altitude=altitude,
                        duration=hover_duration,
                        tolerance=tolerance
                    )

                    check_collector()

                    controller.land()

                    landed = True

                    final = controller.get_flight_state()

                    if final["armed"]:
                        raise RuntimeError(
                            "Final disarming not confirmed"
                        )

                    if abs(final["relative_altitude"]) > 0.5:
                        raise RuntimeError(
                            "Final altitude outside tolerance"
                        )

                    time.sleep(2)

                    check_collector()

                finally:

                    try:

                        if flight_started and not landed:

                            print("Attempting recovery landing")

                            controller.land()

                            print("Recovery landing confirmed")

                    finally:

                        stop_event.set()

                sample_count = future.result(timeout=15)

            records = get_telemetry(
                run_id,
                self.db_path
            )

            if sample_count != len(records):
                raise RuntimeError("Telemetry count mismatch")

            metrics = analyze_flight(
                records,
                target_altitude=altitude,
                tolerance=tolerance
            )

            if not metrics["target_reached"]:
                raise RuntimeError(
                    "Target altitude missing from recorded telemetry"
                )

            metrics["target_tolerance"] = tolerance
            metrics["hover_summary"] = hover

            save_flight_analysis(
                run_id,
                metrics,
                self.db_path
            )

            complete_simulation_run(
                run_id,
                status="Completed",
                db_path=self.db_path
            )

            return {
                "run_id": run_id,
                "status": "Completed",
                "sample_count": sample_count,
                "metrics": metrics,
                "final_state": final
            }

        except BaseException:

            complete_simulation_run(
                run_id,
                status="Failed",
                db_path=self.db_path
            )

            raise

        finally:

            stop_event.set()
            controller.close()
