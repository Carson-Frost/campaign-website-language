"""Checks the screening, counting, ranking and address-handling rules on small made-up inputs.

  python -m unittest test_pipeline
"""
import json
import math
import re
import sys
import unittest
from collections import Counter

import analyze
import common
import sites
from match_fec import toks

sys.path.insert(0, str(common.ROOT / "site"))
import build_data  # noqa: E402


def words(n, word="garden"):
    return " ".join([word] * n)


class PartyGroupTest(unittest.TestCase):
    def test_labels_map_to_the_four_groups(self):
        cases = {
            "Democratic": "Democratic", "Democratic Party": "Democratic", "Democratic-Farmer-Labor": "Democratic",
            "Republican": "Republican", "Republican Party": "Republican",
            "No Party Affiliation": "Independent", "Independent": "Independent", "Unaffiliated": "Independent",
            "Libertarian Party": "Third party", "Green Party": "Third party", "Working Families Party": "Third party",
            "Independent Party of Oregon": "Third party",
            "": "Unknown",
        }
        for label, group in cases.items():
            self.assertEqual(common.party_group(label), group, label)

    def test_a_nominee_on_several_ballot_lines_belongs_to_the_major_party(self):
        cases = {
            "D / Working Families Party": "Democratic", "D / Independent / Working Families Party": "Democratic",
            "D / Independent Party of Oregon": "Democratic", "R / Conservative Party": "Republican", "R / L": "Republican",
            "R / Constitution Party": "Republican", "Working Families Party, Democratic Party": "Democratic",
            "Republican Party, Conservative Party, Independence Party": "Republican",
            "Serve America Movement Party, Libertarian Party": "Third party",
            "Libertarian Party, Independent Party of Oregon": "Third party",
        }
        for label, group in cases.items():
            self.assertEqual(common.party_group(label), group, label)


class AddressTest(unittest.TestCase):
    def test_wayback_links_are_unwrapped(self):
        self.assertEqual(sites.clean_site("https://web.archive.org/web/20200915id_/https://smithforcongress.com/"),
                         "https://smithforcongress.com/")

    def test_social_donation_reference_and_office_hosts_are_skipped(self):
        for url in ("https://www.facebook.com/smith", "https://secure.actblue.com/donate/smith",
                    "https://ballotpedia.org/Jane_Smith", "https://smith.house.gov/", "https://www.winred.com/x",
                    "https://mewe.com/group/5fc9af04", "https://steele4congress.gov"):
            self.assertEqual(sites.clean_site(url), "", url)
        self.assertEqual(sites.clean_site("smithforcongress.com"), "smithforcongress.com")

    def test_norm_site_drops_www_and_adds_a_scheme(self):
        self.assertEqual(sites.norm_site("www.Example.com/about"), ("example.com", "www.example.com"))
        self.assertEqual(sites.norm_site("https://www2.example.com"), ("example.com", "www2.example.com"))

    def test_main_host_accepts_bare_and_www_only(self):
        self.assertTrue(sites.main_host("https://www.example.com/a", "example.com"))
        self.assertTrue(sites.main_host("https://example.com/a", "example.com"))
        self.assertFalse(sites.main_host("https://store.example.com/a", "example.com"))
        self.assertFalse(sites.main_host("https://example.com.evil.net/a", "example.com"))

    def test_page_key_ignores_trailing_slash_and_case(self):
        self.assertEqual(sites.page_key("https://example.com/Issues/"), "/issues")
        self.assertEqual(sites.page_key("https://example.com"), "/")

    def test_links_keep_same_site_content_pages_only(self):
        html = ('<a href="/issues">Issues</a> <a href="/donate">Give</a> <a href="https://other.com/x">x</a> '
                '<a href="/">Home</a> <a href="https://example.com/about#team">About</a> <a href="/shop/hats">Shop</a>')
        self.assertEqual(sites.links(html, "https://example.com/", "example.com"),
                         ["https://example.com/issues", "https://example.com/about"])

    def test_choose_takes_every_saved_linked_page_and_no_other(self):
        cands = {k: None for k in ["/about", "/issues", "/random", "/blog/post", "/priorities", "/zzz"]
                 + [f"/issues/topic-{i}" for i in range(12)]}
        home_links = ["https://example.com/zzz", "https://example.com/issues", "https://example.com/about",
                      "https://example.com/blog/post", "https://example.com/not-saved"]
        home_links += [f"https://example.com/issues/topic-{i}/" for i in range(12)]
        picked = sites.choose(cands, home_links)
        self.assertEqual(len(picked), 15)  # no page limit
        self.assertEqual(picked[:2], ["/about", "/issues"])  # preferred names first
        self.assertNotIn("/blog/post", picked)  # skipped kind
        self.assertNotIn("/not-saved", picked)  # no capture in the window
        self.assertNotIn("/priorities", picked)  # saved, but the homepage does not link to it
        self.assertEqual(sites.choose(cands, []), [])  # a homepage with no links: nothing more to read

    def test_choose_with_no_homepage_takes_every_saved_page_but_skipped_kinds(self):
        cands = {k: None for k in ["/about", "/issues", "/blog/post", "/donate"] + [f"/issues/topic-{i}" for i in range(12)]}
        picked = sites.choose(cands, None)
        self.assertEqual(len(picked), 14)  # no page limit
        self.assertEqual(picked[:2], ["/about", "/issues"])
        self.assertNotIn("/blog/post", picked)
        self.assertNotIn("/donate", picked)

    def test_skip_matches_whole_path_words_only(self):
        for path in ["/preventing-gun-violence", "/restore-roe", "/student-loan-forgiveness", "/feeding-families",
                     "/joint-session", "/workshop", "/recontact"]:
            self.assertIsNone(sites.SKIP.search(path), path)
        for path in ["/donate", "/donations", "/give", "/give-now", "/events", "/event/rally", "/store", "/feed",
                     "/contact-us", "/join", "/shop/hats", "/wp-content/x", "/news/story", "/volunteers",
                     "https://secure.actblue.com/x", "/files/plan.pdf", "/page/2", "mailto:a@b.com"]:
            self.assertIsNotNone(sites.SKIP.search(path), path)


