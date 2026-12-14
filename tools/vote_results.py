"""General-election results for 2020-2026 candidates, used to compare analyzed and unanalyzed candidates.

2020 and 2022: FEC certified results (artifacts/fec/federalelections20xx.xlsx). 2024 and 2026: FEC has
published no congressional results workbook, so results come from Ballotpedia's vote boxes on each
district, at-large or Senate race page. 2026 pages are fetched into their own cache (bp_results) so the
pre-election copies in the candidate-list cache are not reused; 2026 counts are unofficial as of the fetch date.
A candidate is matched to a result within the race, by Ballotpedia page, then by name, and by FEC number
only for a name spelled in another way: the workbooks print another candidate's number beside some names.
A candidate wins with the most votes, or the most runoff votes where a race went to a runoff
(Georgia, Louisiana); Ballotpedia marks its own winners, and a race it has not called has none.
A ranked-choice race (Alaska, Maine) is won in the last round, and its votes are the first-round votes.
dem_two_party is the Democratic share of the Democratic and Republican vote in that race, a measure of how
partisan the seat was.

Reads artifacts/data/candidates.csv. Writes artifacts/data/results.csv
(year, office, state, district, fec_id, bp_url, vote_share, won, dem_two_party).
"""
import csv
import html
import re
import urllib.parse
from collections import defaultdict, namedtuple

import openpyxl

from common import ABBR, ART, DATA, corrections, text_of
from match_fec import Person, best_person, toks
from universe import page

STATE_OF = {v: k for k, v in ABBR.items()}
FEC_SHEETS = {"2020": ("federalelections2020.xlsx", "12. US Senate Results by State", "13. US House Results by State"),
              "2022": ("federalelections2022.xlsx", "7. US Senate Results by State", "8. US House Results by State")}


# One candidate's result in a race; person is a match_fec.Person, unopposed a race not put to a vote.
Entry = namedtuple("Entry", "person url votes won unopposed", defaults=(False,))


def num(v):
    return float(v) if isinstance(v, (int, float)) else 0.0


def fec_entry(name, votes, won, unopposed=False, fec_id=""):
    last, _, first = name.partition(",")
    return Entry(Person(fec_id, toks(last), toks(first), "", "", "", ""), "", votes, won, unopposed)


def same_page(a, b):
    return bool(a) and urllib.parse.unquote(html.unescape(a)) == urllib.parse.unquote(html.unescape(b))


def race_results(rows, entries, fixed=()):
    """{bp_url: vote_share, won, dem_two_party} for one race's candidate rows, from its Entry list.

    won is "" for everyone until exactly one entry is marked as the winner: Ballotpedia marks nobody in a
    race that is not called yet, and both candidates who advance from Louisiana's November ballot to a runoff.
    fixed is corrections(), where a winner decides such a race.
    """
    total, called = sum(e.votes for e in entries), sum(e.won for e in entries) == 1
    found, left = {}, list(entries)
    page = lambda r: next((e for e in left if same_page(e.url, r["bp_url"])), None)
    name = lambda r: next((e for e in left if e.person is best_person(r, [e.person for e in left])), None)
    number = lambda r: next((e for e in left if r["fec_id"] and e.person.fec_id == r["fec_id"]), None)
    for same in (page, name, number):
        for r in rows:
            e = None if r["bp_url"] in found else same(r)
            if e:
                found[r["bp_url"]] = e, r["party_group"]
                left.remove(e)
    d, rp = (sum(e.votes for e, g in found.values() if g == side) for side in ("Democratic", "Republican"))
    winner = next((r["bp_url"] for r in rows if (r["year"], r["bp_url"], "won") in fixed), None)
    won = lambda u, e: int(u == winner) if winner else int(e.won) if called else ""
    return {u: dict(vote_share=1.0 if e.unopposed else (e.votes / total if total else ""), won=won(u, e),
                    dem_two_party=round(d / (d + rp), 4) if d + rp else "") for u, (e, _) in found.items()}


def seat(office, dist):
    """The project's district code for a workbook row, or None for the rest of a House term, a separate race."""
    if office == "Senate":
        return "S2" if "UNEXPIRED" in dist.upper() else "S"
    number = re.match(r"\d+", dist)
    return None if "UNEXPIRED" in dist.upper() else f"{int(number.group()):02d}" if number else "00"


