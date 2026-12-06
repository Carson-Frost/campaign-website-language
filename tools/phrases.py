"""Lists the skip and unless phrases of terms.toml that fewer than two candidates use.

The test at the top of terms.toml lets a phrase in when it decides a use on the analyzed sites of at least two
candidates, counted over the Democratic and Republican sites of every year. A phrase decides a use when the use
would be counted differently without it. This prints each phrase that fails, and --all prints every phrase.

  python phrases.py [--all]
"""
import sys

import analyze
from rule import Finder
from terms import ENTRIES

CANDIDATES = 2


def deciding(entry, field, phrase, texts):
    """The keys of the texts where the phrase, in entry's skip or unless list, changes what counts."""
    lists = {f: entry.get(f, []) for f in ("skip", "unless")}
    less = dict(lists, **{field: [p for p in lists[field] if p != phrase]})
    with_it, without = Finder(entry["words"], **lists), Finder(entry["words"], **less)
    starts = lambda finder, text: [m.start() for m in finder.finditer(text)]
    has = Finder([phrase])
    return {k for k, t in texts.items() if has.search(t) and starts(with_it, t) != starts(without, t)}


def main(show_all):
    meta, *_, analyzed = analyze.analyzed_texts()
    texts = {k: t for k, t in analyzed.items() if meta[k]["party_group"] in ("Democratic", "Republican")}
    for e in ENTRIES:
        for field in ("skip", "unless"):
            for phrase in e.get(field, []):
                n = len({meta[k]["bp_url"] for k in deciding(e, field, phrase, texts)})
                if show_all or n < CANDIDATES:
                    print(f"{e['name']} | {field} | {phrase} | {n}")


if __name__ == "__main__":
    main("--all" in sys.argv)
