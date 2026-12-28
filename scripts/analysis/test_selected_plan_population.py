"""Keep the selected plan and personal attributes while removing latent choices."""

import gzip
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from prepare_selected_plan_population import write_population


class SelectedPlanPopulationTest(unittest.TestCase):
    def test_streamed_population_preserves_selected_choices(self):
        source = ET.fromstring('''<population name="neutral">
          <person id="a"><attributes><attribute name="carAvail" class="java.lang.String">always</attribute></attributes>
            <plan selected="yes"><activity type="home" end_time="08:00:00"/><leg mode="car"><route>one two</route></leg></plan>
            <plan selected="no"><activity type="home" end_time="09:00:00"/><leg mode="pt"/></plan></person>
          <person id="b"><plan selected="no"><leg mode="car"/></plan>
            <plan selected="yes"><activity type="home" end_time="10:00:00"/><leg mode="pt"/></plan></person>
        </population>''')
        selected = [ET.tostring(p.find("plan[@selected='yes']")) for p in source.findall("person")]
        with tempfile.TemporaryDirectory() as directory:
            d = Path(directory); original = d / "source.xml.gz"; output = d / "selected.xml.gz"
            with gzip.open(original, "wb") as f:
                f.write(ET.tostring(source))
            stats = write_population(original, output, d / "population_v6.dtd")
            with gzip.open(output, "rb") as f:
                result = ET.parse(f).getroot()
        self.assertEqual(stats, {"persons": 2, "removed_unselected_plans": 2, "retained_plans": 2})
        self.assertEqual(result.attrib, source.attrib)
        self.assertEqual([ET.tostring(p.find("plan")) for p in result.findall("person")], selected)
        self.assertEqual([len(p.findall("plan")) for p in result.findall("person")], [1, 1])
        self.assertEqual(ET.tostring(result.find("person/attributes")), ET.tostring(source.find("person/attributes")))


if __name__ == "__main__":
    unittest.main()
