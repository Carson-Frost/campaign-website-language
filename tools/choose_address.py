"""Choose the address each candidate-year is read from, when the first one has no usable text.

The rule: if a candidate's campaign address in FEC filings has no usable text from the election year, the
address on Ballotpedia is used. Usable text is what the project analyzes: at least 100 words of campaign text
saved in the election year (analyze.analyzed_texts). An address is looked at only when every one before it
has no usable text, and when none has, the first address stays.

Run it after cc.py, and then run cc.py and this again until it has nothing left to collect. Every window of
cc.py uses the address chosen here from the election-year text. Rewrites the website and website_source
columns of artifacts/data/sites_input.csv.
"""
import csv
import json
from collections import Counter

import analyze
from common import DATA
from sites import norm_site


def choose(sites, usable):
    """The address to read: the first of sites with usable text or not yet collected, or else the first.

    usable is {site: bool} for the sites already collected.
    """
    return next((s for s in sites if usable.get(s, True)), sites[0] if sites else "")


def usable_sites(meta, addresses):
    """{(year, cand_key): {site: whether its text is analyzed}} for every address collected so far."""
    collected = {}
    for line in open(DATA / f"pages_cc_{analyze.WINDOW}.jsonl", encoding="utf-8"):
        d = json.loads(line)
        if d["kind"] == "status":
            collected.setdefault((str(d["year"]), d["cand_key"]), set()).add(d["site"])
    out = {k: {} for k in meta}
    for i in range(max(map(len, addresses.values()))):
        turn = {k: dict(r, website=addresses[k][i][0]) for k, r in meta.items() if len(addresses[k]) > i}
        *_, analyzed = analyze.analyzed_texts(loaded=analyze.load_texts(meta=turn))
        for k, r in turn.items():
            if norm_site(r["website"])[0] in collected.get(k, ()):
                out[k][r["website"]] = k in analyzed
    return out


def main():
    meta = analyze.load_meta()
    addresses = {k: json.loads(r["addresses"]) for k, r in meta.items()}
    usable = usable_sites(meta, addresses)
    todo = 0
    for k, r in meta.items():
        r["website"] = choose([s for s, _ in addresses[k]], usable[k])
        r["website_source"] = dict(addresses[k]).get(r["website"], "")
        todo += bool(r["website"]) and r["website"] not in usable[k]
    rows = list(meta.values())
    with open(DATA / "sites_input.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    later = [k for k, r in meta.items() if addresses[k] and r["website"] != addresses[k][0][0]]
    print("read from a later address:", sorted(Counter((k[0], meta[k]["party_group"]) for k in later).items()))
    print("addresses to collect with cc.py:", todo)


if __name__ == "__main__":
    main()
