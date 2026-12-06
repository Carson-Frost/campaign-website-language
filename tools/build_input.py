"""Merge the candidate list and website sources into artifacts/data/sites_input.csv.

The candidate list is Ballotpedia's for every year, with FEC IDs attached (candidates.csv from
match_fec.py). The addresses of a candidate-year, in order: the FEC Statement of Organization website in
force at that election; the campaign-website page Ballotpedia quoted for that election year; the campaign
website currently linked on the candidate's Ballotpedia page. A website in corrections.csv is the only
address. The first address is written as the website, and choose_address.py moves to the next one when it
has no usable text. Text is only ever taken from captures inside that election's window, so a later link
yields text only if the site existed then.
Social-media, donation, reference and official-office addresses are skipped (sites.clean_site).
A candidate on two ballots in one year (a regular and a special Senate race) is one candidate-year.
Rows: year, cand_key, office, state, district, name, party, party_group, incumbent, fec_id, bp_url,
website, website_source, addresses (all of them, as JSON pairs). cand_key is the FEC ID, or the Ballotpedia page name when there is none.
"""
import csv
import json
from collections import Counter

from common import DATA, corrections
from sites import clean_site, norm_site


def candidate_years(rows):
    """[(cand_key, row)]: the first row of each person and year, so a person on two ballots is one."""
    out = {}
    for r in rows:
        key = (r["year"], r["fec_id"] or r["bp_url"].rsplit("/", 1)[-1])
        first = out.setdefault(key, r)
        if first["bp_url"] != r["bp_url"]:
            raise ValueError(f"{first['name']} and {r['name']} share {key}")
    return [(key, r) for (_, key), r in out.items()]


def check_corrections(fixed, rows):
    """Stop when a row of corrections.csv names a candidate-year that is not on the list."""
    unused = {k[:2] for k in fixed} - {(r["year"], r["bp_url"]) for r in rows}
    if unused:
        raise ValueError(f"corrections.csv names candidates who are not on the list: {sorted(unused)}")


def addresses(r, fec, quotes, links, fixed):
    """[[website, source]] of a candidate-year in the order they are tried, each site once."""
    page = r["bp_url"]
    if (r["year"], page, "website") in fixed:
        found = [(fixed[(r["year"], page, "website")], "corrected")]
    else:
        found = [(fec.get((r["year"], r["fec_id"])), "fec_form1"), (quotes.get((page, r["year"])), "ballotpedia_quote"),
                 (links.get(page), "ballotpedia_link")]
    out = {}
    for site, src in found:
        if site:
            out.setdefault(norm_site(site)[0], [site, src])
    return list(out.values())


def main():
    rows = list(csv.DictReader(open(DATA / "candidates.csv", encoding="utf-8")))
    fec = {(r["year"], r["fec_id"]): clean_site(r["website"])
           for r in csv.DictReader(open(DATA / "websites_fec.csv", encoding="utf-8"))}
    links, quotes = {}, {}
    for line in open(DATA / "bp_profiles.jsonl", encoding="utf-8"):
        d = json.loads(line)
        site = clean_site((d["links"].get("Campaign website") or [""])[0])
        if site:
            links[d["bp_url"]] = site
        for y, e in d["years"].items():
            quoted = [s for s in (clean_site(w.get("url") or "") for w in e["website"]) if s]
            if quoted:
                quotes[(d["bp_url"], y)] = quoted[0]
    out, fixed = [], corrections()
    check_corrections(fixed, rows)
    for key, r in candidate_years(rows):
        sites = addresses(r, fec, quotes, links, fixed)
        site, src = sites[0] if sites else ("", "")
        out.append(dict(year=r["year"], cand_key=key, office=r["office"], state=r["state"], district=r["district"],
                        name=r["name"], party=r["party"], party_group=r["party_group"], incumbent=r["incumbent"],
                        fec_id=r["fec_id"], bp_url=r["bp_url"], website=site, website_source=src,
                        addresses=json.dumps(sites)))
    with open(DATA / "sites_input.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print(sorted(Counter((o["year"], o["website_source"] or "none") for o in out).items()))


if __name__ == "__main__":
    main()
