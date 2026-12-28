"""Check movement-step inclusion for the supported one-second completed-trip output."""

import tempfile
import unittest
from collections import Counter
from pathlib import Path

from decompose_emissions_coarsening import trip_states


class KinematicCoarseningTest(unittest.TestCase):
    def test_insertion_is_excluded_and_arrival_speed_is_included(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "tripinfo.xml").write_text('''<tripinfos>
              <tripinfo id="a" depart="0" duration="3" routeLength="7" arrivalSpeed="4">
                <emissions CO2_abs="123"/></tripinfo></tripinfos>''', encoding="utf-8")
            (folder / "emissions.xml").write_text('''<emission-export>
              <timestep time="0"><vehicle id="a" speed="9"/></timestep>
              <timestep time="1"><vehicle id="a" speed="0"/></timestep>
              <timestep time="2"><vehicle id="a" speed="3"/></timestep>
              </emission-export>''', encoding="utf-8")
            trips, histogram = trip_states(folder)
            self.assertEqual(histogram, Counter({0.0: 1, 3.0: 1, 4.0: 1}))
            self.assertEqual(trips["a"]["steps"], 3)
            self.assertEqual(trips["a"]["slow_steps"], 1)
            self.assertEqual(trips["a"]["CO2_mg"], 123)


if __name__ == "__main__":
    unittest.main()
