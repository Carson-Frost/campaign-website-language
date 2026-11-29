"""Checks the two context rules every term is counted under (context.py).

  python -m unittest test_context
"""
import re
import unittest

import context


def counted(rx, text):
    return [m.group(0) for m in context.matches(re.compile(rx, re.I), text)]


class ProperNameTest(unittest.TestCase):
    def test_a_term_inside_a_bill_title_does_not_count(self):
        self.assertEqual(counted(r"\binflation\b", "I voted for the Inflation Reduction Act."), [])
        self.assertEqual(counted(r"\btax cuts?\b", "President Trump's Tax Cuts and Jobs Act"), [])
        self.assertEqual(counted(r"\bvoting rights\b", "Pass the John Lewis Voting Rights Act of 1965"), [])

    def test_a_term_inside_an_organization_caucus_or_award_does_not_count(self):
        self.assertEqual(counted(r"\bfreedoms?\b", "a member of the Freedom Caucus and a Medal of Freedom winner"), [])
        self.assertEqual(counted(r"\bhuman rights\b", "the Human Rights Campaign"), [])
        self.assertEqual(counted(r"\bunions?\b", "rated by the American Conservative Union"), [])
        self.assertEqual(counted(r"\bcitizens united\b", "End Citizens United backs her"), [])
        self.assertEqual(counted(r"\bright to life\b", "National Right to Life"), [])

    def test_a_state_right_to_life_group_is_a_name(self):
        self.assertEqual(counted(r"\bright to life\b", "endorsed by Texas Right to Life and Ohio Right To Life"), [])
        self.assertEqual(counted(r"\bright to life\b", "Protecting The Right to Life"), ["Right to Life"])
        self.assertEqual(counted(r"\bright to life\b", "every child has a right to life"), ["right to life"])

    def test_the_same_words_outside_a_name_count(self):
        text = "Inflation is crushing families. The Inflation Reduction Act made it worse."
        self.assertEqual(counted(r"\binflation\b", text), ["Inflation"])
        self.assertEqual(counted(r"\bbi-?partisan\b", "I passed bipartisan bills."), ["bipartisan"])
        self.assertEqual(counted(r"\bunions?\b", "Unions built the middle class."), ["Unions"])

    def test_a_term_that_is_the_whole_name_counts(self):
        self.assertEqual(counted(r"\baffordable care act\b", "protect the Affordable Care Act"), ["Affordable Care Act"])
        self.assertEqual(counted(r"\baffordab(?:le|ility)\b", "protect the Affordable Care Act"), [])

    def test_the_major_parties_are_not_outside_groups(self):
        self.assertEqual(counted(r"\brepublican(?:s|\s+party)?\b", "the Texas Republican Party"), ["Republican Party"])

    def test_a_name_starts_after_a_possessive_or_article(self):
        self.assertEqual(counted(r"\bbiden\b", "Joe Biden's State of the Union"), ["Biden"])
        self.assertEqual(counted(r"\bunions?\b", "Joe Biden's State of the Union"), [])

    def test_issue_headings_are_not_names(self):  # round 1 of the hand check
        self.assertEqual(counted(r"\bpublic safety\b", "Supporting Public Safety and Law Enforcement"), ["Public Safety"])
        self.assertEqual(counted(r"\bclimate\b", "Fighting For Climate Action"), ["Climate"])
        self.assertEqual(counted(r"\bsocial security\b", "the Social Security Trust Fund"), ["Social Security"])
        self.assertEqual(counted(r"\breproductive freedom\b", "protect reproductive freedom for all"), ["reproductive freedom"])

    def test_a_major_party_caucus_is_not_an_outside_group(self):
        self.assertEqual(counted(r"\brepublican\b", "elected Senate Republican Caucus Leader"), ["Republican"])
        self.assertEqual(counted(r"\bdemocratic\b", "Assistant Whip within the Democratic Caucus"), ["Democratic"])

    def test_a_name_never_runs_across_a_line(self):
        self.assertEqual(counted(r"\bveterans?\b", "Veterans\nLaw Enforcement Act"), ["Veterans"])


class EndorsementTest(unittest.TestCase):
    def test_an_endorsements_page_is_all_endorsement(self):
        lang, endo = context.split_page("https://x.com/endorsements/", ["Working families deserve better.", "AFL-CIO"])
        self.assertEqual(lang, [])
        self.assertEqual(len(endo), 2)

    def test_an_endorsement_sentence_leaves_and_the_rest_of_the_paragraph_stays(self):
        para = "I will fight for working families. I am proud to be endorsed by the Sierra Club."
        lang, endo = context.split_page("https://x.com/issues", [para])
        self.assertEqual(lang, ["I will fight for working families."])
        self.assertEqual(endo, ["I am proud to be endorsed by the Sierra Club."])

    def test_a_sentence_with_a_stance_and_an_endorsement_is_an_endorsement_passage(self):
        s = "I have a 100% pro-choice lifetime voting record and have been endorsed by Planned Parenthood."
        self.assertEqual(context.split_page("https://x.com/issues", [s]), ([], [s]))
        self.assertEqual(counted(r"\bpro-?choice\b", s), ["pro-choice"])  # counted in the all-mentions layer
        self.assertEqual(counted(r"\bparenthood\b", s), [])

    def test_legal_boilerplate_leaves_both_sides(self):  # Carson's ruling on line 1289
        fec = ("Contributions from corporations, labor unions, federal contractors, and foreign nationals are "
               "prohibited.")
        paid = "Paid for by Smith for Congress."
        own = "Unions built the middle class."
        out = []
        self.assertEqual(context.split_page("https://x.com/donate", [own + " " + fec, paid], out), ([own], []))
        self.assertEqual(out, [fec, paid])
        sms = "By providing your phone number, you are consenting to receive calls and texts. Msg & data rates may apply."
        self.assertEqual(context.split_page("https://x.com/", [sms]), ([], []))

    def test_policy_prose_about_paying_is_not_boilerplate(self):
        para = "The tax cuts were paid for by cutting Medicare for working families."
        self.assertEqual(context.split_page("https://x.com/issues", [para]), ([para], []))

    def test_a_rating_sentence_is_endorsement(self):
        lang, endo = context.split_page("https://x.com/about", ["I have an A+ rating from the NRA."])
        self.assertEqual((lang, endo), ([], ["I have an A+ rating from the NRA."]))

    def test_a_list_under_an_endorsed_by_heading_is_endorsement_until_the_menu(self):
        paras = ["Proudly Endorsed By", "President Donald J. Trump", "National Rifle Association", "Donate",
                 "Securing the border is my first job, and I will never stop working on it."]
        lang, endo = context.split_page("https://x.com/", paras)
        self.assertEqual(endo, paras[:3])
        self.assertEqual(lang, paras[3:])

    def test_endorsing_a_policy_is_not_an_endorsement(self):
        para = "He has endorsed legislation to support small businesses."
        self.assertEqual(context.split_page("https://x.com/about", [para]), ([para], []))
        news = "The AFL-CIO endorses Scott Colom for Senate."
        self.assertEqual(context.split_page("https://x.com/news", [news]), ([], [news]))

    def test_a_record_sentence_stays_language(self):
        para = "I voted to defund Planned Parenthood and passed bipartisan bills."
        self.assertEqual(context.split_page("https://x.com/record", [para]), ([para], []))


if __name__ == "__main__":
    unittest.main()
