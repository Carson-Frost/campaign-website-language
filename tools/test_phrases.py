"""Checks which texts a skip or unless phrase decides, on made-up sites.

  python -m unittest test_phrases
"""
import unittest

import phrases

UNIONS = {"words": ["union"], "skip": ["credit union", "union county", "Union"], "unless": ["Union strong"]}


class DecidingTest(unittest.TestCase):
    def deciding(self, field, phrase, *texts):
        return phrases.deciding(UNIONS, field, phrase, dict(enumerate(texts)))

    def test_a_skip_phrase_decides_the_texts_it_removes_a_use_from(self):
        self.assertEqual(self.deciding("skip", "credit union", "a credit union and my union", "my union"), {0})

    def test_a_phrase_decides_nothing_where_another_covers_the_same_use(self):
        self.assertEqual(self.deciding("skip", "union county", "Union County", "union county"), {1})

    def test_an_unless_phrase_decides_the_texts_it_keeps_a_use_in(self):
        self.assertEqual(self.deciding("unless", "Union strong", "Union strong", "the Union"), {0})


if __name__ == "__main__":
    unittest.main()