class CollectionGuardTest(unittest.TestCase):
    def pages(self, *sites_pages):
        """A pages file: for each (cand_key, site, [page texts]), its page lines then its status line."""
        import tempfile
        f = tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False, encoding="utf-8")
        for k, site, texts in sites_pages:
            f.writelines(json.dumps(dict(year="2024", cand_key=k, kind="page", text=t)) + "\n" for t in texts)
            f.write(json.dumps(dict(year="2024", cand_key=k, kind="status", site=site)) + "\n")
        f.close()
        return f.name

    def test_a_candidate_year_that_had_text_and_now_has_none_is_lost(self):
        prev = self.pages(("A", "a.com", ["words"]), ("B", "b.com", ["", "words"]), ("C", "c.com", [""]),
                          ("D", "d.com", ["words"]), ("E", "old-e.com", ["words"]), ("E", "e.com", []))
        new = self.pages(("A", "a.com", ["words"]), ("B", "b.com", [" "]), ("C", "c.com", []), ("E", "e.com", []))
        rows = [dict(year="2024", cand_key=k, website=f"www.{k.lower()}.com") for k in "ABCE"]
        # D left the input, and E's text came from a site it no longer has, so neither is lost
        self.assertEqual(sites.lost_text(prev, new, rows), [("2024", "B", "b.com")])

    def test_the_guard_stops_the_run_when_text_is_lost(self):
        import pathlib
        import shutil
        import tempfile
        d = pathlib.Path(tempfile.mkdtemp())
        rows = [dict(year="2024", cand_key="A", website="a.com")]
        shutil.copy(self.pages(("A", "a.com", ["words"])), d / "pages_x.prev.jsonl")
        shutil.copy(self.pages(("A", "a.com", [])), d / "pages_x.jsonl")
        with self.assertRaises(SystemExit) as stop:
            sites.guard(d / "pages_x.jsonl", rows)
        self.assertIn("2024 A", str(stop.exception.code))
        shutil.copy(self.pages(("A", "a.com", ["words"])), d / "pages_x.jsonl")
        sites.guard(d / "pages_x.jsonl", rows)  # nothing lost, no stop


