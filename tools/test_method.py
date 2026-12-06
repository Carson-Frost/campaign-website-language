"""Checks that the Method tab and the README state the results of the check by a person, so neither goes live without them.

The deploy workflow runs this file before it stages the site, so it uses only the standard library.

  python test_method.py
"""
import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "site" / "app.js"


class MethodTab(unittest.TestCase):
    def test_the_sample_results_are_filled_in(self):
        found = re.search(r"const SAMPLE = \{ read: (\w+), right: (\w+) \};", APP.read_text(encoding="utf-8"))
        self.assertIsNotNone(found, "site/app.js has no SAMPLE line")
        read, right = found.groups()
        self.assertTrue(all(v.isdigit() for v in found.groups()), "SAMPLE in site/app.js still has a blank")
        self.assertTrue(0 < int(right) <= int(read), "SAMPLE in site/app.js has more right uses than uses read")

    def test_the_sample_results_match_the_first_round(self):
        first = [r for r in csv.DictReader(open(ROOT / "results" / "hand_check.csv", encoding="utf-8")) if r["round"] == "1"]
        found = re.search(r"const SAMPLE = \{ read: (\d+), right: (\d+) \};", APP.read_text(encoding="utf-8"))
        self.assertEqual(tuple(map(int, found.groups())), (len(first), sum(r["counted_as"] == "right" for r in first)))

    def test_the_readme_no_longer_says_nobody_has_checked(self):
        self.assertNotIn("No person has checked yet", (ROOT / "README.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
