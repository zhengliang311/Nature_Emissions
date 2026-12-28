import unittest
from itertools import combinations

from emissions_estimands import (
    activity_intensity_contrast, behavior_shapley, paired_contrasts, reservoir_measures,
)


class EmissionsEstimandsTests(unittest.TestCase):
    def test_common_mass_policy_and_small_denominator(self):
        result = paired_contrasts(fixed_human_kg=100, fixed_eco_kg=95,
                                 adaptive_human_kg=110, adaptive_eco_kg=112,
                                 fixed_benefit_lower_bound_kg=4,
                                 adaptive_joint_kg=103, adaptive_policy_human_kg=101)
        self.assertEqual(result["fixed_benefit_kg"], 5)
        self.assertEqual(result["adaptation_increment_kg"], 7)
        self.assertEqual(result["preservation_margin_kg"], 7)
        self.assertEqual(result["package_delta_kg"], -7)
        self.assertEqual(result["eco_increment_under_policy_kg"], 2)
        self.assertAlmostEqual(result["AMF"], -0.4)
        unstable = paired_contrasts(fixed_human_kg=100, fixed_eco_kg=99.99,
                                   adaptive_human_kg=110, adaptive_eco_kg=112,
                                   fixed_benefit_lower_bound_kg=-0.02)
        self.assertIsNone(unstable["AMF"])

    def test_activity_cross_term_is_retained(self):
        result = activity_intensity_contrast(100, 120, 0.2, 0.18)
        self.assertAlmostEqual(result["delta_kg"], 1.6)
        self.assertAlmostEqual(sum(result[key] for key in (
            "activity_term_kg", "intensity_term_kg", "interaction_term_kg")), 1.6)

    def test_behavior_interaction_and_units(self):
        choices = ("route", "departure", "mode")
        effects = {}
        for size in range(4):
            for subset in combinations(choices, size):
                selected = frozenset(subset)
                effects[selected] = -5 + (4 if "route" in selected else 0) + (
                    2 if "mode" in selected else 0) + (6 if {"route", "mode"} <= selected else 0)
        result = behavior_shapley(effects)
        self.assertEqual(result["route"], 7)
        self.assertEqual(result["departure"], 0)
        self.assertEqual(result["mode"], 5)
        self.assertAlmostEqual(sum(result.values()), effects[frozenset(choices)]-effects[frozenset()])
        measures = reservoir_measures(3600, 10000, 3600, 2000)
        self.assertEqual(measures["accumulation_veh"], 1)
        self.assertEqual(measures["production_veh_km_per_h"], 10)
        self.assertEqual(measures["density_veh_per_lane_km"], 0.5)
        self.assertEqual(measures["flow_veh_per_h_per_lane"], 5)


if __name__ == "__main__":
    unittest.main()
