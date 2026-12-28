"""Check real boundary, timing and service categories used by demand extraction."""

import unittest

from extract_signal_background_demand import extract


def event(time, kind, vehicle="v", link="a", **attrs):
    return {"time": str(time), "type": kind, "vehicle": vehicle, "link": link, **attrs}


class BackgroundDemandTest(unittest.TestCase):
    def test_initial_stock_and_post_window_exit_are_retained(self):
        events = [event(8, "vehicle enters traffic", person="p", networkMode="car", relativePosition="0.4"),
                  event(12, "left link"), event(12, "entered link", link="b"),
                  event(23, "left link", link="b"), event(23, "entered link", link="outside")]
        rows = extract(events, {"a", "b"}, set(), 10, 20, 30)
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]["present_at_evaluation_start"])
        self.assertEqual(rows[0]["entry_time_s"], 8)
        self.assertEqual(rows[0]["entry_relative_position"], "0.4")
        self.assertEqual(rows[0]["exit_time_s"], 23)
        self.assertEqual(rows[0]["links"], ["a", "b"])
        self.assertFalse(rows[0]["time_censored"])

    def test_transit_car_label_and_repeated_vehicle_episodes(self):
        events = [event(11, "vehicle enters traffic", person="driver", networkMode="car"),
                  event(12, "left link"), event(12, "vehicle leaves traffic", relativePosition="1"),
                  event(13, "vehicle enters traffic", person="driver", networkMode="car", relativePosition="0.6"),
                  event(14, "vehicle leaves traffic", relativePosition="0.8")]
        rows = extract(events, {"a"}, {"v"}, 10, 20, 30)
        self.assertEqual([row["local_episode_index"] for row in rows], [1, 2])
        self.assertTrue(all(row["service_category"] == "public_transit" for row in rows))
        self.assertEqual(len(rows[0]["traversals"]), 1)
        self.assertEqual(rows[1]["traversals"][0]["exit_relative_position"], "0.8")

    def test_new_post_window_arrivals_excluded_and_unfinished_preserved(self):
        events = [event(15, "vehicle enters traffic", person="p", networkMode="truck"),
                  event(20, "vehicle enters traffic", vehicle="late", person="q", networkMode="car"),
                  event(29, "stuckAndAbort", person="p"), event(31, "irrelevant")]
        rows = extract(events, {"a"}, set(), 10, 20, 30)
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]["time_censored"])
        self.assertTrue(rows[0]["stuck_observed"])
        self.assertEqual(rows[0]["exit_reason"], "drain_end")
        self.assertEqual(rows[0]["traversals"], [])


if __name__ == "__main__":
    unittest.main()
