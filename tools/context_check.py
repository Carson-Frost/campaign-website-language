"""The context rules' effect on every term, and their hand-coded validation (context.py).

  python context_check.py change   # results/term_context_change.csv
  python context_check.py sample   # the same, and draws results/context_sample.csv again (round 2's draw)
  python context_check.py stays    # results/context_stays_sample.csv: the check of a withdrawn rule (below)
  python context_check.py score    # results/context_validation.csv, from results/context_coded.csv

change: for every term, year and party, the candidates whose full text matches the term (the rate before
the rules), those whose language counts it (after), and how many of the difference the endorsement rule,
the proper-name rule and the boilerplate rule each removed. A candidate whose matches several rules remove
counts once, under the first of endorsement, boilerplate and name.

The round 2 sample was drawn and coded before the boilerplate rule (context.py), so it is kept as drawn;
the change table's boilerplate column shows that rule's effect. stays checked a rule, since withdrawn, that
kept a sentence of more than 12 words reporting an endorsement in the own-language layer: run against that
version of context.split_page (commit 4878281), it sampled 300 of the matches the rule returned, and two
coders judged 35% the candidate's own use. Such sentences now count in the all-mentions layer only.

The validation sample covers every term whose pooled share moves by at least CHANGED points in either
party. For each, up to N candidate-years with a removed match and up to N with a kept match, each shown
at one random match of that kind, drawn reproducibly. Coders see only the blind file
(artifacts/context-coding/blind.csv: id, term, page, text around the match), never which rule did what,
and code intended = 1 when the match is the term's sense in the candidate's own words, and 0 when it is
part of a proper name, an endorsement or rating, or someone else's words.

Rounds: round 1's coding found rule errors that context.py was then fixed for, so, as precision.py does
for narrowed patterns, the reported validation comes from a fresh round 2 sample alone; round 1 stays in
results/context_*_round1.csv as the record of what the fixes came from.

score: for each term, the precision of kept matches and the false-exclusion rate of removed matches
(removed matches coded 1), each with a 95% Wilson interval, from the main coder; Krippendorff's alpha
between every pair of coders on the rows both coded (Hayes and Krippendorff 2007).
"""
import csv
import random
import re
import sys
from collections import Counter, defaultdict

import context
from analyze import RESULTS, analyzed_texts
from common import ART
from inference import krippendorff_alpha_binary, wilson
from terms import TERMS

CHANGED = 0.02
N = 50
ROUND = 2  # round 1 (results/context_*_round1.csv) found the errors the rules were then fixed for
WIDTH = 200  # characters shown on each side of the match
BLIND = ART / "context-coding" / "blind.csv"
MAIN_CODER = "agent-a"


def snippet(text, m):
    """The words around match m, cut at a space; line breaks between paragraphs and list entries are kept."""
    flat = text.replace("\n", " ")
    a = flat.rfind(" ", 0, max(0, m.start() - WIDTH)) + 1
    b = flat.find(" ", m.end() + WIDTH)
    return text[a:m.start()], m.group(0), text[m.end():b if b > 0 else None]


def located(pages, text, m):
    """The page URL of the paragraph that holds match m of text, the paragraphs joined by line breaks."""
    at = 0
    for url, para in pages:
        at += len(para) + 1
        if m.start() < at:
            return url
    return ""


def kinds(p, site):
    """(kept, removed) matches of one term in one SiteText, each a (rule, url, before, match, after) tuple."""
    lang, spans = site.language, context.name_spans(site.language)
    kept, removed = [], []
    for m in p.finditer(lang):
        row = (located(site.language_pages, lang, m), *snippet(lang, m))
        (kept if context.counts(m, spans) else removed).append(("kept" if context.counts(m, spans) else "name",) + row)
    for m in p.finditer(site.endorsements):
        removed.append(("endorsement", located(site.endorsement_pages, site.endorsements, m),
                        *snippet(site.endorsements, m)))
    for m in p.finditer(getattr(site, "boilerplate", "")):
        removed.append(("boilerplate", located(site.boilerplate_pages, site.boilerplate, m),
                        *snippet(site.boilerplate, m)))
    return kept, removed


