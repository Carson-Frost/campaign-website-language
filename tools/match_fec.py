"""Attach FEC candidate IDs to the Ballotpedia candidate lists for every year.

Matches each candidate within the state and office against the FEC candidate master file of that election
(artifacts/fec/cn{yy}.zip) by name, party, status and district (see fec_number()).
Reads artifacts/data/candidates_bp_2020_2022_2024.csv and candidates_bp_2026.csv.
Drops candidates the FEC's certified results list as unopposed in the general (see unopposed()).
Writes artifacts/data/candidates.csv (the project's candidate list) and, as a cross-check against the
FEC general-election lists for 2020-2024 (candidates_fec.csv), results/list_crosscheck.csv.
"""
import csv
import functools
import io
import re
import unicodedata
import zipfile
from collections import Counter, namedtuple

from common import ART, DATA, ROOT, corrections, party_group

SUFFIX = {"jr", "sr", "ii", "iii", "iv", "v", "md", "phd", "dr", "mr", "mrs", "ms"}
LISTS = ("candidates_bp_2020_2022_2024.csv", "candidates_bp_2026.csv")
# One entry of an FEC file; status is I for an incumbent, and year the latest election it registered for.
Person = namedtuple("Person", "fec_id last first party district status year")
GROUPS = ("Democratic", "Republican", "Independent", "Third party")


