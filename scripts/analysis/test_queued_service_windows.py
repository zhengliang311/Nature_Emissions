import unittest

from estimate_queued_service_windows import episode_windows
from run_controlled_human_service import acceleration_command


class ServiceWindowTest(unittest.TestCase):
    def test_episode_means_and_incomplete_windows(self):
        rows = []
        for episode, ordinals in ((1, range(13, 29)), (2, range(13, 25))):
            for ordinal in ordinals:
                rows.append({"approach_lane": "lane_0", "green_episode": str(episode),
                             "initial_stopped_queue_size": "28", "initial_queue_passes_before_current": str(ordinal-1),
                             "front_headway_s": "2" if ordinal <= 20 else "3",
                             "both_in_initial_stopped_queue": "True", "continuous_protected_green": "True",
                             "receiving_space_proxy_clear": "True"})
        inventory = [{"approach_lane": "lane_0", "green_episode": str(i), "initial_stopped_queue_size": str(size),
                      "protected_green_duration_s": "60", "front_entries_in_protected_green": "31"}
                     for i, size in ((1, 28), (2, 28), (3, 0))]
        result = episode_windows(rows, inventory, 13, 20, 28)
        self.assertTrue(result[0]["complete_window"])
        self.assertEqual(result[0]["full_window_mean_s"], 2.5)
        self.assertEqual(result[0]["late_minus_early_s"], 1)
        self.assertFalse(result[1]["complete_window"])
        self.assertIsNone(result[1]["full_window_mean_s"])
        self.assertFalse(result[2]["initial_queue_covers_window"])
        self.assertEqual(result[2]["qualified_headways_in_window"], 0)

    def test_acceleration_only_guard(self):
        self.assertEqual(acceleration_command("human", None, False), 1.5)
        self.assertEqual(acceleration_command("acceleration_limited", 20, True), 1.3)
        for distance, green, expected in ((90, True, 1.5), (91, True, 1.3), (20, False, 1.3), (None, True, 1.3)):
            self.assertEqual(acceleration_command("acceleration_limited_discharge_protected", distance, green), expected)

    def test_startup_reference_uses_beginning_of_green_movement_interval(self):
        rows = [{"approach_lane": "lane_0", "green_episode": "1", "initial_stopped_queue_size": "28",
                 "initial_queue_passes_before_current": str(i-1), "passage_ordinal": str(i),
                 "crossing_time_s": str(99 + 2*i), "front_headway_s": "2",
                 "both_in_initial_stopped_queue": "True", "continuous_protected_green": "True",
                 "receiving_space_proxy_clear": "True"} for i in range(2, 29)]
        inventory = [{"approach_lane": "lane_0", "green_episode": "1", "initial_stopped_queue_size": "28",
                      "green_first_movement_step_label": "100", "protected_green_duration_s": "60",
                      "front_entries_in_protected_green": "31"}]
        result = episode_windows(rows, inventory, 13, 20, 28)[0]
        self.assertTrue(result["startup_prefix_observed"])
        self.assertEqual(result["elapsed_to_startup_reference_s"], 24)
        self.assertEqual(result["startup_excess_relative_to_late_s"], 0)


if __name__ == "__main__":
    unittest.main()