class LiveModeTest(unittest.TestCase):
    def test_after_election_day_live_mode_reads_only_the_cache(self):
        self.assertFalse(sites.live_fetch_allowed(sites.date(2026, 11, 3), offline=False))
        self.assertTrue(sites.live_fetch_allowed(sites.date(2026, 11, 3), offline=True))
        self.assertTrue(sites.live_fetch_allowed(sites.date(2026, 11, 2), offline=False))


class CommonCrawlRecordTest(unittest.TestCase):
    def test_a_homepage_with_no_links_to_follow_reads_every_saved_page(self):
        import cc
        recs = [dict(url=f"https://example.com{p}", mime="text/html", timestamp="20241001000000")
                for p in ["/", "/issues", "/about", "/donate"]]
        real = cc.index, cc.record
        try:
            cc.index = lambda coll, domain: recs
            for home in ["", "<div id='app'></div><script src='/app.js'></script>"]:  # blocked, or built by script
                cc.record = lambda rec: home if rec["url"].endswith(".com/") else "<p>text</p>"
                got = [rec["url"] for _, rec, _ in cc.collect(dict(year="2024", website="example.com"))]
                self.assertEqual(got, ["https://example.com/", "https://example.com/about", "https://example.com/issues"])
        finally:
            cc.index, cc.record = real

    def test_a_page_the_antivirus_blocks_is_skipped_not_fatal(self):
        import cc
        rec = dict(filename="crawl-data/x.warc.gz", offset="1", length="2", url="https://example.com/a")

        def blocked(*a):
            raise OSError(22, "Invalid argument", "f.txt", 225)  # 225: the file contains a virus

        def opened_blocked(*a):  # what open() raises for a file Defender quarantined: errno only, no winerror
            raise OSError(22, "Invalid argument", "f.txt")

        def broken(*a):
            raise OSError(13, "Permission denied", "f.txt")
        real = cc.cached
        try:
            cc.cached = blocked
            self.assertEqual(cc.record(rec), "")
            cc.cached = opened_blocked
            self.assertEqual(cc.record(rec), "")
            cc.cached = broken
            with self.assertRaises(OSError):
                cc.record(rec)
        finally:
            cc.cached = real


class ParagraphScreenTest(unittest.TestCase):
    def test_ordinary_english_is_kept(self):
        self.assertEqual(analyze.para_kind("We will fight for lower prices and better schools in our district."), "")

    def test_page_code_is_dropped(self):
        self.assertEqual(analyze.para_kind("a{color:red;margin:0;padding:1px} b{font-size:12px;top:0}"), "page code")

    def test_browser_notice_is_dropped_as_page_code(self):
        self.assertEqual(analyze.para_kind("JavaScript is disabled in your browser. Please enable JavaScript for a better experience."),
                         "page code")
        self.assertEqual(analyze.para_kind("JavaScript is disabled"), "page code")

    def test_spam_needs_two_spam_words_or_a_spam_only_word(self):
        self.assertEqual(analyze.para_kind("Best slot gacor online casino jackpot"), "spam")
        self.assertEqual(analyze.para_kind("Thank you to Judi for her years of service to our community."), "")

    def test_placeholder_latin_is_dropped(self):
        self.assertEqual(analyze.para_kind("Lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod tempor"),
                         "placeholder text")

    def test_spanish_is_dropped_only_when_it_outweighs_english(self):
        self.assertEqual(analyze.para_kind("Nuestra campaña es por una comunidad que trabaja para su familia y con los demás"),
                         "not English")
        self.assertEqual(analyze.para_kind("We say que sera sera because the people of our state deserve a hearing"), "")

    def test_css_rules_leaked_into_text_are_removed(self):
        out = analyze.strip_css(".btn { color: red; } We fight for jobs")
        self.assertEqual(out.strip(), "We fight for jobs")
        self.assertEqual(analyze.strip_css("Plain text, no braces."), "Plain text, no braces.")

    def test_normalize_straightens_quotes_and_collapses_space(self):
        self.assertEqual(analyze.normalize("It’s  “time”\n now"), "It's \"time\" now")


