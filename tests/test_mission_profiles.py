import unittest
import numpy as np
from backend.mission_profiles import build_profile
from backend.coordinates import local_to_geographic
from simulation.weather import WeatherWind


def boundary():
    origin={"latitude":15.86,"longitude":74.5}
    return [{"latitude":lat,"longitude":lon,"altitude":1.}
            for lat,lon in local_to_geographic([[0,0],[8,0],[8,4],[0,4]],origin)]


class MissionProfilesTests(unittest.TestCase):
    def test_waypoints_not_generated(self):
        points=boundary()
        self.assertEqual(build_profile(points,"waypoint"),points)

    def test_survey_user_boundary_produces_sweeps(self):
        route=build_profile(boundary(),"survey",2.1)
        self.assertEqual(len(route),4)
        self.assertLess(route[0]["longitude"],route[1]["longitude"])
        self.assertGreater(route[2]["longitude"],route[3]["longitude"])
        self.assertTrue(all(p["altitude"]==1. for p in route))

    def test_perimeter_closes(self):
        points=boundary()
        result=build_profile(points,"surveillance")
        self.assertEqual(result[:-1],points)
        self.assertEqual(result[0],result[-1])

    def test_invalid_profile_boundary(self):
        points=boundary()
        with self.assertRaises(ValueError): build_profile([points[0],points[2],points[1],points[3]],"survey")
        with self.assertRaises(ValueError): build_profile(points[:2],"surveillance")

    def test_weather_is_deterministic_and_varies(self):
        wind=WeatherWind(1.,"gusty")
        np.testing.assert_allclose(wind.update(1.,[0,0,1]),wind.update(1.,[5,0,1]))
        self.assertFalse(np.allclose(wind.update(0.,None),wind.update(1.,None)))


if __name__=="__main__":
    unittest.main()
