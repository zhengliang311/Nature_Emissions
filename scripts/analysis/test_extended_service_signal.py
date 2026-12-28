"""Check that the service fixture extends green without replacing transition order."""

import unittest

from run_controlled_human_service import extend_protected_green


class ExtendedServiceSignalTest(unittest.TestCase):
    def test_preserves_green_substates_and_following_yellow(self):
        source = {i + 100: s for i, s in enumerate(["rrr", "GGr", "GGr", "GGG", "yyr", "rrr"])}
        result = extend_protected_green(source, 100, 108, (0, 1), 5)
        self.assertEqual(list(result.values()), ["rrr", "GGr", "GGr", "GGG", "GGG", "GGG", "yyr", "rrr"])

    def test_does_not_shorten_a_long_green(self):
        source = {i: s for i, s in enumerate(["rr", "GG", "GG", "GG", "yy", "rr"])}
        self.assertEqual(extend_protected_green(source, 0, 6, (0, 1), 2), source)

    def test_does_not_extend_permissive_green(self):
        source = {i: s for i, s in enumerate(["rr", "Gg", "Gg", "yy", "rr"])}
        self.assertEqual(extend_protected_green(source, 0, 5, (0, 1), 6), source)

    def test_extended_red_keeps_yellow_duration(self):
        source = {i: s for i, s in enumerate(["rr", "GG", "GG", "yy", "rr"])}
        result = extend_protected_green(source, 0, 9, (0, 1), 2, 3)
        self.assertEqual(list(result.values()), ["rr", "rr", "rr", "GG", "GG", "yy", "rr", "rr", "rr"])


if __name__ == "__main__":
    unittest.main()
