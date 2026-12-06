"""Gives every match of a term's words one outcome, and says what decided it.

  exclude   a set phrase where the word means something else (`skip` in terms.toml). It does not count.
  tag       part of the name of a law or a group (names.toml). It counts, and is marked so that a reader can leave
            names out.
  count     ordinary use

The outcomes are tried in that order, the same way for every term.

  uses(term, text)   every match in a text
  spellings(names)   one spelling for the different ways a name is written

Run as a script, it writes results/term_names.csv, one row for each tagged use on the Democratic and Republican
sites. The tags are estimates made by these rules.

  python tags.py
"""
import csv
import re
import tomllib
from collections import Counter
from pathlib import Path
from typing import NamedTuple

import analyze
from rule import regex
from terms import ENTRIES, TERMS

DATA = tomllib.loads((Path(__file__).parent / "names.toml").read_text(encoding="utf-8"))
SPAN = 110  # characters either side of a match that a name may reach
CONTEXT = 40  # characters on each side that the table shows
OWN = {e["name"] for e in ENTRIES if e["theme"] == "Endorsements"}  # terms that are groups themselves
PARTIES = {"Democrats / Democratic Party", "Republicans / Republican Party"}
FINDERS = {name: finder for _, name, finder in TERMS}
QUOTES = str.maketrans({0x2019: "'", 0x2018: "'", 0x201C: '"', 0x201D: '"', 0xA0: " "})


class Use(NamedTuple):
    start: int
    match: str
    outcome: str  # exclude, tag or count
    kind: str  # law or group, for a tag
    by: str  # the phrase, name or shape that decided it
    name: str  # the whole name, for a tag


# ---------------------------------------------------------------- reading names.toml
def _cases(words):
    """Any of the words, as written or in capitals."""
    return "|".join(re.escape(w) + "|" + re.escape(w.upper()) for w in sorted(words, key=len, reverse=True))


BREAK = rf"(?!(?:{_cases(DATA['breaks'])})\b)"
CAP = BREAK + r"\(?[A-Z0-9][\w.'&/-]*\)?"  # a capitalized word, or a number


def _name(phrase):
    """The regular expression of a listed name. {name} is one to three capitalized words."""
    cap = BREAK + r"[A-Z][\w'-]*"
    return regex(phrase).replace(r"\{(?i:name)\}", f"{cap}(?: (?:of |and |& )?{cap}){{0,2}}")


def _whole(phrases):
    return re.compile(r"(?<!\w)(?:%s)(?!\w)" % "|".join(map(_name, sorted(phrases, key=len, reverse=True))))


def _shapes(kind):
    """Two patterns: from the use to a closing word, and from opening words to the use."""
    small = "(?:(?i:%s)[ -])" % "|".join(map(re.escape, DATA["small"] + kind.get("small", [])))
    yield "ends in", re.compile(rf"\+?'?(?:[ -]{small}{{0,2}}{CAP}){{0,8}}?[ -]{small}?(?P<head>{_cases(kind['ends'])})(?![\w-])")
    if kind["starts"]:
        heads = "|".join(re.escape(w[0]) + f"(?i:{re.escape(w[1:])})" for w in kind["starts"])
        yield "starts with", re.compile(rf"(?<![\w-])(?P<head>{heads}) (?:the )?(?:{CAP}[ -]{small}{{0,2}}){{0,7}}$")


LISTED = [(k["kind"], n, _whole([n])) for k in DATA["kind"] for n in k["names"]]
ANY_LISTED = re.compile("|".join(f"(?:{rx.pattern})" for *_, rx in LISTED))
NOT_NAMES = _whole(DATA["not_names"])
SHAPES = [(k["kind"], how, rx) for k in DATA["kind"] for how, rx in _shapes(k)]
CALLED = sorted(((p, _whole([p]), name) for name, phrases in DATA["called"].items() for p in phrases),
                key=lambda x: -len(x[0]))


# ---------------------------------------------------------------- finding the name around a use
def _around(rx, line, i, j):
    """Every match of rx that holds line[i:j] and is longer than it. Matches may overlap."""
    at = 0
    while (x := rx.search(line, at)) and x.start() <= i:
        if x.end() >= j and x.span() != (i, j):
            yield x
        at = x.start() + 1


def _find(term, line, i, j):
    """(kind, what decided it, start, end) of the name that holds line[i:j], or None."""
    own = term in OWN
    if next(_around(ANY_LISTED, line, i, j), None):
        found = [(x.end() - x.start(), kind, "name: " + name, *x.span())
                 for kind, name, rx in LISTED if kind == "law" or not own for x in _around(rx, line, i, j)]
        if found and max(found)[0] >= max((x.end() - x.start() for x in _around(NOT_NAMES, line, i, j)), default=0):
            return max(found)[1:]
    if not any(c.isupper() or c.isdigit() for c in line[i:j]) or next(_around(NOT_NAMES, line, i, j - 1), None):
        return None
    for kind, how, rx in SHAPES:
        x = None if own and kind != "law" else rx.match(line, j) if how == "ends in" else rx.search(line[:i])
        if not x:
            continue
        s, e = (i, x.end()) if how == "ends in" else (x.start(), j)
        # A listed name beside the use is a name of its own: "Medicare and Voting Rights Act" is no name for Medicare.
        if how == "ends in" and any(y.end() >= e - s and y.start() > j - s for y in ANY_LISTED.finditer(line[s:e])):
            continue
        head = x["head"] if x["head"] == "PAC" else x["head"][0] + x["head"][1:].lower()
        return kind, f"{how}: {head}", s, e
    return None