def toks(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return [t for t in re.findall(r"[a-z]+", s) if t not in SUFFIX]


@functools.cache
def fec_people(year):
    """{(state, office): [Person]} from the FEC candidate master file of that election."""
    people = {}
    z = zipfile.ZipFile(ART / "fec" / f"cn{year % 100}.zip")
    for line in io.TextIOWrapper(z.open("cn.txt"), encoding="latin-1"):
        f = line.rstrip("\n").split("|")
        if f[5] not in ("H", "S"):
            continue
        last, _, first = f[1].partition(",")
        people.setdefault((f[4], "Senate" if f[5] == "S" else "House"), []).append(
            Person(f[0], toks(last), toks(first), f[2], f[6].zfill(2), f[7], f[3]))
    return people


def given(name, p, letters):
    """Whether a given name of the candidate starts like one of p's, in its first letters."""
    return any(a[:letters] == b[:letters] for a in p.first + p.last for b in toks(name)[:-1])


def same_person(name, p):
    """Whether p can be the candidate: the same surname, or p's entry with its parts out of order.

    The master file has entries such as "ARENHOLZ, ASHLEY HINSON" for Ashley Hinson and "NICK, LALOTA"
    for Nick LaLota, and one list may join or spell a name in another way ("GreyBull", "Grey Bull").
    """
    nt, joined = toks(name), "".join(p.last)
    if not joined:
        return False
    spelled = len(joined) >= 5 and joined in "".join(nt) and given(name, p._replace(last=[]), 2)
    return p.last[-1] in nt[1:] or spelled or (nt[-1] in p.last + p.first and given(name, p, 2))


OPPOSITE = {"Democratic": ("REP",), "Republican": ("DEM", "DFL")}


def fec_number(r, people, listed=()):
    """The FEC candidate number of r, a row of the candidate list, or "".

    people holds the master file's entries for r's state and office. listed holds the numbers the FEC's own
    general-election list prints beside r's name. They settle a choice between one person's duplicate
    registrations, but the lists print another candidate's number beside some names. So a number is taken
    only from a master entry that can be this person, and the entry that agrees with r on the most of
    given name, election year, district, status and printed number wins. Among entries with the surname,
    one of the opposite major party is a last resort.
    """
    def fit(p):
        seat = p.district == (r["district"] if r["office"] == "House" else "00")
        agree = (given(r["name"], p, 1), p.year == r["year"], seat, (p.status == "I") == bool(int(r["incumbent"])),
                 p.fec_id in listed)
        return p.party not in OPPOSITE.get(r["party_group"], ()), sum(agree), seat, toks(r["name"])[0] in p.first

    def plausible(p):
        return p.fec_id in listed or given(r["name"], p, 1) or (p.year == r["year"] and fit(p)[2])

    fits = [p for p in people if same_person(r["name"], p) and plausible(p)]
    return max(fits, key=fit).fec_id if fits else next(iter(listed), "")


def best_person(r, people):
    """The entry of one race's list that is r, a row of the candidate list, or None."""
    return max((p for p in people if same_person(r["name"], p)),
               key=lambda p: (p.party == r["party_group"], given(r["name"], p, 2), given(r["name"], p, 1)), default=None)


def ballot_people(fec):
    """{(year, state, office, district): [Person]} from the FEC general-election lists (2020-2024)."""
    people = {}
    for r in fec:
        last, _, first = r["name"].partition(",")
        people.setdefault((r["year"], r["state"], r["office"], r["district"]), []).append(
            Person(r["fec_id"], toks(last), toks(first), r["party_group"], r["district"], "", r["year"]))
    return people


def listed_numbers(r, people):
    """The numbers (a row may carry several) printed beside r's name on the FEC general-election list."""
    best = best_person(r, people)
    return best.fec_id.split(",") if best else []


def unopposed():
    """Races (year, state, office, district) the FEC's certified results mark "Unopposed" in the general
    election (2020 and 2022). Florida and Louisiana declare such candidates elected without printing the
    race on the November ballot, so they are outside the project's list of candidates on that ballot."""
    from vote_results import FEC_SHEETS, fec_races
    return {(year, *race) for year in FEC_SHEETS for race, entries in fec_races(year).items()
            if any(e.unopposed for e in entries)}


def main():
    rows = [r for name in LISTS for r in csv.DictReader(open(DATA / name, encoding="utf-8"))]
    fec = list(csv.DictReader(open(DATA / "candidates_fec.csv", encoding="utf-8")))
    for r in fec:
        r["fec_id"] = ",".join(i.strip() for i in r["fec_id"].split(",") if i.strip())
    ballot, fixed = ballot_people(fec), corrections()
    for r in rows:
        r["party_group"] = party_group(r["party"])
        people = fec_people(int(r["year"])).get((r["state"], r["office"]), [])
        listed = listed_numbers(r, ballot.get((r["year"], r["state"], r["office"], r["district"]), []))
        r["fec_id"] = fixed.get((r["year"], r["bp_url"], "fec_id")) or fec_number(r, people, listed)
    off_ballot = unopposed()
    race = lambda r: (r["year"], r["office"], r["state"], r["district"])
    print("not on the November ballot (unopposed):", [(r["year"], r["name"]) for r in rows if race(r) in off_ballot])
    rows = [r for r in rows if race(r) not in off_ballot]
    cols = ["year", "office", "state", "district", "name", "party", "party_group", "incumbent", "fec_id", "bp_url", "ballot"]
    with open(DATA / "candidates.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print("matched", sum(bool(r["fec_id"]) for r in rows), "of", len(rows))

    bp_ids = {(r["year"], r["fec_id"]) for r in rows if r["fec_id"]}
    fec_ids = {(r["year"], i) for r in fec for i in r["fec_id"].split(",")}
    n_bp, n_fec = Counter(), Counter()
    both_bp, both_fec = Counter(), Counter()
    for r in rows:
        n_bp[(r["year"], r["party_group"])] += 1
        both_bp[(r["year"], r["party_group"])] += (r["year"], r["fec_id"]) in fec_ids
    for r in fec:
        n_fec[(r["year"], r["party_group"])] += 1
        both_fec[(r["year"], r["party_group"])] += any((r["year"], i) in bp_ids for i in r["fec_id"].split(","))
    (ROOT / "results").mkdir(exist_ok=True)
    with open(ROOT / "results" / "list_crosscheck.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["year", "party_group", "ballotpedia", "fec", "ballotpedia_on_fec_list", "fec_on_ballotpedia_list"])
        for y in sorted({r["year"] for r in rows}):
            for g in GROUPS:
                k = (y, g)
                w.writerow([y, g, n_bp[k], n_fec[k] if y != "2026" else "", both_bp[k] if y != "2026" else "",
                            both_fec[k] if y != "2026" else ""])
                print(y, g, "BP", n_bp[k], "FEC", n_fec[k], "BP on FEC", both_bp[k], "FEC on BP", both_fec[k])


if __name__ == "__main__":
    main()
