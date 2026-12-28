"""Test reachable startup, queue, receiving-space and green-boundary exclusions."""

import unittest
import tempfile
from pathlib import Path

from analyze_stopline_service import classify_headway, initial_queue_cohorts, receiving_stopped_rears


class ServiceHeadwayTest(unittest.TestCase):
    def setUp(self):
        self.times = [1.0, 2.0, 3.0, 4.0]
        self.states = {time: "G" for time in self.times}
        self.context = {(time, 0): {"queued_before_step": 2, "downstream_nearest_stopped_rear_m": None}
                        for time in self.times}

    def evaluate(self, queued_passes=4):
        return classify_headway(1.2, 3.1, self.times, self.states, self.context, 0, queued_passes, 4, 7.5)

    def test_front_headway_and_containing_steps(self):
        result = self.evaluate()
        self.assertAlmostEqual(result["front_headway_s"], 1.9)
        self.assertTrue(result["queued_discharge_candidate"])

    def test_startup_is_not_steady_service(self):
        self.assertFalse(self.evaluate(queued_passes=3)["queued_discharge_candidate"])

    def test_demand_limited_or_blocked_interval_is_not_saturated(self):
        self.context[(3.0, 0)]["queued_before_step"] = 0
        self.assertFalse(self.evaluate()["queued_discharge_candidate"])
        self.context[(3.0, 0)]["queued_before_step"] = 2
        self.context[(3.0, 0)]["downstream_nearest_stopped_rear_m"] = 3.0
        self.assertFalse(self.evaluate()["queued_discharge_candidate"])

    def test_signal_change_inside_headway_is_not_same_green_service(self):
        self.states[3.0] = "r"
        self.assertFalse(self.evaluate()["queued_discharge_candidate"])

    def test_moving_occupancy_is_not_stopped_receiving_blockage(self):
        self.context[(3.0, 0)]["downstream_nearest_rear_m"] = 3.0
        self.assertTrue(self.evaluate()["receiving_space_proxy_clear"])

    def test_receiving_snapshot_precedes_the_next_context_step(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "fcd.xml"
            path.write_text('''<fcd-export>
              <timestep time="1"><vehicle id="a" lane="out_0" pos="7" speed="4"/></timestep>
              <timestep time="2"><vehicle id="a" lane="out_0" pos="7" speed="0.05"/>
                <vehicle id="b" lane="out_1" pos="5" speed="0"/></timestep>
              </fcd-export>''', encoding="utf-8")
            rows = receiving_stopped_rears(path, [{"to_lane": "out_0", "tls_link_index": 0}], 5)
            self.assertIsNone(rows[2.0][0])
            self.assertEqual(rows[3.0][0], 2)

    def test_initial_queue_remains_a_cohort_after_vehicles_start_moving(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "fcd.xml"
            path.write_text('''<fcd-export>
              <timestep time="1"><vehicle id="a" lane="in_0" speed="0"/>
                <vehicle id="b" lane="in_0" speed="0.05"/>
                <vehicle id="c" lane="in_0" speed="2"/></timestep>
              <timestep time="2"><vehicle id="a" lane="in_0" speed="1"/>
                <vehicle id="b" lane="in_0" speed="0.5"/></timestep>
            </fcd-export>''', encoding="utf-8")
            cohorts = initial_queue_cohorts(path, {(0, 1): (2.0, "in_0")})
            self.assertEqual(cohorts[(0, 1)], {"a", "b"})

    def test_initial_queue_includes_connected_upstream_storage_not_other_lanes(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "fcd.xml"
            path.write_text('''<fcd-export><timestep time="1">
              <vehicle id="a" lane="approach_0" speed="0"/>
              <vehicle id="b" lane="upstream_0" speed="0"/>
              <vehicle id="c" lane="connector_0" speed="0.05"/>
              <vehicle id="d" lane="upstream_1" speed="0"/>
            </timestep></fcd-export>''', encoding="utf-8")
            cohorts = initial_queue_cohorts(path, {(0, 1): (2.0, ["upstream_0", "connector_0", "approach_0"])})
            self.assertEqual(cohorts[(0, 1)], {"a", "b", "c"})


if __name__ == "__main__":
    unittest.main()
