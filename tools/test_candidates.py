"""Checks how the candidate list gets its FEC numbers, seats, results and websites. The people, numbers
and votes are copied from the FEC and Ballotpedia files the project reads.

  python -m unittest test_candidates
"""
import unittest
from unittest import mock

import build_input
import choose_address
import match_fec
import universe
import vote_results


def person(fec_id, name, party, district, status="C", year="2022"):
    last, first = name.split(", ")
    return match_fec.Person(fec_id, match_fec.toks(last), match_fec.toks(first), party, district, status, year)


def row(name, group, district, incumbent=0, year="2022"):
    return dict(year=year, name=name, party_group=group, district=district, incumbent=str(incumbent),
                office="Senate" if district == "S" else "House")


class FecNumberTest(unittest.TestCase):
    """The FEC's general-election workbooks print another candidate's number beside some names."""

    def test_a_printed_number_that_belongs_to_someone_else_is_not_used(self):
        people = [person("H2IN04168", "BOOKWALTER, THOMAS CHARLES", "REP", "04"),
                  person("H8IN06129", "PENCE, GREGORY J.", "REP", "06", "I"),
                  person("H8IN07184", "CARSON, ANDRE", "DEM", "07", "I")]
        self.assertEqual(match_fec.fec_number(row("Greg Pence", "Republican", "06", 1), people, ["H2IN04168"]), "H8IN06129")
        self.assertEqual(match_fec.fec_number(row("André Carson", "Democratic", "07", 1), people, ["H2IN04168"]), "H8IN07184")

    def test_of_one_persons_registrations_the_one_for_this_seat_and_year_is_used(self):
        people = [person("H8NY11113", "ROSE, MAX", "DEM", "11", "I", "2020"), person("H2NY11140", "ROSE, MAX", "DEM", "11")]
        self.assertEqual(match_fec.fec_number(row("Max Rose", "Democratic", "11"), people, ["H8NY11113"]), "H2NY11140")

    def test_the_printed_number_settles_equal_registrations(self):
        people = [person("H4MO01142", "JONES, ANDREW", "REP", "01"), person("H2MO01179", "JONES, ANDREW", "REP", "01")]
        self.assertEqual(match_fec.fec_number(row("Andrew Jones Jr.", "Republican", "01"), people, ["H2MO01179"]), "H2MO01179")

    def test_two_candidates_with_one_name_are_told_apart_by_the_incumbent(self):
        people = [person("S4AK00214", "SULLIVAN, DAN", "REP", "00", "I"), person("S6AK00326", "SULLIVAN, DANIEL J", "REP", "00")]
        self.assertEqual(match_fec.fec_number(row("Daniel S. Sullivan", "Republican", "S", 1), people), "S4AK00214")
        self.assertEqual(match_fec.fec_number(row("Dan Sullivan", "Republican", "S"), people), "S6AK00326")

    def test_a_namesake_of_the_other_party_is_a_last_resort(self):
        people = [person("H4PA18131", "DOYLE, MICHAEL", "DEM", "18", "I"), person("H2PA12070", "DOYLE, MICHAEL", "REP", "12", "O")]
        self.assertEqual(match_fec.fec_number(row("Michael Doyle", "Republican", "12"), people, ["H4PA18131"]), "H2PA12070")
        self.assertEqual(match_fec.fec_number(row("Michael Doyle", "Republican", "12"), people[:1], ["H4PA18131"]), "H4PA18131")

    def test_entries_with_the_name_in_another_order_are_found(self):
        hinson = [person("S6IA00314", "ARENHOLZ, ASHLEY HINSON", "REP", "00", "O")]
        self.assertEqual(match_fec.fec_number(row("Ashley Hinson", "Republican", "S"), hinson), "S6IA00314")
        lalota = [person("H2NY01190", "NICK, LALOTA", "REP", "01", "I")]
        self.assertEqual(match_fec.fec_number(row("Nicholas J. LaLota", "Republican", "01", 1), lalota), "H2NY01190")

    def test_someone_else_with_the_surname_is_not_the_candidate(self):
        people = [person("H4NV03167", "JOHNSON, DREW", "REP", "03"), person("H6TN06262", "HENRY, JON", "REP", "06"),
                  person("H4NJ09194", "POU, NELIDA", "DEM", "09", "I")]
        for name in ("William Johnson", "Henry Ward III", "Aristotle Eliopoulos"):
            self.assertEqual(match_fec.fec_number(row(name, "Third party", "04"), people), "", name)


