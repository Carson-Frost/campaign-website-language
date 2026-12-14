"""Checks the term file (terms.toml), how its phrases are read, and what a few terms count and skip.

  python -m unittest test_terms
"""
import re
import unittest

from common import ROOT
from rule import NEAR, Finder
from terms import ADDED_TERMS, ENTRIES, TERMS, TOPIC_MAP, _TOPICS

FINDERS = {name: finder for _, name, finder in TERMS}


def found(finder, text):
    return [m.group() for m in finder.finditer(text)]


def uses(term, text):
    return found(FINDERS[term], text)


class NotationTest(unittest.TestCase):
    """How terms.toml writes a phrase."""

    def test_a_small_letter_matches_either_case_and_a_capital_only_a_capital(self):
        self.assertEqual(found(Finder(["union"]), "Union, UNION, union"), ["Union", "UNION", "union"])
        self.assertEqual(found(Finder(["Union"]), "Union, UNION, union"), ["Union", "UNION"])

    def test_a_phrase_is_whole_words(self):
        self.assertEqual(found(Finder(["union"]), "reunion unions union's"), ["union"])

    def test_a_space_matches_a_space_or_a_hyphen(self):
        self.assertEqual(found(Finder(["middle class"]), "middle class, middle-class, middleclass"),
                         ["middle class", "middle-class"])

    def test_a_star_is_the_rest_of_a_word(self):
        f = Finder(["union"], skip=["credit union*"])
        self.assertEqual(found(f, "a credit union, a trade union"), ["union"])
        self.assertEqual(found(Finder(["unions"], skip=["credit union*"]), "credit unions"), [])

    def test_state_is_any_states_name(self):
        f = Finder(["supreme court"], skip=["{state} supreme court"])
        self.assertEqual(found(f, "the North Carolina Supreme Court and the U.S. Supreme Court"), ["Supreme Court"])
        self.assertEqual(found(f, "the West Virginia Supreme Court"), [])

    def test_other_marks_are_themselves(self):
        self.assertEqual(found(Finder(["roe v. wade"]), "Roe v. Wade, Roe vs Wade"), ["Roe v. Wade"])


class FinderTest(unittest.TestCase):
    def test_a_word_outside_the_skip_phrase_still_counts(self):
        f = Finder(["union"], skip=["european union"])
        self.assertEqual(f.search("The European Union"), None)
        self.assertEqual(f.search("The European Union and my union").start(), 26)

    def test_a_phrase_under_unless_counts_although_a_skip_phrase_is_inside_it(self):
        f = Finder(["faith"], skip=["faith in"], unless=["faith in god"])
        self.assertEqual(found(f, "faith in government"), [])
        self.assertEqual(found(f, "faith in God"), ["faith"])

    def test_overlapping_skip_phrases_are_each_tried(self):
        f = Finder(["union"], skip=["state of the", "of the union"])
        self.assertEqual(found(f, "state of the union"), [])