def fec_races(year):
    """{(office, state, district): [Entry]} from the certified results workbook."""
    name, sen, house = FEC_SHEETS[year]
    wb = openpyxl.load_workbook(ART / "fec" / name, read_only=True)
    races = defaultdict(dict)
    for office, sheet in (("Senate", sen), ("House", house)):
        for r in wb[sheet].iter_rows(min_row=3, values_only=True):
            st, dist, fid, cand, gen, runoff = r[1], seat(office, str(r[3] or "")), str(r[4] or "").strip(), r[8], r[15], r[17]
            if not fid or fid == "n/a" or not cand or dist is None or st not in STATE_OF:
                continue
            # A candidate on several ballot lines has several rows, and two candidates may share a printed number.
            c = races[(office, st, dist)].setdefault((fid, str(cand).split(",")[0].strip()), [str(cand), 0.0, 0.0, False])
            c[1] += num(gen)
            c[2] += num(runoff)
            c[3] |= isinstance(gen, str) and "unopposed" in gen.lower()
    out = {}
    for race, cands in races.items():
        cands = {k: v for k, v in cands.items() if v[1] or v[2] or v[3]}
        if cands:
            by_runoff = any(v[2] for v in cands.values())
            winner = max(cands, key=lambda k: (cands[k][3], cands[k][2] if by_runoff else cands[k][1]))
            out[race] = [fec_entry(v[0], v[1], k == winner, v[3], k[0]) for k, v in cands.items()]
    for office, st, dist in list(out):  # the 2020 workbook files Arizona's special election, its only race, under "S"
        if dist == "S":
            out.setdefault((office, st, "S2"), out[(office, st, dist)])
    return out


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def result_rows(table):
    """(bp_url, name, votes, row html) of the candidates in a vote box's table, without write-ins."""
    for tr in re.findall(r'<tr class="results_row[^"]*".*?</tr>', table, re.S):
        link = re.search(r'votebox-results-cell--text">.*?href="(https://ballotpedia\.org/[^"#]+)"[^>]*>(.*?)</a>', tr, re.S)
        nums = re.findall(r'votebox-results-cell--number">([\d,]+)\s*</td>', tr)
        if link and "Write-in" not in text_of(tr):
            yield link.group(1), text_of(link.group(2)), float(nums[0].replace(",", "")) if nums else 0.0, tr


def result_box(t, want, year=""):
    """The Entry list of the first vote box of that election year whose header fully matches want."""
    for m in re.finditer(r'<div class="(?:votebox|rcvvotebox)"', t):
        blk = t[m.start(): m.start() + 200000]
        nxt = re.search(r'<div class="(?:votebox|rcvvotebox)"', blk[20:])
        blk = blk[: nxt.start() + 20] if nxt else blk
        head = re.search(r'votebox-header-election-type">([^<]+)<', blk)
        if not head or not re.fullmatch(want, text_of(head.group(1))):
            continue
        if year and not re.search(rf"on \w+ \d+, {year}", blk):  # the page also shows earlier elections
            continue
        rounds = re.split(r'id="rcv_round(?=\d)', blk)[1:]  # last round first, and every round has every candidate
        ranked = {u for part in rounds or [blk] for u, _, _, tr in result_rows(part) if re.search(r">\s*Won \(", tr)}
        out = []
        for u, n, votes, tr in result_rows(rounds[-1] if rounds else blk):
            name = toks(n)
            won = u in ranked if rounds or ranked else "results_row winner" in tr
            out.append(Entry(Person("", name[-1:], name[:-1], "", "", "", ""), u, votes, won))
        return out
    return []


def bp_box(office, st, dist, year):
    """The Entry list of one race from its Ballotpedia page, or [] when no votes are counted yet."""
    state = STATE_OF[st]
    if office == "Senate":
        title = f"United States Senate {'special ' if dist == 'S2' else ''}election in {state}, {year}"
        want = (r"Special general" if dist == "S2" else r"General") + r" election for U\.S\. Senate " + re.escape(state)
    elif dist == "00":
        title = f"United States House of Representatives elections in {state}, {year}"
        want = r"General election for U\.S\. House " + re.escape(state) + r" At-large District"
    else:
        title = f"{state}'{'' if state.endswith('s') else 's'} {ordinal(int(dist))} Congressional District election, {year}"
        # Louisiana's November ballot is an all-party primary; a later general election there is its runoff.
        kind = r"Nonpartisan primary(?: election)?" if state == "Louisiana" else "General election"
        want = kind + r" for U\.S\. House " + re.escape(state) + r" District " + str(int(dist))
    try:
        box = result_box(page(title, "bp" if year == "2024" else "bp_results"), want, year)
    except RuntimeError as e:
        print("missing page:", title, e, flush=True)
        return []
    if not sum(e.votes for e in box):
        print("no votes yet:" if box else "no results box:", title, flush=True)
        return []
    if sum(e.won for e in box) != 1:
        print("not called yet:", title, flush=True)
    return box


def main():
    rows = list(csv.DictReader(open(DATA / "candidates.csv", encoding="utf-8")))
    races = defaultdict(list)
    for r in rows:
        races[(r["year"], r["office"], r["state"], r["district"])].append(r)
    fec = {y: fec_races(y) for y in FEC_SHEETS}
    res, fixed = {}, corrections()
    for race, cands in sorted(races.items()):
        entries = fec[race[0]].get(race[1:], []) if race[0] in fec else bp_box(*race[1:], race[0])
        res.update({(race, u): x for u, x in race_results(cands, entries, fixed).items()})
    out = []
    for r in rows:
        x = res.get(((r["year"], r["office"], r["state"], r["district"]), r["bp_url"]))
        out.append(dict(year=r["year"], office=r["office"], state=r["state"], district=r["district"], fec_id=r["fec_id"],
                        bp_url=r["bp_url"], **(x or dict(vote_share="", won="", dem_two_party=""))))
    with open(DATA / "results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print("results for", len(res), "of", len(rows))


if __name__ == "__main__":
    main()