class TokenTest(unittest.TestCase):
    def test_possessive_is_removed_and_hyphens_kept(self):
        self.assertEqual(analyze.tokens("Candidate's plan, 2nd-term"), ["candidate", "plan", "2nd-term"])

    def test_phrases_never_span_a_paragraph_break(self):
        c = analyze.gram_counts("a b c\nd e")
        self.assertEqual(set(c[2]), {"a b", "b c", "d e"})
        self.assertEqual(sum(c[1].values()), 5)
        self.assertEqual(set(c[3]), {"a b c"})

    def test_name_tokens_drop_suffixes(self):
        self.assertEqual(toks("Mary-Ann O'Neil Jr."), ["mary", "ann", "o", "neil"])


class ExclusionTest(unittest.TestCase):
    """analyzed_texts keeps 100-word campaign sites and records why it drops the others."""

    def run_case(self, text, dropped=None, name="Jane Smith"):
        key = ("2024", "H0XX00000")
        meta = {key: {"name": name, "year": "2024", "cand_key": key[1], "office": "House",
                      "party_group": "Democratic", "website": "x.com"}}
        loaded = (meta, {key: text}, {key: "cc"}, {}, {key: Counter(dropped or {})})
        _, _, _, _, _, excluded, analyzed = analyze.analyzed_texts(loaded=loaded)
        return key, excluded, analyzed

    def test_campaign_site_of_enough_words_is_analyzed(self):
        key, excluded, analyzed = self.run_case("voters " + words(120))
        self.assertIn(key, analyzed)
        self.assertEqual(excluded, {})

    def test_short_site_is_neither_analyzed_nor_excluded(self):
        key, excluded, analyzed = self.run_case("voters " + words(50))
        self.assertNotIn(key, analyzed)
        self.assertNotIn(key, excluded)

    def test_site_below_the_minimum_after_dropping_spanish_is_excluded(self):
        key, excluded, analyzed = self.run_case("voters " + words(60), {"not English": 80})
        self.assertEqual(excluded[key], "not English")
        self.assertNotIn(key, analyzed)

    def test_spam_domain_is_excluded(self):
        key, excluded, _ = self.run_case("voters " + words(120), {"spam": 300})
        self.assertEqual(excluded[key], "spam")

    def test_parked_domain_is_excluded(self):
        key, excluded, _ = self.run_case("This domain is for sale. " + words(120))
        self.assertEqual(excluded[key], "hosting error or parked domain")

    def test_text_with_no_name_and_no_campaign_word_is_excluded(self):
        key, excluded, _ = self.run_case(words(120, "tomato"))
        self.assertEqual(excluded[key], "no candidate name or campaign words")

    def test_a_site_with_no_sentence_of_its_own_is_excluded(self):
        sms = "Sign up for text updates! By participating, you agree to the terms & privacy policy for campaign messages. "
        for own in ("Home\nMeet Jane\nNews\nDonate\nEvents\n", "JOIN TEAM JANE SMITH SIGN UP TO STAY UP TO DATE FOR CONGRESS\n",
                    "The XYZ Doohickey Company was founded in 1971, and has been providing quality doohickeys to voters ever since.\n"):
            key, excluded, _ = self.run_case(own + sms * 12)
            self.assertEqual(excluded.get(key), "notices and menus only", own)
        key, excluded, analyzed = self.run_case("Jane Smith will fight for lower prices in our district.\n" + sms * 12)
        self.assertIn(key, analyzed)

    def test_candidate_surname_alone_is_enough(self):
        key, excluded, analyzed = self.run_case("Smith " + words(120, "tomato"))
        self.assertIn(key, analyzed)

    def test_hand_reviewed_sites_follow_the_review(self):
        meta = {("2026", "H4TX14111"): {"name": "Test Person", "year": "2026", "cand_key": "H4TX14111",
                                        "office": "House", "party_group": "Republican", "website": "x.com"}}
        key = ("2026", "H4TX14111")
        loaded = (meta, {key: "voters " + words(150)}, {key: "cc"}, {}, {key: Counter()})
        _, _, _, _, _, excluded, analyzed = analyze.analyzed_texts(loaded=loaded)
        self.assertEqual(excluded[key], "site-builder page titles only")


