import gzip
import tempfile
import unittest
from pathlib import Path

from audit_terminal_car_activity import audit


class TerminalCarActivityTest(unittest.TestCase):
    def test_closed_unclosed_and_stuck_are_separate(self):
        content = '''<events>
<event time="0" type="vehicle enters traffic" vehicle="v1" person="p1" networkMode="car" link="a" relativePosition="0.5"/>
<event time="0.5" type="left link" vehicle="v1" link="a"/>
<event time="0.5" type="entered link" vehicle="v1" link="b"/>
<event time="1" type="vehicle leaves traffic" vehicle="v1" person="p1" link="b" relativePosition="0.25"/>
<event time="1" type="arrival" person="p1" legMode="car" link="b"/>
<event time="2" type="vehicle enters traffic" vehicle="v2" person="p2" networkMode="car" link="c" relativePosition="0"/>
<event time="2.5" type="left link" vehicle="v2" link="c"/>
<event time="3" type="entered link" vehicle="v2" link="d"/>
<event time="4" type="stuckAndAbort" person="p2" legMode="car" link="d"/>
<event time="5" type="vehicle enters traffic" vehicle="bus" person="driver" networkMode="car" link="e" relativePosition="0"/>
<event time="6" type="stuckAndAbort" person="driver" legMode="car" link="e"/>
</events>'''
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "events.xml.gz"
            with gzip.open(path, "wt") as handle:
                handle.write(content)
            result = audit(path, {"bus"}, {"a": 100, "b": 200, "c": 100, "d": 100})
        self.assertEqual(result["counts"]["started_car_episodes"], 3)
        self.assertEqual(result["counts"]["ended_car_episodes"], 1)
        self.assertEqual(result["counts"]["active_car_episodes_at_end"], 2)
        row = next(r for r in result["unclosed_car_episodes"] if r["vehicle"] == "v2")
        self.assertEqual(row["last_link"], "d")
        self.assertTrue(row["person_has_car_stuck_event"])
        self.assertEqual(row["last_person_event"]["type"], "stuckAndAbort")
        self.assertEqual(result["road_car_activity"]["started_car_episodes"], 2)
        self.assertEqual(result["road_car_activity"]["active_car_episodes_at_end"], 1)
        self.assertEqual(result["road_car_activity"]["car_stuck_events"], 1)
        self.assertAlmostEqual(result["road_car_activity"]["executed_car_km"], 0.2)
        self.assertEqual(result["last_event_time_s"], 6)


if __name__ == "__main__":
    unittest.main()
