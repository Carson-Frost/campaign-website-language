"""Checks the question 3 tools on small made-up candidates.

  python -m unittest test_incumbency
"""
import unittest

import incumbency as inc


class SeatClass(unittest.TestCase):
    def test_close_band_is_45_to_under_55(self):
        self.assertEqual(inc.seat_class(0.45, "Democratic"), "close")
        self.assertEqual(inc.seat_class(0.5499, "Republican"), "close")
        self.assertEqual(inc.seat_class(0.55, "Democratic"), "safe own")
        self.assertEqual(inc.seat_class(0.55, "Republican"), "safe other")
        self.assertEqual(inc.seat_class(0.30, "Republican"), "safe own")
        self.assertEqual(inc.seat_class(0.30, "Democratic"), "safe other")
        self.assertIsNone(inc.seat_class(None, "Democratic"))


class Terciles(unittest.TestCase):
    def test_terciles_split_each_year_by_length(self):
        words = {("2022", f"c{i}"): i * 10 for i in range(6)} | {("2024", "a"): 5, ("2024", "b"): 1, ("2024", "c"): 9}
        t = inc.terciles(words)
        self.assertEqual([t[("2022", f"c{i}")] for i in range(6)], [0, 0, 1, 1, 2, 2])
        self.assertEqual((t[("2024", "b")], t[("2024", "a")], t[("2024", "c")]), (0, 1, 2))

    def test_ties_break_by_key(self):
        t = inc.terciles({("2022", "b"): 7, ("2022", "a"): 7, ("2022", "c"): 7})
        self.assertEqual((t[("2022", "a")], t[("2022", "b")], t[("2022", "c")]), (0, 1, 2))


class StratifiedDifference(unittest.TestCase):
    def test_equal_weights_across_strata(self):
        # Stratum 0: group mean 4 against 2 (difference 2); stratum 1: 10 against 4 (difference 6). Mean is 4,
        # though stratum 1 holds more candidates.
        values = [4, 2, 10, 10, 10, 4]
        group = [True, False, True, True, True, False]
        strata = [0, 0, 1, 1, 1, 1]
        self.assertAlmostEqual(inc.stratified_difference(values, group, strata), 4.0)

    def test_stratum_missing_a_group_is_skipped(self):
        self.assertAlmostEqual(inc.stratified_difference([1, 3, 5], [True, False, True], [0, 0, 1]), -2.0)


class Permutation(unittest.TestCase):
    def test_no_difference_gives_large_p(self):
        values = [1, 2, 3, 4] * 20
        group = [True, False, False, True] * 20
        strata = [0] * 80
        stat = lambda g: inc.stratified_difference(values, g, strata)
        obs, p = inc.permutation_test(stat, group, strata, n=999, seed=1)
        self.assertAlmostEqual(obs, 0.0)  # group True holds values 1 and 4, group False 2 and 3
        self.assertGreater(p, 0.05)

    def test_clear_difference_gives_small_p(self):
        values = [10] * 30 + [0] * 30
        group = [True] * 30 + [False] * 30
        strata = [0, 1] * 30
        stat = lambda g: inc.stratified_difference(values, g, strata)
        obs, p = inc.permutation_test(stat, group, strata, n=999, seed=1)
        self.assertAlmostEqual(obs, 10.0)
        self.assertAlmostEqual(p, 1 / 1000)

    def test_labels_shuffle_only_within_strata(self):
        # Every True label sits in stratum 0, whose values are all 5, so no shuffle can change the statistic.
        values = [5, 5, 0, 9]
        group = [True, False, False, True]
        strata = [0, 0, 1, 1]
        seen = set()
        stat = lambda g: seen.add(tuple(g)) or 0.0
        inc.permutation_test(stat, group, strata, n=50, seed=3)
        self.assertTrue(all(sum(g[:2]) == 1 and sum(g[2:]) == 1 for g in seen))


class TermTests(unittest.TestCase):
    def test_row_counts_interval_and_exact_test(self):
        people = [dict(uses={"x"}, flag=True)] * 6 + [dict(uses=set(), flag=True)] * 4 \
            + [dict(uses={"x"}, flag=False)] * 2 + [dict(uses=set(), flag=False)] * 8
        r = inc.term_test(people, "x", lambda c: c["flag"])
        self.assertEqual((r["a_using"], r["a_n"], r["b_using"], r["b_n"]), (6, 10, 2, 10))
        self.assertAlmostEqual(r["difference"], 0.4)
        self.assertLess(r["low"], 0.4)
        self.assertGreater(r["high"], 0.4)
        self.assertAlmostEqual(r["fisher_p"], 0.169802, places=5)  # R: fisher.test(matrix(c(6,4,2,8),2,byrow=TRUE))

    def test_people_outside_both_groups_are_left_out(self):
        people = [dict(uses={"x"}, flag=True), dict(uses=set(), flag=False), dict(uses={"x"}, flag=None)]
        r = inc.term_test(people, "x", lambda c: c["flag"])
        self.assertEqual((r["a_n"], r["b_n"]), (1, 1))


class Challengers(unittest.TestCase):
    def test_challenger_faces_an_incumbent_in_the_same_race(self):
        people = [dict(year="2022", race="WA-03", inc=True), dict(year="2022", race="WA-03", inc=False),
                  dict(year="2022", race="WA-04", inc=False), dict(year="2024", race="WA-03", inc=False)]
        self.assertEqual(inc.challenger_flags(people), [False, True, False, False])


if __name__ == "__main__":
    unittest.main()
