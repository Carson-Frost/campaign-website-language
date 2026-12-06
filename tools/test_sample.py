"""Checks how sample.py draws the uses a person reads, on made-up sites.

  python -m unittest test_sample
"""
import random
import unittest

import sample
from rule import Finder

UNION = Finder(["union", "unions"], skip=["credit union"])


class DrawTest(unittest.TestCase):
    def setUp(self):
        self.texts = {("2020", f"c{i:02}"): "our union and other unions" for i in range(50)}
        self.texts[("2020", "skipped")] = "a credit union"

    def draw(self, texts, seen=(), seed=1, size=10):
        return sample.draw(texts, UNION, set(seen), random.Random(seed), size)

    def test_one_use_from_each_of_size_different_sites(self):
        got = self.draw(self.texts)
        self.assertEqual(len(got), 10)
        self.assertEqual(len({k for k, _ in got}), 10)
        self.assertEqual({m.group() for _, m in got}, {"union", "unions"})

    def test_only_counted_uses_are_drawn(self):
        texts = {("2020", "a"): "a credit union", ("2020", "b"): "a credit union and my union"}
        self.assertEqual([(k[1], m.start()) for k, m in self.draw(texts)], [("b", 22)])

    def test_a_new_round_leaves_out_the_sites_already_read(self):
        first = {k for k, _ in self.draw(self.texts)}
        self.assertFalse(first & {k for k, _ in self.draw(self.texts, seen=first)})

    def test_the_same_seed_gives_the_same_draw(self):
        spans = lambda got: [(k, m.span()) for k, m in got]
        self.assertEqual(spans(self.draw(self.texts)), spans(self.draw(self.texts)))


if __name__ == "__main__":
    unittest.main()