SMALL = set(DATA["small"])
LEAD = set("""a an the our my as with from passing pass passed supporting support supported cosponsored endorsing voted chairwoman
vice co-chair executive director restore protect defend repeal expand under through says secures joins joined join urges
members treasurer secretary federal alert and of for to in on at by""".split()) | {b.lower() for b in DATA["breaks"]}


def _whole_name(line, s, e, kind, by):
    """The name line[s:e] with the capitalized words that lead up to it, and those that end it."""
    out = []
    s -= len(re.search(r"(?:[A-Z][\w']*-)?$", line[:s]).group())  # "Non-" in "Student Non-Discrimination Act"
    words = line[:s].split() if not line[:s] or line[s - 1] == " " else []
    for w in reversed(words[-8:]):
        bare = w.lstrip("\"'(-*")
        if bare.lower() in SMALL and (out or kind == "law"):
            out.insert(0, w)
        elif re.search(r"[,;:|)!?/]$|[^.A-Z]\.$", w) or not bare[:1].isupper() or bare.lower() in LEAD or bare == "Act":
            break
        else:
            out.insert(0, bare)
    while out and out[0].lower() in SMALL:
        out.pop(0)
    if by.startswith("starts with"):  # the use is the last word found: "Americans for Tax" in "Americans for Tax Reform"
        e = re.compile(rf"(?:[ -]{BREAK}[A-Z][\w'-]*){{0,3}}").match(line, e).end()
    e += len(" County") * line.startswith(" County", e)
    return " ".join(out + [line[s:e]]).strip(" ,()")


def _fold(name):
    """The name without what spellings of one name differ in."""
    name = re.sub(r"['.]", "", name.lower().replace("&", "and").replace("-", " "))
    return re.sub(r"^(?:the |\d{4} )+", "", " ".join(name.split()))


def spellings(names):
    """{a name as written: the name it is listed under}, for every way the names are written.

    That is the name from `called` in names.toml, or the most common spelling among those that fold to the same words.
    """
    known = {n: next((name for _, rx, name in CALLED if rx.search(n)), n) for n in set(names)}
    groups = {}
    for n in names:
        groups.setdefault(_fold(known[n]), Counter())[known[n]] += 1
    best = {k: max(c, key=lambda n: (n in DATA["called"], c[n], not n.isupper(), n)) for k, c in groups.items()}
    return {n: best[_fold(known[n])] for n in known}


def uses(term, text):
    """Every match of the term's words in a text, in order, as a Use."""
    for m, phrase in FINDERS[term].excluded(text):
        if phrase:
            yield Use(m.start(), m.group(), "exclude", "", "skip: " + phrase, "")
            continue
        lo = max(text.rfind("\n", 0, m.start()) + 1, m.start() - SPAN)
        end = text.find("\n", m.end())
        line = text[lo:min(end if end >= 0 else len(text), m.end() + SPAN)].translate(QUOTES)
        i, j = m.start() - lo, m.end() - lo
        if term in PARTIES:  # in "Democratic Party Committee" the party word alone is the part of the name
            j = i + len(re.match(r"\w*", line[i:]).group())
        found = _find(term, line, i, j)
        if found:
            kind, by, s, e = found
            yield Use(m.start(), m.group(), "tag", kind, by, _whole_name(line, s, e, kind, by))
        else:
            yield Use(m.start(), m.group(), "count", "", "ordinary use", "")


def rows():
    """One row for each tagged use on the analyzed Democratic and Republican sites."""
    meta, *_, analyzed = analyze.analyzed_texts()
    texts = {k: t for k, t in analyzed.items() if meta[k]["party_group"] in ("Democratic", "Republican")}
    tagged = [(term, k, u) for term in FINDERS for k, t in texts.items() for u in uses(term, t) if u.outcome == "tag"]
    shown = spellings([u.name for *_, u in tagged])
    for term, k, u in tagged:
        a, b, t = u.start, u.start + len(u.match), texts[k]
        before, after = (x.replace("\n", " / ") for x in (t[max(0, a - CONTEXT):a], t[b:b + CONTEXT]))
        yield [term, k[0], meta[k]["party_group"], k[1], a, u.kind, shown[u.name], u.by, before, u.match, after]


def main():
    with open(analyze.RESULTS / "term_names.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["term", "year", "party_group", "cand_key", "start", "kind", "name", "decided_by", "before", "match", "after"])
        w.writerows(rows())


if __name__ == "__main__":
    main()