def change(draw=False):
    meta, texts, _, _, _, _, analyzed = analyzed_texts()
    pats = [(th, lab, re.compile(rx, re.I)) for th, lab, rx in TERMS if th != "Endorsements"]
    keep = defaultdict(list)
    cut = defaultdict(list)
    cells = Counter()
    rows = defaultdict(Counter)
    for k in analyzed:
        r = meta[k]
        g = r["party_group"]
        cells[(k[0], g)] += 1
        for th, lab, p in pats:
            kept, removed = kinds(p, texts[k])
            if not kept and not removed:
                continue
            c = rows[(lab, k[0], g)]
            c["before"] += 1
            if kept:
                c["after"] += 1
                keep[lab].append((k, kept))
            elif any(x[0] == "endorsement" for x in removed):
                c["endorsement"] += 1
            elif any(x[0] == "boilerplate" for x in removed):
                c["boilerplate"] += 1
            else:
                c["name"] += 1
            if removed:
                cut[lab].append((k, removed))
    with open(RESULTS / "term_context_change.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["term", "year", "party_group", "candidates_analyzed", "using_before", "using_after",
                    "share_before", "share_after", "change_points", "removed_by_endorsement_rule",
                    "removed_by_name_rule", "removed_by_boilerplate_rule"])
        for _, lab, _ in pats:
            for (y, g), n in sorted(cells.items()):
                c = rows[(lab, y, g)]
                w.writerow([lab, y, g, n, c["before"], c["after"], round(c["before"] / n, 4), round(c["after"] / n, 4),
                            round(100 * (c["after"] - c["before"]) / n, 2), c["endorsement"], c["name"],
                            c["boilerplate"]])
    if not draw:
        return  # the validation sample stays the one round 2 coded; "sample" draws it again
    # Terms the rules move: pooled over years, by party.
    pooled = defaultdict(Counter)
    for (lab, y, g), c in rows.items():
        pooled[(lab, g)].update(c)
    n_party = Counter()
    for (y, g), n in cells.items():
        n_party[g] += n
    moved = [lab for _, lab, _ in pats
             if any((pooled[(lab, g)]["before"] - pooled[(lab, g)]["after"]) / n_party[g] >= CHANGED
                    for g in ("Democratic", "Republican"))]
    sample = []
    for lab in moved:
        for kind, pool in (("removed", cut[lab]), ("kept", keep[lab])):
            rng = random.Random(f"context round {ROUND} {kind} {lab}")
            pool = sorted(pool)
            for k, ms in rng.sample(pool, min(N, len(pool))):
                rule, url, before, hit, after = rng.choice(ms)
                sample.append([lab, kind, rule, k[0], meta[k]["party_group"], k[1], url, before, hit, after])
    rng = random.Random(f"context round {ROUND} ids")
    rng.shuffle(sample)
    with open(RESULTS / "context_sample.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "term", "sample", "rule", "year", "party_group", "cand_key", "page", "before", "match",
                    "after"])
        w.writerows([i, *row] for i, row in enumerate(sample, 1))
    BLIND.parent.mkdir(parents=True, exist_ok=True)
    with open(BLIND, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "term", "page", "before", "match", "after"])
        w.writerows([i, row[0], row[6], row[7], row[8], row[9]] for i, row in enumerate(sample, 1))
    print(f"{len(moved)} terms moved by at least {CHANGED:.0%}; {len(sample)} sampled matches")


STAYS_N = 300
STAYS = RESULTS / "context_stays_sample.csv"


