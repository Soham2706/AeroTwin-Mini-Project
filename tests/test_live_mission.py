import unittest
import numpy as np

from backend.coordinates import local_to_geographic
from simulation.live_stream import LiveStatePublisher


class LiveMissionTests(unittest.TestCase):
    def test_origin_and_east_north(self):
        origin = {"latitude": 15.86, "longitude": 74.5}
        geographic = local_to_geographic([[0, 0, 1], [10, 5, 1]], origin)
        np.testing.assert_allclose(geographic[0], [15.86, 74.5])
        self.assertGreater(geographic[1, 0], geographic[0, 0])
        self.assertGreater(geographic[1, 1], geographic[0, 1])

    def test_wrap_and_pole_guard(self):
        geo = local_to_geographic([[20, 0]], {"latitude": 0, "longitude": 179.9999})
        self.assertLess(geo[0, 1], 0)
        with self.assertRaises(ValueError):
            local_to_geographic([[0, 0]], {"latitude": 90, "longitude": 0})

    def test_publisher_throttles_and_copies(self):
        received = []
        clock = iter([0.0, 0.1, 0.8, 0.9]).__next__
        publisher = LiveStatePublisher(received.append, 2.0, clock=clock)
        state = {"x": np.array([0., 0., 1.]), "v": np.zeros(3), "q": np.array([0., 0., 0., 1.])}
        publisher.publish(0., state, {"x": state["x"]})
        state["x"][0] = 1
        publisher.publish(.1, state, {"x": np.zeros(3)})
        publisher.publish(.8, state, {"x": np.zeros(3)})
        publisher.publish(.9, state, {"x": np.zeros(3)}, force=True)
        self.assertEqual([s["timestamp"] for s in received], [0., .8, .9])
        self.assertEqual(received[0]["position"][0], 0.)
        self.assertAlmostEqual(received[-1]["tracking_error"], np.sqrt(2))

    def test_battery_accumulates_even_when_display_is_throttled(self):
        received = []
        clock = iter([0., .1, .2]).__next__
        publisher = LiveStatePublisher(received.append, 2., clock=clock, hover_speed=100.)
        state = {"x": np.zeros(3), "v": np.zeros(3), "q": [0, 0, 0, 1], "rotor_speeds": np.full(4, 100.)}
        for t in range(3):
            publisher.publish(t, state, {"x": [0, 0, 0]}, force=(t == 2))
        self.assertEqual(len(received), 2)
        self.assertAlmostEqual(received[-1]["estimated_battery"], 100 * (1 - 2 / 420))


if __name__ == "__main__":
    unittest.main()


def test_live_map_uses_saved_route_origin_for_each_city():
    from backend.flight_job import FlightJob
    from frontend.steady_live import make_payload
    from backend.python_mission_manager import geographic_to_local

    for lat, lon in [(15.86, 74.5), (12.9716, 77.5946)]:
        waypoints = [{"latitude": lat, "longitude": lon, "altitude": 1.},
                     {"latitude": lat + .00004, "longitude": lon + .00003, "altitude": 1.}]
        job = FlightJob({}, {"id": 1, "waypoints": waypoints}, {"terrain": "open_field"})
        local = geographic_to_local(waypoints)
        snapshot = {"trail": local.tolist(), "latest": {"position": local[-1], "quaternion": np.array([0,0,0,1]), "timestamp": 10.}}
        payload = make_payload(job, snapshot)
        expected = [[p["latitude"], p["longitude"]] for p in waypoints]
        np.testing.assert_allclose(payload["geo_route"], expected, rtol=0, atol=1e-10)
        np.testing.assert_allclose(payload["geo_trail"], expected, rtol=0, atol=1e-10)
        np.testing.assert_allclose(payload["geo_position"], expected[-1], rtol=0, atol=1e-10)
