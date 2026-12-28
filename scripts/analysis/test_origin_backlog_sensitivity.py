import unittest

from analyze_origin_backlog_emission_sensitivity import augmented_difference


class OriginBacklogTest(unittest.TestCase):
    def test_only_missing_source_time_is_added(self):
        self.assertEqual(augmented_difference(-4, 2, 0, 5), -4)
        self.assertEqual(augmented_difference(-4, 2, 0.4, 5), 0)
        self.assertEqual(augmented_difference(-4, 2, 1, 5), 6)


if __name__ == "__main__":
    unittest.main()
