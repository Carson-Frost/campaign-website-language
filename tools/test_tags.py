"""Checks the outcome every match of a term gets (tags.py), on made-up text.

  python -m unittest test_tags
"""
import unittest

import tags
from terms import TERMS


def got(term, text):
    return [(u.outcome, u.kind) for u in tags.uses(term, text)]


class OutcomeTest(unittest.TestCase):
    def check(self, outcome, kind, cases):
        for term, text in cases:
            with self.subTest(term=term, text=text):
                self.assertEqual(got(term, text), [(outcome, kind)])

    def test_a_set_phrase_with_another_meaning_is_excluded(self):
        self.check("exclude", "", [
            ("unions", "In his State of the Union address"), ("unions", "Union County families"),
            ("unions", "a local credit union"), ("unions", "Union Pacific"), ("unions", "the European Union"),
            ("unions", "the American Conservative Union"), ("unions", "the American Civil Liberties Union")])

    def test_the_name_of_a_law_is_tagged(self):
        self.check("tag", "law", [
            ("inflation", "I voted for the Inflation Reduction Act."), ("voting rights", "the Voting Rights Act"),
            ("voting rights", "the John R. Lewis Voting Rights Advancement Act"),
            ("working families", "the Working Families Tax Cut"), ("tax cuts", "the Working Families Tax Cut"),
            ("American Dream", "the American Dream and Promise Act"), ("wars", "the War Powers Resolution"),
            ("national defense", "the National Defense Authorization Act"), ("Green New Deal", "the Green New Deal for Cities")])

    def test_the_name_of_a_group_is_tagged(self):
        self.check("tag", "group", [
            ("unions", "the Amalgamated Transit Union"), ("liberty", "the American Civil Liberties Union"),
            ("working families", "the Working Families Party"), ("freedom", "the House Freedom Caucus"),
            ("liberty", "Liberty University"), ("Democrats / Democratic Party", "the Orange County Democratic Party"),
            ("Citizens United", "End Citizens United"), ("law enforcement / police", "the Fraternal Order of Police"),
            ("law enforcement / police", "New York State Law Enforcement Officers Union"), ("LGBTQ", "the LGBTQ+ Victory Fund"),
            ("Democrats / Democratic Party", "Democrats of Napa Valley"), ("Democrats / Democratic Party", "King County Dems"),
            ("Republicans / Republican Party", "the Ohio GOP"), ("gun violence", "North Carolinians Against Gun Violence"),
            ("Republicans / Republican Party", "the Bronx Republican Party"), ("common sense", "Common Sense Media"),
            ("unions", "Masters, Mates & Pilots Maritime Union"), ("LGBTQ", "Florida LGBTQ+ Democratic Caucus"),
            ("equality", "Equality California"), ("progressive", "the Progressive Turnout Project"), ("conservative", "Young Conservatives of Texas"),
            ("conservative", "the American Conservative Union"), ("business", "the National Federation of Independent Business"),
            ("business", "Harvard Business School"), ("business", "the Wharton School of Business"), ("America First", "Latinos for America First"),
            ("clean air / clean water", "Clean Water Action"), ("poverty", "the Southern Poverty Law Center")])

    def test_any_other_use_is_ordinary(self):
        self.check("count", "", [
            ("unions", "I'll always stand with our unions."), ("inflation", "Inflation is crushing working families."),
            ("voting rights", "protect voting rights"), ("Democrats / Democratic Party", "the Democratic Party"),
            ("NRA", "an A rating from the NRA"), ("Citizens United", "overturn Citizens United"), ("Democrats / Democratic Party", "House Democrats"),
            ("Republicans / Republican Party", "the GOP agenda"),
            ("Republicans / Republican Party", "Montana GOP Sen. Steve Daines"), ("Democrats / Democratic Party", "the Democrats' Inflation Reduction Act"),
            ("Citizens United", "End Citizens United to get big money out"), ("liberty", "Liberty County"), ("national security", "the National Security Council"),
            ("Medicare", "Medicare and the Voting Rights Act"), ("Trump", "the Trump Administration"), ("corporations / corporate", "the Arizona Corporation Commission"),
            ("business", "the Small Business Administration"), ("economy / economic", "the White House Council of Economic Advisers"),
            ("Medicaid", "the Center for Medicare and Medicaid Services"), ("SNAP / food stamps", "SNAP benefits"), ("Green New Deal", "the Green New Deal"),
            ("America First", "the America First agenda"), ("communism / communist", "the Chinese Communist Party")])

    def test_a_name_stays_on_its_own_line(self):
        self.check("count", "", [("inflation", "Inflation\nReduction Act")])

    def test_what_counts_is_exactly_what_the_shares_count(self):
        text = "The State of the Union. My union, Union County and the Transit Union. Liberty University, a liberty."
        for _, term, finder in TERMS:
            kept = [(u.start, u.match) for u in tags.uses(term, text) if u.outcome != "exclude"]
            self.assertEqual(kept, [(m.start(), m.group()) for m in finder.finditer(text)], term)


