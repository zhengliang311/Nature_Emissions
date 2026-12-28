"""Test choice comparisons on the actual population XML conventions."""

import unittest
import xml.etree.ElementTree as ET

from compare_behavior_plan_restrictions import differences, new_path_versions, plan_choices, violates


def trip(mode="car", links="a b c", end="08:00:00", leg_time="08:00:00"):
    return ET.fromstring(f'''<plan selected="yes">
      <activity type="home" link="a" end_time="{end}"/>
      <leg mode="walk" dep_time="{leg_time}"><attributes>
        <attribute name="routingMode">{mode}</attribute></attributes></leg>
      <activity type="{mode} interaction" end_time="08:00:30"/>
      <leg mode="{mode}"><attributes><attribute name="routingMode">{mode}</attribute></attributes>
        <route type="links" start_link="a" end_link="c">{links}</route></leg>
      <activity type="work" link="c"/>
    </plan>''')


class PlanRestrictionTest(unittest.TestCase):
    def test_access_and_realized_leg_times_are_not_main_choices(self):
        first = plan_choices(trip())
        second = plan_choices(trip(leg_time="08:02:00"))
        self.assertEqual(first["trips"][0][0], "car")
        self.assertFalse(violates(differences(first, second), "R0D0M0"))

    def test_route_change_requires_route_choice(self):
        change = differences(plan_choices(trip()), plan_choices(trip(links="a d c")))
        self.assertTrue(violates(change, "R0D0M0"))
        self.assertFalse(violates(change, "R1D0M0"))
        self.assertTrue(violates(change, "R0D0M1"))

    def test_new_mode_path_is_not_independent_route_choice(self):
        change = differences(plan_choices(trip()), plan_choices(trip(mode="bike", links="a d c")))
        self.assertEqual(change["unchanged_mode_road_paths_changed"], 0)
        self.assertTrue(violates(change, "R1D1M0"))
        self.assertFalse(violates(change, "R0D0M1"))

    def test_planned_time_change_requires_departure_choice(self):
        first = plan_choices(trip(end="28800"))
        self.assertEqual(first["times"], plan_choices(trip())["times"])
        change = differences(first, plan_choices(trip(end="08:05:00")))
        self.assertTrue(violates(change, "R1D0M1"))
        self.assertFalse(violates(change, "R1D1M1"))

    def test_non_person_subpopulations_do_not_gain_time_or_mode_choices(self):
        first = plan_choices(trip())
        timing = differences(first, plan_choices(trip(end="08:05:00")))
        mode = differences(first, plan_choices(trip(mode="bike")))
        route = differences(first, plan_choices(trip(links="a d c")))
        for group in ("freight", "commercial", "unspecified"):
            self.assertTrue(violates(timing, "R1D1M1", group))
            self.assertTrue(violates(mode, "R1D1M1", group))
            self.assertFalse(violates(route, "R1D1M1", group))

    def test_new_mode_path_is_retained_after_first_generation(self):
        observed = {}
        car = plan_choices(trip())
        bike = plan_choices(trip(mode="bike", links="a d c"))
        self.assertEqual(new_path_versions(car["trips"], observed), 0)
        self.assertEqual(new_path_versions(bike["trips"], observed), 0)
        self.assertEqual(new_path_versions(car["trips"], observed), 0)
        self.assertEqual(new_path_versions(bike["trips"], observed), 0)
        changed = plan_choices(trip(mode="bike", links="a e c"))
        change = differences(car, changed)
        change["trip_mode_road_path_variants"] = new_path_versions(changed["trips"], observed)
        self.assertEqual(change["trip_mode_road_path_variants"], 1)
        self.assertTrue(violates(change, "R0D0M1"))
        self.assertFalse(violates(change, "R1D0M1"))


if __name__ == "__main__":
    unittest.main()
