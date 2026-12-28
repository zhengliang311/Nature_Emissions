"""Regression for fractional detector crossings at a signal transition."""

import unittest
import xml.etree.ElementTree as ET

from validate_stopline_outputs import signal_for_crossing


class StoplineTimingTest(unittest.TestCase):
    def test_movement_step_not_previous_signal_step(self):
        times = [57242.0, 57243.0, 57244.0]
        states = [ET.Element("tlsState", state=s) for s in ("r", "G", "G")]
        self.assertEqual(signal_for_crossing(times, states, 57242.746590).get("state"), "G")
        self.assertEqual(signal_for_crossing(times, states, 57242.0).get("state"), "r")
        self.assertEqual(signal_for_crossing(times, states, 57243.0).get("state"), "G")


if __name__ == "__main__":
    unittest.main()