class TermFileTest(unittest.TestCase):
    def test_names_are_distinct_and_every_entry_has_its_fields(self):
        self.assertEqual(len({e["name"] for e in ENTRIES}), len(ENTRIES))
        for e in ENTRIES:
            self.assertTrue(e["theme"] and e["meaning"] and e["words"], e["name"])
            self.assertLessEqual(set(e), {"name", "theme", "list", "meaning", "words", "skip", "unless"})
            self.assertIn(e["list"], ("plan", "abortion", "added", "groups", "gap", "author"))

    def test_the_lists_hold_their_terms(self):
        self.assertEqual((sum(e["list"] == "plan" for e in ENTRIES), len(ADDED_TERMS), len(TERMS)), (57, 8, 175))

    def test_every_word_is_found_and_every_phrase_is_about_one(self):
        plain = lambda p: p.replace("{state}", "Ohio").replace("*", "")
        for e in ENTRIES:
            words = Finder(e["words"])
            for w in e["words"]:
                self.assertTrue(words.search(plain(w)), (e["name"], w))
            for p in e.get("skip", []) + e.get("unless", []):
                self.assertLess(len(p), NEAR, (e["name"], p))
                ends = [plain(p), p.replace("*", "s").replace("{state}", "Ohio"), p.replace("*", "m"), plain(p) + " party"]
                self.assertTrue(any(words.search(t) for t in ends), (e["name"], p))

    def test_every_unless_phrase_overrides_a_skip_phrase(self):
        for e in ENTRIES:
            skip_only = Finder(e["words"], e.get("skip", ()))
            for p in e.get("unless", []):
                self.assertTrue(FINDERS[e["name"]].search(p.replace("*", "s")), (e["name"], p))

    def test_links_to_a_terms_older_name_still_work(self):
        slug = lambda name: re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        now = {slug(name) for name in FINDERS}
        data_js = (ROOT / "site" / "data.js").read_text(encoding="utf-8")
        renamed = dict(re.findall(r'"?([a-z-]+)"?: "([a-z-]+)"', re.search(r"const RENAMED = \{(.*?)\}", data_js, re.S)[1]))
        for older in ("democracy", "working people", "reproductive freedom / rights", "reproductive rights / freedom / health care", "radical left", "election integrity", "China", "Minimum wage",
                      "Prescription drugs", "Rural communities", "Republican Party", "Democratic Party", "American dream",
                      "foreign policy", "NARAL", "Teachers unions (NEA/AFT)"):
            self.assertIn(renamed.get(slug(older), slug(older)), now, older)

    def test_topics_name_real_terms(self):
        self.assertEqual({n for names in _TOPICS.values() for n in names} - set(FINDERS), set())
        self.assertEqual(set(TOPIC_MAP), set(FINDERS))