def cand(name, group, url="", incumbent=0):
    return dict(year="2024", office="House", state="AK", district="00", name=name, party_group=group, bp_url=url,
                incumbent=str(incumbent), fec_id="")


def box(title, rows, tail=""):
    return f'<div class="votebox"><h5 class="votebox-header-election-type">{title}</h5>{rows}{tail}</div>'


def tr(page, name, votes, winner=False, more=""):
    return (f'<tr class="results_row{" winner" if winner else ""}"><td class="votebox-results-cell--text">'
            f'<a href="https://ballotpedia.org/{page}">{name}</a> (R)</td><td class="votebox-results-cell--number"><div '
            f'class="outer_percentage">1.0</div></td><td class="votebox-results-cell--number">{votes}</td>{more}</tr>')


class ResultTest(unittest.TestCase):
    def test_two_candidates_with_one_printed_number_keep_their_own_votes(self):
        entries = [vote_results.fec_entry("Green, Mark E.", 245188, True), vote_results.fec_entry("Sreepada, Kiran", 95839, False)]
        rows = [cand("Mark Green", "Republican", "g"), cand("Kiran Sreepada", "Democratic", "s")]
        out = vote_results.race_results(rows, entries)
        self.assertEqual([out["g"]["won"], out["s"]["won"]], [1, 0])
        self.assertAlmostEqual(out["s"]["vote_share"], 0.281, places=3)
        self.assertEqual(out["g"]["dem_two_party"], 0.281)

    def test_a_misspelled_name_is_found_by_its_number(self):
        entries = [vote_results.fec_entry("Alderholt, Robert", 84, True, fec_id="H6AL04098"),
                   vote_results.fec_entry("Neighbors, Rick", 16, False, fec_id="H8AL04110")]
        row = dict(cand("Robert Aderholt", "Republican", "a", 1), fec_id="H6AL04098")
        self.assertEqual(vote_results.race_results([row], entries)["a"]["won"], 1)

    def test_a_number_never_moves_a_result_to_a_rival_who_has_one(self):
        entries = [vote_results.fec_entry("Green, Mark E.", 70, True, fec_id="H0TN07255"),
                   vote_results.fec_entry("Sreepada, Kiran", 30, False, fec_id="H0TN07255")]
        rows = [dict(cand("Kiran Sreepada", "Democratic", "s"), fec_id="H0TN07255"),
                dict(cand("Mark Green", "Republican", "g", 1), fec_id="H8TN07076")]
        out = vote_results.race_results(rows, entries)
        self.assertEqual([out["s"]["won"], out["g"]["won"]], [0, 1])

    def test_a_ranked_choice_race_is_won_in_the_last_round_with_first_round_votes(self):
        cell = '<td class="votebox-results-cell--number">1,627</td><td class="votebox-results-cell--number">{}</td>'
        html = box("General election for U.S. House Alaska At-large District",
                   '<div id="rcv_round2ab">' + tr("Begich", "Nicholas Begich", "140,346", more=cell.format("Won (2)"))
                   + tr("Peltola", "Mary Peltola", "132,961", more=cell.format("2"))
                   + tr("Hafner", "Eric Hafner", "0", winner=True, more=cell.format("1")) + "</div>"
                   '<div id="rcv_round1ab">' + tr("Begich", "Nicholas Begich", "130,000", more=cell.format("Won (2)"))
                   + tr("Peltola", "Mary Peltola", "120,000", more=cell.format("2"))
                   + tr("Hafner", "Eric Hafner", "10,000", winner=True, more=cell.format("1")) + "</div>")
        got = vote_results.result_box(html, "General election for U\.S\. House Alaska At-large District")
        self.assertEqual([(e.url.rsplit("/", 1)[-1], e.votes, e.won) for e in got],
                         [("Begich", 130000, True), ("Peltola", 120000, False), ("Hafner", 10000, False)])

    def test_a_race_not_called_yet_has_votes_and_no_winner(self):
        got = vote_results.result_box(box("General election", tr("A", "Ann Adams", "51") + tr("B", "Bo Banks", "49")), "General election")
        out = vote_results.race_results([cand("Ann Adams", "Democratic", "https://ballotpedia.org/A")], got)
        self.assertEqual(out["https://ballotpedia.org/A"], {"vote_share": 0.51, "won": "", "dem_two_party": 1.0})

    def test_a_ranked_choice_race_with_one_round_has_its_winner(self):
        won = '<td class="votebox-results-cell--number">0</td><td class="votebox-results-cell--number">{}</td>'
        got = vote_results.result_box(box("General election", tr("P", "Chellie Pingree", "249,798", more=won.format("Won (1)"))
                                          + tr("R", "Ronald Russell", "154,849", more=won.format("1"))), "General election")
        self.assertEqual([e.won for e in got], [True, False])

    def test_two_who_advance_to_a_runoff_have_not_won(self):
        got = vote_results.result_box(box("Nonpartisan primary election", tr("M", "Pat Moore", "40", True)
                                          + tr("F", "Gabe Firment", "39", True) + tr("C", "Misti Cordell", "21")),
                                      "Nonpartisan primary election")
        out = vote_results.race_results([cand("Pat Moore", "Democratic", "https://ballotpedia.org/M")], got)
        self.assertEqual(out["https://ballotpedia.org/M"]["won"], "")

    def test_an_earlier_election_on_the_same_page_is_not_read(self):
        old = box("General election", "<p>won on November 5, 2024.</p>" + tr("A", "Ann Adams", "51", True))
        new = box("General election", "<p>won on November 3, 2026.</p>" + tr("B", "Bo Banks", "60", True))
        self.assertEqual([e.url[-1] for e in vote_results.result_box(old + new, "General election", "2026")], ["B"])

    def test_a_winner_in_the_corrections_decides_a_race_the_page_has_not_called(self):
        got = vote_results.result_box(box("General election", tr("A", "Ann Adams", "51") + tr("B", "Bo Banks", "49")), "General election")
        rows = [cand("Ann Adams", "Democratic", "https://ballotpedia.org/A"), cand("Bo Banks", "Republican", "https://ballotpedia.org/B")]
        fixed = {("2024", "https://ballotpedia.org/A", "won"): "1"}
        self.assertEqual([x["won"] for x in vote_results.race_results(rows, got, fixed).values()], [1, 0])

    def test_a_candidate_whose_page_was_renamed_is_found_by_name(self):
        got = vote_results.result_box(box("General election", tr("Buddy_Carter", "Buddy Carter", "62", True)
                                          + tr("O%27Halleran", "Tom O'Halleran", "38")), "General election")
        rows = [cand("Earl Carter", "Republican", "https://ballotpedia.org/Earl_Carter"),
                cand("Tom O'Halleran", "Democratic", "https://ballotpedia.org/O'Halleran")]
        out = vote_results.race_results(rows, got)
        self.assertEqual([out[r["bp_url"]]["won"] for r in rows], [1, 0])


