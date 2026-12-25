import unittest
from backend.route_selection import apply_clicks, open_mission, retire_previous_job, point
from database.schema import initialize_database
from database.repositories import save_scenario, save_mission, get_missions
from tempfile import TemporaryDirectory
from pathlib import Path


def click(id, lat, lon, altitude=2):
    return {"id": id, "latitude": lat, "longitude": lon, "altitude": altitude}


class MockJob:
    def __init__(self, state="finished", mission_id=1):
        self.state = state
        self.mission = {"id": mission_id}

    def snapshot(self):
        return {"state": self.state}


class RouteSelectionTests(unittest.TestCase):
    def test_empty_and_click_batches_no_duplicates_or_defaults(self):
        points, seen = apply_clicks([], set(), None)
        self.assertEqual(points, [])
        a, b = click("a", 12.9716001, 77.5946001), click("b", 12.9716408, 77.5946019)
        points, seen = apply_clicks(points, seen, {"clicks": [a]})
        points, seen = apply_clicks(points, seen, {"clicks": [a, b]})
        self.assertEqual(points, [point(12.9716001, 77.5946001, 2), point(12.9716408, 77.5946019, 2)])
        # Clear and repeated stale component value must not restore removed points.
        self.assertEqual(apply_clicks([], seen, {"clicks": [a, b]})[0], [])
        self.assertEqual(apply_clicks(points, seen, {"clicks": [a, b]})[0], points)

    def test_invalid_click_and_reselect_after_undo(self):
        points, seen = apply_clicks([], set(), {"clicks": [click("bad", 100, 0), click("a", 15.86, 74.5)]})
        self.assertEqual(len(points), 1)
        updated, _ = apply_clicks([], seen, {"clicks": [click("a", 15.86, 74.5), click("b", 15.86, 74.5)]})
        self.assertEqual(updated, points)

    def test_saved_route_is_exact_and_not_another_city(self):
        with TemporaryDirectory() as directory:
            db = Path(directory) / "route.db"
            initialize_database(db)
            sid = save_scenario({"name": "New route"}, db)
            old = [point(15.86, 74.5, 1), point(15.86004, 74.5, 1)]
            new, _ = apply_clicks([], set(), {"clicks": [click("a", 12.9716, 77.5946), click("b", 12.97164, 77.5946)]})
            old_id = save_mission(sid, "Old", old, db)
            new_id = save_mission(sid, "New", new, db)
            state = {"flight_job": MockJob(mission_id=old_id)}
            open_mission(state, new_id)
            self.assertNotIn("flight_job", state)
            route = next(m["waypoints"] for m in get_missions(sid, db) if m["id"] == state["preferred_mission"])
            self.assertEqual(route, new)
            self.assertNotEqual(route, old)

    def test_running_job_remains_until_finished(self):
        job = MockJob("running")
        state = {"flight_job": job}
        open_mission(state, 2)
        self.assertIs(retire_previous_job(state), job)
        job.state = "saving"
        self.assertIs(retire_previous_job(state), job)
        job.state = "finished"
        self.assertIsNone(retire_previous_job(state))
        self.assertEqual(state["preferred_mission"], 2)

    def test_explicit_same_mission_reopen_and_epoch(self):
        state = {"flight_job": MockJob(mission_id=1), "preferred_mission": 1}
        open_mission(state, 1)
        self.assertNotIn("flight_job", state)
        self.assertEqual(state["mission_selection_epoch"], 1)
        open_mission(state, 1)
        self.assertEqual(state["mission_selection_epoch"], 2)


if __name__ == "__main__":
    unittest.main()