class ShareTest(unittest.TestCase):
    def test_share_is_candidates_using_over_candidates_analyzed(self):
        meta = {("2020", f"c{i}"): {"office": "House" if i < 3 else "Senate", "party_group": "Democratic"} for i in range(4)}
        analyzed = {("2020", "c0"): "working families first", ("2020", "c1"): "nothing here",
                    ("2020", "c2"): "Working Family tax relief", ("2020", "c3"): "working families, again and again"}
        pats = [("Economy and class", "working families", re.compile(r"\bworking famil(?:y|ies)\b", re.I))]
        rows = {(r[2], r[3], r[4]): r for r in analyze.share_rows(analyzed, meta, pats)}
        house = rows[("2020", "House", "Democratic")]
        self.assertEqual((house[5], house[6], house[7]), (2, 3, round(2 / 3, 4)))
        total = rows[("2020", "All", "Democratic")]
        self.assertEqual((total[5], total[6], total[7]), (3, 4, 0.75))

    def test_a_term_used_many_times_still_counts_once(self):
        meta = {("2020", "c0"): {"office": "House", "party_group": "Republican"}}
        pats = [("t", "border", re.compile(r"\bborder\b", re.I))]
        rows = analyze.share_rows({("2020", "c0"): "border " * 50}, meta, pats)
        self.assertEqual(rows[0][5], 1)


class CountedTest(unittest.TestCase):
    """What the site says was counted for each term."""

    TEXTS = {("2020", "a"): "Our unions. A UNION town. The Amalgamated Transit Union backs me.",
             ("2022", "a"): "The AMALGAMATED TRANSIT UNION, and the State of the Union.",
             ("2022", "b"): "The State of the Union, the State Of The Union, a credit union, my union and your union.",
             ("2022", "c"): "No use.", ("2022", "d"): "A union and a union.", ("2022", "e"): "Union jobs.",
             ("2022", "f"): "Union jobs at a credit union."}
    PARTY = {"a": "Democratic", "b": "Republican", "c": "Republican", "d": "Republican", "e": "Republican", "f": "Independent"}

    def setUp(self):
        meta = {k: {"party_group": self.PARTY[k[1]]} for k in self.TEXTS}
        self.unions = build_data.counted(self.TEXTS, meta, {"unions"})["unions"]

    def test_each_word_form_says_how_many_candidates_of_each_party_use_it(self):
        self.assertEqual(self.unions["words"], [["union", 2, 3], ["unions", 1, 0]])

    def test_a_word_often_written_in_small_letters_is_shown_that_way(self):
        # Headings and names capitalize ordinary words, so capitals are shown only where small letters are rare.
        text = {("2020", "a"): "Unions. Unions! Unions? Our unions. Medicare. Medicare, Medicare; Medicare: medicare"}
        out = build_data.counted(text, {("2020", "a"): {"party_group": "Democratic"}}, {"unions", "Medicare"})
        self.assertEqual((out["unions"]["words"], out["Medicare"]["words"]), ([["unions", 1, 0]], [["Medicare", 1, 0]]))

    def test_each_name_says_how_many_candidates_of_each_party_use_the_term_in_it(self):
        self.assertEqual(self.unions["names"], [["Amalgamated Transit Union", 2, 0]])

    def test_each_excluded_phrase_says_how_many_candidates_of_each_party_it_decides_a_use_for(self):
        self.assertEqual(self.unions["excluded"], [["State of the Union", 1, 1], ["credit union", 0, 1]])

    def test_sites_that_use_the_term_outside_names_are_grouped_by_times_used(self):
        self.assertEqual(self.unions["plain"], {"2022R": [[1, 1], [2, 2]]})

    def test_the_uses_left_without_a_name_can_be_counted(self):
        self.assertEqual(self.unions["named"], {"2020D": [[2, 0, 1]], "2022D": [[0, 0, 1]]})

    def test_the_sites_counted_files_agree_with_its_candidates(self):
        data = common.ROOT / "site" / "data"
        site = json.loads((data / "site.json").read_text(encoding="utf-8"))
        using = Counter((t, f"{c['year']}{c['party']}") for c in site["candidates"] for t in c.get("terms", []))
        counted = json.loads((data / "counted.json").read_text(encoding="utf-8"))
        self.assertEqual(len(counted), len(site["terms"]))
        for i, (t, c) in enumerate(zip(site["terms"], counted)):
            for y in common.YEARS:
                for p in "DR":
                    with self.subTest(term=t["term"], year=y, party=p):
                        cell = f"{y}{p}"
                        users = sum(n for _, n in c["plain"].get(cell, [])) + len(c["named"].get(cell, []))
                        self.assertEqual(users, using[i, cell])


