"""Build the data the site reads.

Writes into site/data/:
site.json (the terms, their topics, and each candidate with the terms its website uses) and counted/<n>.json (the words
counted, names tagged, phrases excluded and times used for term n, as counted() below describes). Also writes
site/terms-display.json so display names are regenerated from the live TERMS list.
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
OUT = PROJECT / "site" / "data"
sys.path.insert(0, str(PROJECT / "tools"))

import analyze  # noqa: E402
import tags  # noqa: E402
from common import DATA, counting, progress  # noqa: E402
from rule import regex  # noqa: E402
from sites import main_host, norm_site  # noqa: E402
from terms import TERMS, TOPIC_MAP, TOPICS_ORDER  # noqa: E402

PARTIES = ("Democratic", "Republican")
PCODE = {"Democratic": "D", "Republican": "R"}
HIDDEN = {"pro-abortion", "partial-birth / late-term abortion"}  # site/data.js INS.HIDE
DISPLAY_PATH = PROJECT / "site" / "terms-display.json"


SMALL_WORDS = {"a", "an", "the", "and", "but", "or", "nor", "for", "of", "in", "on", "at", "to",
               "by", "as", "up", "with", "from", "into"}


def title_case(text):
    """Title case respecting workspace rules: every label starts with a capital."""
    words = text.split()
    out = []
    for i, w in enumerate(words):
        wl = w.lower()
        if 0 < i < len(words) - 1 and wl in SMALL_WORDS:
            out.append(wl)
        elif w and (w[0].isalpha() or w[0].isdigit()):
            out.append(w[0].upper() + w[1:])
        else:
            out.append(w)
    return " ".join(out)


def form(words):
    """Words as they are counted together: spellings of one form differ in capitals, hyphens and apostrophes."""
    return " ".join(words.translate(tags.QUOTES).lower().replace("-", " ").split())


def phrase_around(phrase, text, use):
    """A skip phrase as the text writes it around a use."""
    near = 60
    return next(m.group() for m in re.compile(regex(phrase)).finditer(text, max(0, use.start - near), use.start + len(use.match) + near)
                if m.start() <= use.start and m.end() >= use.start + len(use.match))


def usual(written):
    """The way words are usually written, from {spelling: uses}. Headings and names capitalize ordinary words, so small
    letters are shown when at least a quarter of the uses have them."""
    small = {w: n for w, n in written.items() if w.islower()}
    return max((small if 4 * sum(small.values()) >= sum(written.values()) else written).items(), key=lambda w: (w[1], w[0]))[0]


def counted(analyzed, meta, terms=None):
    """{term: what was counted, tagged and excluded} on the Democratic and Republican sites among the analyzed texts.

    In the first three lists each number is candidates in one year, over all years: Democratic, then Republican.
      words      [[word form, D, R]]
      names      [[name of a law or group, D, R]], for the candidates who use the term in it
      excluded   [[phrase, as usually written, D, R]]. A use goes to the longest phrase that excludes it.
    The other two group the sites that use the term by year and party, as in "2020D". Each such site is in one of them.
      plain      {"2020D": [[times used, sites]]}, for sites with no use in a name
      named      {"2020D": [[uses outside names, index in names, uses in that name, index, uses, ...]]}, one row for
                 each site with a use in a name. With some names left out, its times used is the uses outside names
                 plus those in the other names.
    """
    texts = {k: t for k, t in analyzed.items() if meta[k]["party_group"] in PARTIES}
    cell = {k: k[0] + PCODE[meta[k]["party_group"]] for k in texts}
    found = {term: {k: list(tags.uses(term, t)) for k, t in texts.items()}
             for term in counting("build_data", terms or tags.FINDERS, "terms")}
    shown = tags.spellings([u.name for by in found.values() for us in by.values() for u in us if u.outcome == "tag"])
    out = {}
    for term, by in found.items():
        users, written = defaultdict(set), defaultdict(Counter)
        for k, us in by.items():
            for u in us:
                if u.outcome == "exclude":
                    phrase = u.by.removeprefix("skip: ")
                    row, words = ("excluded", phrase), phrase_around(phrase, texts[k], u)
                else:
                    row, words = ("words", form(u.match)), u.match
                    if u.outcome == "tag":
                        users["names", shown[u.name]].add(k)
                users[row].add(k)
                written[row][words] += 1
        rows = {"words": [], "names": [], "excluded": []}
        for row, who in sorted(users.items(), key=lambda item: (-len(item[1]), item[0])):
            rows[row[0]].append([usual(written[row]) if row[0] != "names" else row[1], *(sum(cell[k][-1] == p for k in who) for p in "DR")])
        at = {name: i for i, (name, *_) in enumerate(rows["names"])}
        plain, named = defaultdict(Counter), defaultdict(list)
        for k, us in by.items():
            outside = sum(u.outcome == "count" for u in us)
            inside = Counter(at[shown[u.name]] for u in us if u.outcome == "tag")
            if inside:
                named[cell[k]].append([outside, *(n for pair in sorted(inside.items()) for n in pair)])
            elif outside:
                plain[cell[k]][outside] += 1
        out[term] = dict(rows, plain={c: [list(x) for x in sorted(h.items())] for c, h in plain.items()}, named=named)
    return out


def main():
    progress("build_data", "started")
    loaded = analyze.load_texts()
    meta, texts, _, _, _, excluded, analyzed = analyze.analyzed_texts(loaded=loaded)

    site = {k: norm_site(r["website"])[0] for k, r in meta.items() if r["website"]}
    latest = {}   # the day of each candidate's newest saved page
    for line in open(DATA / "pages_cc_year.jsonl", encoding="utf-8"):
        d = json.loads(line)
        k = (str(d["year"]), d["cand_key"])
        if d["kind"] != "status" and d.get("text") and k in site and main_host(d["url"], site[k]):
            latest[k] = max(latest.get(k, ""), d["timestamp"][:8])

    cands = []
    for k in sorted(meta):
        r = meta[k]
        if r["party_group"] not in PARTIES:
            continue
        if not r["website"]:
            status = "no website"
        elif k not in texts:
            status = "no saved text"
        elif k in excluded:
            status = "excluded"
        elif k not in analyzed:
            status = "under 100 words"
        else:
            status = "analyzed"
        c = dict(year=int(k[0]), party=r["party_group"][0], inc=int(r["incumbent"]), status=status, latest=latest.get(k, ""))
        if status == "analyzed":
            c["terms"] = [i for i, (_, _, pat) in enumerate(TERMS) if pat.search(analyzed[k])]
        cands.append(c)

    out = dict(
        terms=[dict(theme=th, term=lab, topics=TOPIC_MAP.get(lab, ["Other"])) for th, lab, _ in TERMS],
        topics_list=TOPICS_ORDER,
        candidates=cands,
    )

    OUT.mkdir(parents=True, exist_ok=True)
    json.dump(out, open(OUT / "site.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    (OUT / "counted").mkdir(exist_ok=True)
    details = counted(analyzed, meta)
    for i, (_, lab, _) in enumerate(TERMS):
        json.dump(details[lab], open(OUT / "counted" / f"{i}.json", "w", encoding="utf-8"),
                  ensure_ascii=False, separators=(",", ":"))

    # Regenerate display names so every TERM has a chart title ready: quoted title-cased label.
    display = {"terms": {lab: f"“{title_case(lab)}”" for _, lab, _ in TERMS}}
    DISPLAY_PATH.write_text(json.dumps(display, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    print(f"TERMS: {len(TERMS)}")
    print(f"candidates: {len(cands)} ({Counter(c['status'] for c in cands)})")
    progress("build_data", "finished")


if __name__ == "__main__":
    main()
