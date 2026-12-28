import tempfile
import unittest
from pathlib import Path

from run_emissions_interface_study import trip_inventory


class TripInventoryTests(unittest.TestCase):
    def test_actual_empty_vaporized_attribute_and_removed_vehicle(self):
        xml = ('<tripinfos><tripinfo id="arrived" arrival="10" vaporized="" routeLength="100">'
               '<emissions CO2_abs="200"/></tripinfo>'
               '<tripinfo id="removed" arrival="-1" vaporized="true" routeLength="20">'
               '<emissions CO2_abs="40"/></tripinfo></tripinfos>')
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"tripinfo.xml"
            path.write_text(xml, encoding="utf-8")
            counts, masses = trip_inventory(path)
        self.assertEqual(counts["vaporized_count"], 1)
        self.assertEqual(counts["completed_count"], 1)
        self.assertEqual(counts["unfinished_count"], 1)
        self.assertEqual(counts["trip_CO2_mg"], 240)
        self.assertEqual(masses["arrived"], 200)


if __name__ == "__main__":
    unittest.main()