LISTED = ('<span style="font-weight: bold">General election candidates</span><ul><li><a href="https://ballotpedia.org/Mike_Rogers">'
          'Mike Rogers</a> (Incumbent) (Republican Party)</li></ul>')


def h3(head_id):
    return f'<h3><span class="mw-headline" id="{head_id}">x</span></h3>'


class CandidateListTest(unittest.TestCase):
    def test_a_district_whose_general_election_is_only_a_vote_box_is_on_the_list(self):
        page = ('<span id="Candidates"></span>' + h3("District_1")
                + box("General election for U.S. House Alabama District 1", tr("Jerry_Carl", "Jerry Carl", "58", True))
                + h3("Primary_held_August_11") + box("Republican primary for U.S. House Alabama District 1", tr("Jay", "Jay Doe", "9"))
                + h3("District_3") + LISTED + '<span id="Voting_information"></span>')
        rows = universe.district_lists(2026, "Alabama", page)
        self.assertEqual([(r["district"], r["name"], r["party_group"]) for r in rows],
                         [("01", "Jerry Carl", "Republican"), ("03", "Mike Rogers", "Republican")])

    def test_names_and_pages_with_an_apostrophe_are_kept_as_written(self):
        page = box("General election for U.S. Senate Oklahoma", tr("N&#39;Kiyla_Thomas", "N&#39;Kiyla Thomas", "39"))
        with mock.patch.object(universe, "fetch", return_value=page):
            got = universe.votebox(universe.page("United States Senate election in Oklahoma, 2026"),
                                   "General election for U\.S\. Senate Oklahoma")
        self.assertEqual(got[0][:2], ("N'Kiyla Thomas", "https://ballotpedia.org/N'Kiyla_Thomas"))