def stays():
    """A sample of the matches the STAYS ruling returned to term counts (context.split_page): term matches
    inside a sentence of more than 12 words that reports an endorsement or rating, outside an endorsements
    page. Up to STAYS_N, one per candidate-year and term, drawn reproducibly; coded blind like the main sample."""
    meta, texts, _, _, _, _, analyzed = analyzed_texts()
    pats = [(lab, re.compile(rx, re.I)) for th, lab, rx in TERMS if th != "Endorsements"]
    pool = []
    for k in sorted(analyzed):
        for url, para in texts[k].language_pages:
            for s in context.SENTENCE.split(para):
                if not context.is_endorsement(s) or len(s.split()) <= context.LIST_LINE_WORDS:
                    continue
                at = para.find(s)
                for lab, p in pats:
                    ms = context.matches(p, s)
                    if ms:
                        m = re.compile(re.escape(ms[0].group(0))).search(para, at)
                        pool.append((lab, k, url, *snippet(para, m)))
    seen, unique = set(), []
    for row in pool:
        if (row[0], row[1]) not in seen:
            seen.add((row[0], row[1]))
            unique.append(row)
    rng = random.Random("context stays")
    sample = rng.sample(unique, min(STAYS_N, len(unique)))
    with open(STAYS, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "term", "year", "party_group", "cand_key", "page", "before", "match", "after"])
        w.writerows([f"s{i}", lab, k[0], meta[k]["party_group"], k[1], url, b, hit, a]
                    for i, (lab, k, url, b, hit, a) in enumerate(sample, 1))
    blind = ART / "context-coding" / "stays" / "blind.csv"
    blind.parent.mkdir(parents=True, exist_ok=True)
    with open(blind, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "term", "page", "before", "match", "after"])
        w.writerows([f"s{i}", lab, url, b, hit, a] for i, (lab, k, url, b, hit, a) in enumerate(sample, 1))
    print(f"{len(unique)} term matches in full endorsement sentences; {len(sample)} sampled")


def score():
    sample = {r["id"]: r for r in csv.DictReader(open(RESULTS / "context_sample.csv", encoding="utf-8"))}
    codes = defaultdict(dict)
    for r in csv.DictReader(open(RESULTS / "context_coded.csv", encoding="utf-8")):
        codes[r["coder"]][r["id"]] = int(r["intended"])
    main = codes[MAIN_CODER]
    by = defaultdict(lambda: defaultdict(list))
    for i, v in main.items():
        s = sample[i]
        by[s["term"]][s["sample"]].append(v)
    with open(RESULTS / "context_validation.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["term", "kept_coded", "kept_intended", "kept_precision", "kept_low", "kept_high",
                    "removed_coded", "removed_intended", "false_exclusion", "removed_low", "removed_high"])
        for term in sorted(by):
            out = [term]
            for kind in ("kept", "removed"):
                v = by[term][kind]
                lo, hi = wilson(sum(v), len(v)) if v else ("", "")
                out += [len(v), sum(v), round(sum(v) / len(v), 3) if v else "",
                        round(lo, 3) if v else "", round(hi, 3) if v else ""]
            w.writerow(out)
        # Carson's lines (results/context_carson_lines.csv) are of two kinds: hard cases, chosen because the
        # agents disagreed or one was unsure, and a random draw of the rest. Agreement with him is reported for
        # each kind apart, because the hard cases are not a random sample.
        kind_of = {}
        if (RESULTS / "context_carson_lines.csv").exists():
            kind_of = {r["id"]: r["kind"] for r in csv.DictReader(open(RESULTS / "context_carson_lines.csv", encoding="utf-8"))}
        # "triage" rows are the hard lines an agent cleared for Carson, each with its reason in the note; they are
        # a record of what he was spared, not an independent coder, so they enter no agreement figure.
        names = sorted(c for c in codes if c != "triage")
        w.writerow([])
        w.writerow(["coder_a", "coder_b", "lines", "rows_both_coded", "agreement", "krippendorff_alpha"])
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                both = sorted(set(codes[a]) & set(codes[b]))
                groups = [("all", both)]
                if "carson" in (a, b):
                    groups = [(k, [x for x in both if kind_of.get(x) == k]) for k in ("random", "hard")]
                for label, ids in groups:
                    if not ids:
                        continue
                    pairs = [(codes[a][x], codes[b][x]) for x in ids]
                    agree = sum(x == y for x, y in pairs) / len(pairs)
                    w.writerow([a, b, label, len(pairs), round(agree, 3), round(krippendorff_alpha_binary(pairs), 3)])
    for kind in ("kept", "removed"):
        v = [x for t in by.values() for x in t[kind]]
        if v:
            print(f"{kind}: {sum(v)}/{len(v)} coded intended = {sum(v) / len(v):.1%}")


if __name__ == "__main__":
    {"change": change, "sample": lambda: change(draw=True), "score": score, "stays": stays}[sys.argv[1]]()
