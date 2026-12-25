import time
import unittest
import threading
import numpy as np

from backend.flight_job import FlightJob


class FlightJobTests(unittest.TestCase):
    def test_background_job_publishes_and_saves_once(self):
        permit_finish = threading.Event()
        active = threading.Event()
        worker_ids = []
        saves = []

        def execute(scenario, mission, on_frame, **kwargs):
            worker_ids.append(threading.get_ident())
            position = np.array([0., 0., 1.])
            on_frame({"position": position, "timestamp": 0.})
            position[0] = 9.
            active.set()
            if not permit_finish.wait(2):
                raise RuntimeError("Test timed out")
            on_frame({"position": np.array([.5, 0, 1.]), "timestamp": 1.})
            return {"completed": True, "completion_rate": 100., "exit_status": "TIMEOUT", "duration": 1., "rmse": .02}

        def save(result, scenario, mission):
            saves.append(result)
            return 7, None, {}

        job = FlightJob({}, {"waypoints": []}, {}, execute=execute, save=save)
        self.assertTrue(job.start())
        self.assertFalse(job.start())
        self.assertTrue(active.wait(2))
        state = job.snapshot()
        self.assertEqual(state["state"], "running")
        self.assertEqual(state["trail"], [[0., 0., 1.]])
        self.assertNotEqual(worker_ids[0], threading.get_ident())
        permit_finish.set()
        deadline = time.monotonic() + 2
        while job.snapshot()["state"] not in ("finished", "error") and time.monotonic() < deadline:
            time.sleep(.01)
        state = job.snapshot()
        self.assertEqual(state["state"], "finished")
        self.assertEqual(state["result"]["run_id"], 7)
        self.assertEqual(len(state["trail"]), 2)
        self.assertEqual(len(saves), 1)

    def test_worker_errors_are_visible(self):
        def fail(**kwargs):
            raise ValueError("Invalid mission")
        job = FlightJob({}, {}, {}, execute=fail)
        job.start()
        deadline = time.monotonic() + 2
        while job.snapshot()["state"] != "error" and time.monotonic() < deadline:
            time.sleep(.01)
        self.assertEqual(job.snapshot()["error"], "Invalid mission")


if __name__ == "__main__":
    unittest.main()