class StatisticsTest(unittest.TestCase):
    def test_welch_t_matches_the_formula_by_hand(self):
        # Group a: relative frequencies 0.1, 0.3, 0.2 and group b: 0.0, 0.1 for one feature.
        a = (3, {"x": 0.6}, {"x": 0.01 + 0.09 + 0.04}, {"x": 3})
        b = (2, {"x": 0.1}, {"x": 0.01}, {"x": 1})
        vocab, t, ma, mb = analyze.welch(a, b)
        va = (0.14 - 3 * 0.2 ** 2) / 2
        vb = (0.01 - 2 * 0.05 ** 2) / 1
        expected = (0.2 - 0.05) / math.sqrt(va / 3 + vb / 2)
        self.assertEqual(vocab, ["x"])
        self.assertAlmostEqual(float(t[0]), expected, places=9)
        self.assertAlmostEqual(float(ma[0]), 0.2)
        self.assertAlmostEqual(float(mb[0]), 0.05)

    def test_welch_t_is_negative_when_the_second_group_is_higher(self):
        a = (3, {"x": 0.1}, {"x": 0.005}, {"x": 2})
        b = (3, {"x": 0.9}, {"x": 0.30}, {"x": 3})
        self.assertLess(float(analyze.welch(a, b)[1][0]), 0)

    def test_the_median_of_an_even_count_is_midway_between_the_middle_two(self):
        self.assertEqual(analyze.length_summary([400, 100, 301, 200]), [4, 200, 250.5, 400, 250])
        self.assertEqual(analyze.length_summary([300, 100, 200]), [3, 100, 200, 300, 200])

    def test_close_race_band_is_45_to_under_55(self):
        self.assertTrue(analyze.close(0.45))
        self.assertTrue(analyze.close(0.5))
        self.assertTrue(analyze.close(0.5499))
        self.assertFalse(analyze.close(0.55))
        self.assertFalse(analyze.close(0.4499))


class WindowTest(unittest.TestCase):
    def test_windows_end_on_election_day_and_start_where_named(self):
        import cc
        self.assertEqual(cc.bounds(2020, "60"), ("20200904", "20201103235959"))
        self.assertEqual(cc.bounds(2022, "120"), ("20220711", "20221108235959"))
        self.assertEqual(cc.bounds(2024, "year"), ("20240101", "20241105235959"))

    def test_every_window_crawl_list_holds_the_60_day_crawls(self):
        import cc
        for year, crawls in cc.CRAWLS.items():
            self.assertTrue(set(crawls) <= set(cc.YEAR_CRAWLS[year]))
            self.assertTrue(all(c.startswith(f"CC-MAIN-{year}-") for c in cc.YEAR_CRAWLS[year]))


if __name__ == "__main__":
    unittest.main()