class RuleTest(unittest.TestCase):
    """A word counts, unless it sits in a set phrase where it means something else."""

    def check(self, term, counts=(), skips=()):
        for text in counts:
            self.assertTrue(uses(term, text), (term, text))
        for text in skips:
            self.assertEqual(uses(term, text), [], (term, text))

    def test_extreme(self):
        self.check("extremist / extremism",
                   ["MAGA extremists", "an extremist agenda", "violent extremism"],
                   ["extreme weather", "extreme Republicans", "extremely proud"])

    def test_reproductive(self):
        self.check("reproductive",
                   ["reproductive rights", "Reproductive Health", "reproductive care", "reproductive justice", "reproductive and maternal care"],
                   ["a career in reproductive biology"])

    def test_the_same_idea_in_other_words(self):
        self.check("abortion ban", ["a national ban on abortion", "voted to ban abortions"], ["abortion rights"])
        self.check("tax cuts", ["cut taxes", "cutting taxes"], ["raise taxes"])
        self.check("radical left / far left", ["the far-left agenda"], ["left the far north"])
        self.check("election integrity / security", ["the integrity of our elections", "election security"], ["won the election"])
        self.check("economic growth", ["grow our economy"], ["the economy"])
        self.check("renewable energy", ["invest in renewables", "renewable sources"])
        self.check("the swamp", ["the D.C. swamp", "the Washington swamp"], ["Swamp the Vote", "Cypress Island Swamp"])

    def test_unions(self):
        self.check("unions", ["National Farmers Union", "our union", "Make unions strong", "the Teachers Union of Union City"],
                   ["the European Union", "a credit union", "the State of the Union", "Union County",
                    "a more perfect union", "San Diego Union-Tribune", "Campbell Union High School"])

    def test_elites(self):
        self.check("elites", ["elites in Washington", "an elitist"], ["the elite 75th Ranger Regiment", "an elite team"])

    def test_faith(self):
        self.check("faith / God", ["a man of faith", "faith in God", "God bless"],
                   ["negotiate in good faith", "restore faith in government", "a leap of faith"])

    def test_supreme_court(self):
        self.check("Supreme Court", ["the Supreme Court", "the U.S. Supreme Court"],
                   ["the Texas Supreme Court", "a State Supreme Court justice",
                    "the Supreme Court of Ohio"])

    def test_democratic_is_the_system_or_the_party(self):
        idea = ["democratic institutions", "our Democratic institutions", "a democratic society", "democracy"]
        party = ["River City Democratic Club", "the Democratic Party", "the democratic nominee", "Democrats", "THE DEMOCRATIC PARTY"]
        self.check("democracy / democratic", idea, party)
        self.check("Democrats / Democratic Party", party, idea)

    def test_climate(self):
        self.check("climate", ["climate change", "our climate"], ["a better business climate", "the current political climate"])

    def test_names_count_when_the_word_keeps_its_meaning(self):
        self.check("freedom", ["the Freedom Caucus", "the Presidential Medal of Freedom"])
        self.check("health care", ["health care workers", "a health-care company"])
        self.check("corporations / corporate", ["a corporate law firm", "corporate greed", "Cerner Corporation"])
        self.check("artificial intelligence", ["a degree in artificial intelligence", "AI will change jobs"], ["said ai"])

    def test_the_name_of_a_law_counts(self):
        self.check("voting rights", ["the Voting Rights Act"])
        self.check("tax cuts", ["the Tax Cuts and Jobs Act", "the Working Families Tax Cut"])
        self.check("affordable / affordability", ["the Affordable Care Act"])
        self.check("inflation", ["inflation is high", "the Inflation Reduction Act"])
        self.check("American Dream", ["the American Dream", "the American Dream and Promise Act"])
        self.check("working families", ["a tax cut for working families", "the Working Families Tax Cuts"])

    def test_people_and_places_of_the_same_name(self):
        self.check("Biden", ["Biden's plan"], ["Hunter Biden"])
        self.check("Trump", ["Trump's agenda"], ["Donald Trump Jr.", "trumpet"])
        self.check("liberty", ["liberty and justice", "civil liberties", "Liberty University", "Liberty County"])
        self.check("woke", ["the woke left"], ["I woke up"])
        self.check("NARAL / Reproductive Freedom for All", ["endorsed by Reproductive Freedom for All"], ["protect reproductive freedom for all women"])

    def test_abortion_wordings(self):
        self.check("a woman's right to choose", ["women's freedom to choose"], ["the right to choose their own doctor"])
        self.check("pro-choice", ["pro-choice", "prochoice voters"])
        self.check("right to life / sanctity of life", ["the right to life"], ["the right to life, liberty and"])

    def test_wordings_the_author_marked(self):
        self.check("equity / equitable", ["racial equity", "an equitable economy"], ["private equity firms", "Actors' Equity"])
        self.check("rent / renters / tenants", ["rent is too high", "renters"], ["we never sell or rent your data"])
        self.check("wars", ["end endless wars", "the war in Ukraine"], ["a trade war", "the war on coal", "his war chest"])
        self.check("STEM", ["STEM education"], ["to stem the flow"])
        self.check("SNAP / food stamps", ["SNAP benefits", "food stamps"], ["a snap decision"])
        self.check("partisan / partisanship", ["partisan gridlock", "hyper-partisan"], ["non-partisan", "bi-partisan"])
        self.check("progressive", ["progressive values"], ["a progressive tax system"])
        self.check("both parties / both sides of the aisle", ["leaders in both parties", "both sides of the aisle"], ["both sides of the border"])
        self.check("the rich / the wealthy", ["the ultra-wealthy", "the rich"], ["the richest country in the world"])
        self.check("national debt / federal debt", ["our nation's debt", "the debt ceiling"], ["medical debt"])
        self.check("families", ["Montana families"], ["his family"])

    def test_wordings_that_joined_a_term(self):
        self.check("COVID-19 / coronavirus / pandemic", ["during the pandemic", "COVID-19"], ["prepare for the next pandemic"])
        self.check("immigration / immigrants / migrants", ["immigrants", "migrant workers", "immigration reform"])
        self.check("illegal immigration / aliens", ["illegal migrants"])
        self.check("spending", ["reckless overspending"])


if __name__ == "__main__":
    unittest.main()
