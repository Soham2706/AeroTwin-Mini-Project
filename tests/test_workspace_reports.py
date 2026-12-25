import unittest
from reports.report_generator import generate_flight_report, generate_comparison_report


class ReportTests(unittest.TestCase):
    def test_flight_route_and_comparison_report(self):
        flight=generate_flight_report(1,"Test",{"rmse":.01},{"status":"Nominal"},
                                    planned_path=[[0,0,1],[2,1,1]],actual_path=[[0,0,1],[2,1,1]])
        self.assertTrue(flight.startswith(b"%PDF"))
        comparison=generate_comparison_report([{"Run":"1","RMSE":.01},{"Run":"2","RMSE":.02}])
        self.assertTrue(comparison.startswith(b"%PDF"))