class ReasonTest(unittest.TestCase):
    def test_each_outcome_says_what_decided_it(self):
        by = lambda term, text: [(u.by, u.name) for u in tags.uses(term, text)]
        self.assertEqual(by("unions", "the State of the Union"), [("skip: state of the union", "")])
        self.assertEqual(by("inflation", "the Inflation Reduction Act"),
                         [("name: inflation reduction act", "Inflation Reduction Act")])
        self.assertEqual(by("freedom", "the Freedom Caucus"), [("ends in: Caucus", "Freedom Caucus")])
        self.assertEqual(by("gun violence", "Coalition to Stop Gun Violence"),
                         [("starts with: Coalition to", "Coalition to Stop Gun Violence")])
        self.assertEqual(by("unions", "my union"), [("ordinary use", "")])


class NameTest(unittest.TestCase):
    """The name a tagged use is listed under."""

    def names(self, term, text):
        return [u.name for u in tags.uses(term, text)]

    def test_the_whole_name_is_given(self):
        self.assertEqual(self.names("unions", "endorsed by the Laborers' International Union of North America, and"),
                         ["Laborers' International Union of North America"])
        self.assertEqual(self.names("voting rights", "I cosponsored the Native American Voting Rights Act."),
                         ["Native American Voting Rights Act"])

    def test_a_name_goes_on_after_the_use(self):
        self.assertEqual(self.names("taxes", "Americans for Tax Reform"), ["Americans for Tax Reform"])
        self.assertEqual(self.names("Democrats / Democratic Party", "the Democratic Party of Orange County"),
                         ["Democratic Party of Orange County"])
        self.assertEqual(self.names("law enforcement / police", "the George Floyd Justice in Policing Act"),
                         ["George Floyd Justice in Policing Act"])

    def test_words_before_a_name_are_not_part_of_it(self):
        self.assertEqual(self.names("freedom", "Chairman Former House Freedom Caucus"), ["House Freedom Caucus"])
        self.assertEqual(self.names("freedom", "Sierra Club, Freedom Caucus"), ["Freedom Caucus"])
        self.assertEqual(self.names("voting rights", "For the People Act and Voting Rights Act"), ["Voting Rights Act"])

    def test_a_small_word_may_come_before_the_use(self):
        self.assertEqual(self.names("abortion", "cosponsored the No Taxpayer Funding for Abortion Act"),
                         ["No Taxpayer Funding for Abortion Act"])
        self.assertEqual(self.names("jobs", "the Infrastructure Investment and Jobs Act"), ["Infrastructure Investment and Jobs Act"])
        self.assertEqual(self.names("border", "voted for the Secure the Border Act"), ["Secure the Border Act"])
        self.assertEqual(self.names("discrimination", "the Student Non-Discrimination Act"), ["Student Non-Discrimination Act"])

    def test_spellings_of_one_name_share_the_most_common_one(self):
        shown = tags.spellings(["Pro-Choice Voters", "Pro-Choice Voters", "PRO CHOICE VOTERS", "Pro-Life Voters"])
        self.assertEqual(shown, {"Pro-Choice Voters": "Pro-Choice Voters", "PRO CHOICE VOTERS": "Pro-Choice Voters",
                                 "Pro-Life Voters": "Pro-Life Voters"})

    def test_a_name_that_holds_a_known_one_is_shown_as_the_known_one(self):
        shown = tags.spellings(["Voting Rights Act", "1965 Voting Rights Act", "John R. Lewis Voting Rights Act"])
        self.assertEqual(shown["1965 Voting Rights Act"], "Voting Rights Act")
        self.assertEqual(shown["John R. Lewis Voting Rights Act"], "John Lewis Voting Rights Advancement Act")


if __name__ == "__main__":
    unittest.main()
