"""Thread-safe simulation job, independent of the Streamlit rendering thread."""
from collections import deque
from copy import deepcopy
from threading import Lock, Thread
import time


class FlightJob:
    def __init__(self, scenario, mission, options, execute=None, save=None):
        self.scenario = deepcopy(scenario)
        self.mission = deepcopy(mission)
        self.options = deepcopy(options)
        self.execute = execute
        self.save = save
        self._lock = Lock()
        self._trail = deque(maxlen=700)
        self._latest = None
        self._state = "ready"
        self._result = None
        self._error = None
        self.started = None
        self.ended = None

    def start(self):
        with self._lock:
            if self._state != "ready":
                return False
            self._state = "running"
            self.started = time.monotonic()
        Thread(target=self._run, daemon=True, name="aerotwin-flight").start()
        return True

    def _on_frame(self, frame):
        # The worker never imports or calls Streamlit.
        frame = deepcopy(frame)
        with self._lock:
            self._latest = frame
            self._trail.append(frame["position"].tolist())

    def _run(self):
        try:
            execute = self.execute
            if execute is None:
                from backend.python_mission_manager import PythonMissionManager
                execute = PythonMissionManager().execute
            result = execute(
                scenario=self.scenario, mission=self.mission,
                on_frame=self._on_frame, **self.options
            )
            with self._lock:
                self._state = "saving"
            save = self.save
            if save is None:
                from database.python_runs import save_python_run
                save = save_python_run
            run_id, telemetry, metrics = save(result, self.scenario, self.mission)
            # Detailed telemetry is persisted; don't retain all raw state in session memory.
            summary = {"run_id": run_id, "completed": result["completed"],
                       "completion_rate": result["completion_rate"], "exit_status": result["exit_status"],
                       "duration": result["duration"], "rmse": result["rmse"]}
            with self._lock:
                self._result = summary
                self._state = "finished"
                self.ended = time.monotonic()
        except Exception as exc:
            with self._lock:
                self._error = str(exc)
                self._state = "error"
                self.ended = time.monotonic()

    def snapshot(self):
        with self._lock:
            now = self.ended if self.ended is not None else time.monotonic()
            return {
                "state": self._state, "latest": deepcopy(self._latest),
                "trail": deepcopy(list(self._trail)), "result": deepcopy(self._result),
                "error": self._error, "elapsed": now - self.started if self.started else 0.,
            }
