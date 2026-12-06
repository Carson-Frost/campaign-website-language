"""Checks how marked_wordings.py recounts the marked wordings, on made-up sites.

  python -m unittest test_marked_wordings
"""
import unittest

import marked_wordings


def sites(n, text, year="2020"):
    return {(year, f"c{i:03}"): text for i in range(n)}


class RecountTest(unittest.TestCase):
    def row(self, texts, wording):
        return next(r for r in marked_wordings.rows(texts) if r[0] == wording)

    def test_a_wording_counts_the_sites_that_use_it_and_a_new_term_its_term(self):
        r = self.row({**sites(120, "the economy"), **sites(3, "economic growth", "2022")}, "economy")
        self.assertEqual(r[1:6], ["new term", "economy / economic", 120, "economy / economic", 123])

    def test_a_reason_gives_its_counts_on_the_same_text(self):
        r = self.row({**sites(1200, "strong leadership"), ("2020", "x"): "conservative leadership"}, "leadership")
        self.assertEqual(r[5], 1)
        self.assertIn("(1,201 candidates)", r[8])

    def test_a_new_term_ruled_from_uses_read_here_counts_its_tested_wordings(self):
        r = self.row(sites(118, "an independent voice for the district"), "independent-minded")
        self.assertEqual(r[1:8], ["new term", "independent-minded / independent voice", 0,
                                  "independent-minded, and independent voice, leader or thinker", 118, 30, 29])

    def test_a_row_the_100_candidate_floor_now_disagrees_with_is_flagged(self):
        flagged = marked_wordings.off_the_floor(marked_wordings.rows(sites(99, "the economy and private equity")))
        self.assertIn("economy", flagged)
        self.assertNotIn("private equity", flagged)
        flagged = marked_wordings.off_the_floor(marked_wordings.rows(sites(100, "the economy and private equity")))
        self.assertNotIn("economy", flagged)
        self.assertIn("private equity", flagged)


if __name__ == "__main__":
    unittest.main()
