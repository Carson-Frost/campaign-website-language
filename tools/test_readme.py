"""Checks that every coverage number the README states matches results/coverage.csv, so a rerun that
changes coverage cannot leave a stale number in the README.

  python -m unittest test_readme
"""
import csv
import re
import unittest
from collections import defaultdict

from common import ROOT

PARTIES = ("Democratic", "Republican")


def coverage():
    """{(year, party): {column: count}} summed over House and Senate, Democratic and Republican only."""
    out = defaultdict(lambda: defaultdict(int))
    with open(ROOT / "results" / "coverage.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["party_group"] in PARTIES:
                for k in ("candidates", "website_known", "any_text", "min_words_met", "excluded", "analyzed"):
                    out[(r["year"], r["party_group"])][k] += int(r[k])
    return out


def pct(a, b):
    return round(100 * a / b)


class ReadmeCoverageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.readme = (ROOT / "README.md").read_text(encoding="utf-8")
        cls.cov = coverage()

    def total(self, key):
        return sum(c[key] for c in self.cov.values())

    def test_totals_paragraph(self):
        t = {k: self.total(k) for k in ("candidates", "website_known", "any_text", "min_words_met", "excluded", "analyzed")}
        expected = (
            f"Of {t['candidates']:,} Democratic and Republican general-election candidate-years, {t['website_known']:,} have",
            f"{t['any_text']:,} yielded some saved text",
            f"{t['min_words_met']:,} yielded at least 100 words",
            f"{t['excluded']} were excluded",
            f"**{t['analyzed']:,} analyzed**",
            f"The {t['website_known'] - t['any_text']:,}",
        )
        text = " ".join(self.readme.split())
        for phrase in expected:
            self.assertTrue(phrase in text, f"README does not say: {phrase}")

    def test_coverage_table(self):
        for (year, party), c in self.cov.items():
            cell = f"{c['analyzed']} of {c['candidates']} ({pct(c['analyzed'], c['candidates'])}%)"
            row = re.search(rf"^\| {year} \|(.*)$", self.readme, re.M)
            self.assertIsNotNone(row, year)
            dem, rep = [s.strip() for s in row.group(1).strip(" |").split("|")]
            self.assertEqual({"Democratic": dem, "Republican": rep}[party], cell, f"{year} {party}")

    def test_coverage_range_in_limitations(self):
        shares = [pct(c["analyzed"], c["candidates"]) for c in self.cov.values()]
        phrase = f"Coverage is {min(shares)}% to {max(shares)}% of the ballot"
        self.assertTrue(phrase in " ".join(self.readme.split()), f"README does not say: {phrase}")


if __name__ == "__main__":
    unittest.main()