class CollectionListTest(unittest.TestCase):
    def test_one_person_on_two_ballots_in_a_year_is_one_candidate_year(self):
        rows = [dict(cand("Adam Schiff", "Democratic", "x/Adam_Schiff"), fec_id="S4CA00555", district=d) for d in ("S", "S2")]
        self.assertEqual([k for k, _ in build_input.candidate_years(rows)], ["S4CA00555"])

    def test_two_people_with_one_number_stop_the_build(self):
        rows = [dict(cand(n, "Republican", "x/" + n), fec_id="H8PA05071") for n in ("Glenn Thompson", "Preston Nouri")]
        with self.assertRaisesRegex(ValueError, "Preston Nouri"):
            build_input.candidate_years(rows)

    def test_a_correction_that_names_no_candidate_stops_the_build(self):
        rows = [dict(cand("Marlin Stutzman", "Republican", "x/Marlin_Stutzman"), fec_id="H0IN03198")]
        build_input.check_corrections({("2024", "x/Marlin_Stutzman", "website"): "gomarlin.com"}, rows)
        with self.assertRaisesRegex(ValueError, "Marlin_A._Stutzman"):
            build_input.check_corrections({("2024", "x/Marlin_A._Stutzman", "website"): "gomarlin.com"}, rows)

    def test_a_corrected_website_replaces_the_one_on_form_1(self):
        r = dict(cand("Andrea Salinas", "Democratic", "x/Andrea_Salinas"), fec_id="H2OR06066")
        fec = {("2024", "H2OR06066"): "jasonminnicozzi.com"}
        fixed = {("2024", "x/Andrea_Salinas", "website"): "andreasalinasfororegon.com"}
        self.assertEqual(build_input.addresses(r, fec, {}, {}, {}), [["jasonminnicozzi.com", "fec_form1"]])
        self.assertEqual(build_input.addresses(r, fec, {}, {}, fixed), [["andreasalinasfororegon.com", "corrected"]])
        self.assertEqual(build_input.addresses(r, fec, {}, {}, {("2024", "x/Andrea_Salinas", "website"): ""}), [])

    def test_the_addresses_are_the_fec_form_then_ballotpedia_each_site_once(self):
        r = dict(cand("Luke Bronin", "Democratic", "x/Luke_Bronin"), fec_id="H6CT01")
        got = build_input.addresses(r, {("2024", "H6CT01"): "www.lukebronin.com"},
                                    {("x/Luke_Bronin", "2024"): "https://broninforcongress.com/issues"},
                                    {"x/Luke_Bronin": "https://lukebronin.com/"}, {})
        self.assertEqual(got, [["www.lukebronin.com", "fec_form1"], ["https://broninforcongress.com/issues", "ballotpedia_quote"]])


class ChooseAddressTest(unittest.TestCase):
    """When the first address has no usable text, the next one is tried."""

    def test_the_first_address_with_usable_text_is_used(self):
        self.assertEqual(choose_address.choose(["fec.com", "bp.com"], {"fec.com": True, "bp.com": True}), "fec.com")
        self.assertEqual(choose_address.choose(["fec.com", "bp.com"], {"fec.com": False, "bp.com": True}), "bp.com")

    def test_an_address_that_was_never_collected_comes_next(self):
        self.assertEqual(choose_address.choose(["fec.com", "bp.com"], {"fec.com": False}), "bp.com")
        self.assertEqual(choose_address.choose(["fec.com", "bp.com"], {}), "fec.com")

    def test_the_first_address_stays_when_none_has_usable_text(self):
        self.assertEqual(choose_address.choose(["fec.com", "bp.com"], {"fec.com": False, "bp.com": False}), "fec.com")
        self.assertEqual(choose_address.choose([], {}), "")


if __name__ == "__main__":
    unittest.main()
