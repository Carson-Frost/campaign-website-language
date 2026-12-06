"""Draws the uses a person reads to check that each term's counted uses have the meaning terms.toml gives it.

The draw is the same for every term: FIRST sites at random from the Democratic and Republican sites that count
as using it, and one random use from each. A term with fewer sites has all of them drawn. A site counts when any
of its uses is right, so the share of right uses is, on average, no higher than the share of right sites.

A term passes when both of its first uses are right. One with a wrong use gets MORE other uses, and passes when at
least 11 of the 12 are right. A term that fails has its entry in terms.toml fixed, and then starts over. No
round draws a site that an earlier one drew for the same term. Each round is a file in artifacts/sample/ with an
empty `right` column for the reader (1 or 0). It holds nobody else's answers.

  python sample.py                    every term
  python sample.py unions climate     only these terms: 10 more uses, or 2 for a term not drawn before
"""
import csv
import random
import sys

import analyze
from common import ROOT
from terms import ENTRIES, TERMS

FIRST, MORE = 2, 10
SIDE = 200  # characters of text shown on each side
OUT = ROOT / "artifacts" / "sample"
HEADER = ["term", "meaning", "year", "cand_key", "start", "before", "match", "after", "right"]


def draw(texts, finder, seen, rng, size=FIRST):
    """[(site, match)]: one random use from each of size random sites that use the term and are not in seen."""
    users = [k for k in sorted(texts) if k not in seen and finder.search(texts[k])]
    return [(k, rng.choice(list(finder.finditer(texts[k])))) for k in rng.sample(users, min(size, len(users)))]


def main(names):
    unknown = set(names) - {name for _, name, _ in TERMS}
    if unknown:
        sys.exit(f"not in terms.toml: {', '.join(sorted(unknown))}")
    OUT.mkdir(parents=True, exist_ok=True)
    rounds = sorted(OUT.glob("round-*.csv"))
    seen = {(r["term"], r["year"], r["cand_key"]) for p in rounds for r in csv.DictReader(open(p, encoding="utf-8"))}
    meta, *_, analyzed = analyze.analyzed_texts()
    texts = {k: t for k, t in analyzed.items() if meta[k]["party_group"] in ("Democratic", "Republican")}
    meaning = {e["name"]: e["meaning"] for e in ENTRIES}
    path = OUT / f"round-{len(rounds) + 1:02}.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(HEADER)
        for _, name, finder in TERMS:
            if names and name not in names:
                continue
            done = {(y, c) for term, y, c in seen if term == name}
            for k, m in draw(texts, finder, done, random.Random(f"{path.stem} {name}"), MORE if done else FIRST):
                t, (a, b) = texts[k], m.span()
                w.writerow([name, meaning[name], *k, a, t[max(0, a - SIDE):a], m.group(), t[b:b + SIDE], ""])
    print(f"wrote {path}")


if __name__ == "__main__":
    main(sys.argv[1:])
