"""Question 3 of the analysis plan: is a candidate's use of a term related to whether the candidate already
held the seat, and to how closely contested the seat was?

Within each party and year, each term's use is compared for incumbents against non-incumbents and for
close seats against safe seats, by Newcombe intervals and Fisher's exact test (inference.py). A seat is
close when the Democratic share of the two-party presidential vote in it is from 45 to under 55 percent
(analyze.close); the comparison is run only in years where every analyzed candidate has that share. The
race's own two-party result is the secondary, after-the-fact measure, compared in its own family.

Families, adjusted by Benjamini-Hochberg with Benjamini-Yekutieli beside it: the preregistered family is
the 57 terms of terms_prespecified.TERMS in every incumbent and close-seat comparison made; the current
list (terms.TERMS, which adds wordings, variant clusters and interest groups) is a second family; the
race-result comparisons of each list are a third and fourth. Every per-term row is exploratory except
the H4 test of "inflation", because the plan fixed directions only for the hypotheses.

Hypotheses H4, H5 and H6 are tested as the plan states them. H5 and H6 compare the number of terms a
site uses within terciles of site length (split within each year), averaged across terciles with equal
weights, by a permutation test that shuffles group labels within strata. 2026 results are exploratory.

Writes results/incumbency_coverage.csv, results/incumbency_terms.csv, results/incumbency_hypotheses.csv and
results/group_layers.csv (every group comparison, party included, in both layers: own language and all
mentions, so a difference that rests on endorsement passages shows as a gap between the two).

  python incumbency.py
"""
import csv
import re
from collections import defaultdict

import numpy as np

import analyze
import inference as inf
import context
import terms
import terms_prespecified
from common import DATA, ROOT

RESULTS = ROOT / "results"
YEARS = ("2020", "2022", "2024", "2026")
PARTIES = ("Democratic", "Republican")
PLURAL = {"Democratic": "Democrats", "Republican": "Republicans"}
HIDDEN = {"pro-abortion", "partial-birth / late-term abortion", "Susan B. Anthony List"}  # site/data.js INS.HIDE
PERMUTATIONS = 10_000
SEED = 2026


def seat_class(share, party):
    """"close", "safe own" (safe for the candidate's party), "safe other", or None when the share is unknown."""
    if share is None:
        return None
    if analyze.close(share):
        return "close"
    return "safe own" if (share >= 0.55) == (party == "Democratic") else "safe other"


def terciles(words):
    """{key: 0, 1 or 2}: the site-length tercile of each (year, cand_key) among the keys of its year.

    Keys are ordered by word count and then by key, and position i of n falls in tercile 3 * i // n.
    """
    by_year = defaultdict(list)
    for k, w in words.items():
        by_year[k[0]].append((w, k))
    out = {}
    for items in by_year.values():
        items.sort()
        for i, (_, k) in enumerate(items):
            out[k] = 3 * i // len(items)
    return out


def stratified_difference(values, group, strata):
    """Mean of values where group is true minus mean where false, within each stratum, averaged with equal
    weights over the strata that hold both groups."""
    values, group, strata = np.asarray(values, float), np.asarray(group, bool), np.asarray(strata)
    diffs = []
    for s in np.unique(strata):
        m = strata == s
        a, b = values[m & group], values[m & ~group]
        if len(a) and len(b):
            diffs.append(a.mean() - b.mean())
    return float(np.mean(diffs)) if diffs else float("nan")


def permutation_test(stat, group, strata, n=PERMUTATIONS, seed=SEED):
    """(observed, two-sided p): stat(group) against stat of group labels shuffled within each stratum.

    p counts the observed arrangement among the permutations: (1 + extreme) / (n + 1).
    """
    group, strata = np.asarray(group, bool), np.asarray(strata)
    rng = np.random.default_rng(seed)
    obs = stat(group)
    idx = [np.flatnonzero(strata == s) for s in np.unique(strata)]
    g = group.copy()
    extreme = 0
    for _ in range(n):
        for i in idx:
            g[i] = rng.permutation(group[i])
        if abs(stat(g)) >= abs(obs) - 1e-12:
            extreme += 1
    return obs, (1 + extreme) / (n + 1)


def term_test(people, term, split):
    """Group a (split true) against group b (split false) on the use of one term; split None leaves one out."""
    a = [c for c in people if split(c) is True]
    b = [c for c in people if split(c) is False]
    ka, kb = sum(term in c["uses"] for c in a), sum(term in c["uses"] for c in b)
    row = dict(a_using=ka, a_n=len(a), b_using=kb, b_n=len(b))
    if a and b:
        d, lo, hi = inf.newcombe_difference(ka, len(a), kb, len(b))
        row.update(a_share=ka / len(a), b_share=kb / len(b), difference=d, low=lo, high=hi,
                   fisher_p=inf.fisher_exact(ka, len(a) - ka, kb, len(b) - kb))
    return row


def challenger_flags(people):
    """For each candidate, whether the candidate is a non-incumbent in a race where an incumbent runs."""
    held = {(c["year"], c["race"]) for c in people if c["inc"]}
    return [not c["inc"] and (c["year"], c["race"]) in held for c in people]


def _share(x):
    try:
        v = float(x)
    except ValueError:
        return None
    return v if 0 < v < 1 else None  # 0 and 1 are uncontested races, which have no two-party result


def load():
    """One dict per analyzed Democratic or Republican candidate-year, with the terms its site uses."""
    meta, texts, _, _, words, _, analyzed = analyze.analyzed_texts()
    both = analyze.all_mentions(texts, analyzed)
    pres = {(r["year"], r["bp_url"]): _share(r["pres_dem_two_party"])
            for r in csv.DictReader(open(DATA / "seat_pres.csv", encoding="utf-8"))}
    race = {(r["year"], r["bp_url"]): _share(r["dem_two_party"])
            for r in csv.DictReader(open(DATA / "results.csv", encoding="utf-8"))}
    keys = [k for k in sorted(analyzed) if meta[k]["party_group"] in PARTIES]
    terc = terciles({k: words[k] for k in keys})
    pats = {lab: re.compile(rx, re.I) for _, lab, rx in terms.TERMS}
    people = []
    for k in keys:
        r, t = meta[k], analyzed[k]
        seat, res = pres.get((k[0], r["bp_url"])), race.get((k[0], r["bp_url"]))
        people.append(dict(year=k[0], key=k[1], party=r["party_group"], inc=r["incumbent"] == "1",
                           race=f'{r["state"]}-{r["district"]}', words=words[k], terc=terc[k],
                           seat=seat, seat_class=seat_class(seat, r["party_group"]),
                           race_share=res, race_class=seat_class(res, r["party_group"]),
                           uses={lab for lab, p in pats.items() if context.search(p, t)},
                           uses_all={lab for lab, p in pats.items() if context.search(p, both[k])}))
    for c, ch in zip(people, challenger_flags(people)):
        c["challenger"] = ch
    return people


def seat_years(people):
    """Years in which every analyzed candidate has the seat's presidential share."""
    return [y for y in YEARS if all(c["seat"] is not None for c in people if c["year"] == y)]


def coverage(people):
    rows = []
    for y in YEARS:
        for g in PARTIES:
            p = [c for c in people if c["year"] == y and c["party"] == g]
            n = lambda f: sum(1 for c in p if f(c))
            rows.append([y, g, len(p), n(lambda c: c["inc"]), n(lambda c: not c["inc"]), n(lambda c: c["challenger"]),
                         n(lambda c: c["seat"] is not None), n(lambda c: c["seat_class"] == "close"),
                         n(lambda c: c["seat_class"] == "safe own"), n(lambda c: c["seat_class"] == "safe other"),
                         n(lambda c: c["race_share"] is not None), n(lambda c: c["race_class"] == "close")])
    return rows


COVERAGE_HEADER = ["year", "party_group", "analyzed", "incumbents", "non_incumbents", "challengers",
                   "with_seat_presidential", "close_seat", "safe_seat_own_party", "safe_seat_other_party",
                   "with_race_result", "close_race"]

COMPARISONS = {  # name: (group a, group b, split)
    "incumbent": ("incumbents", "non-incumbents", lambda c: c["inc"]),
    "close seat": ("close seats", "safe seats", lambda c: None if c["seat_class"] is None else c["seat_class"] == "close"),
    "close race": ("close races", "safe races", lambda c: None if c["race_class"] is None else c["race_class"] == "close"),
}


def term_rows(people):
    """Every per-term test, in four families, with adjusted p-values within each family."""
    lists = {"preregistered 57": terms_prespecified.TERMS, "current list": terms.TERMS}
    years = {"incumbent": YEARS, "close seat": seat_years(people), "close race": YEARS}
    cells = defaultdict(list)
    for y in YEARS:
        for g in PARTIES:
            cells[(y, g)] = [c for c in people if c["year"] == y and c["party"] == g]
    rows = []
    for lname, tl in lists.items():
        for comp, (la, lb, split) in COMPARISONS.items():
            family = f'{lname}, {"race result" if comp == "close race" else "incumbent and close seat"}'
            for th, lab, _ in tl:
                for y in years[comp]:
                    for g in PARTIES:
                        r = term_test(cells[(y, g)], lab, split)
                        if "fisher_p" not in r:
                            continue
                        h4 = lname.startswith("pre") and comp == "close seat" and y == "2022" and g == "Democratic" and lab == "inflation"
                        rows.append(dict(r, list=lname, family=family, status="confirmatory (H4)" if h4 else "exploratory",
                                         theme=th, term=lab, hidden=lab in HIDDEN, year=y, party_group=g,
                                         comparison=comp, group_a=la, group_b=lb))
    for fam in sorted({r["family"] for r in rows}):
        sub = [r for r in rows if r["family"] == fam]
        ps = [r["fisher_p"] for r in sub]
        for r, b, yv in zip(sub, inf.benjamini_hochberg(ps), inf.benjamini_yekutieli(ps)):
            r["q_bh"], r["q_by"] = b, yv
    return rows


LAYER_HEADER = ["comparison", "theme", "term", "year", "party_group", "group_a", "group_b", "a_analyzed", "b_analyzed",
                "a_share_own_language", "b_share_own_language", "difference_own_language",
                "a_share_all_mentions", "b_share_all_mentions", "difference_all_mentions",
                "difference_from_endorsement_passages"]


def layer_rows(people):
    """Every group comparison of every current-list term in both layers: the share using the term in its own
    language and the share mentioning it at all (own language or endorsement passages), and how much of the
    difference between the groups the endorsement passages add. A comparison whose all-mentions difference
    is far from its own-language difference rests on endorsements, not on how the candidates write."""
    years = {"incumbent": YEARS, "close seat": seat_years(people), "close race": YEARS}
    groups = [("party", y, "All", "Democratic", "Republican",
               [c for c in people if c["year"] == y and c["party"] == "Democratic"],
               [c for c in people if c["year"] == y and c["party"] == "Republican"]) for y in YEARS]
    for comp, (la, lb, split) in COMPARISONS.items():
        for y in years[comp]:
            for g in PARTIES:
                cell = [c for c in people if c["year"] == y and c["party"] == g]
                groups.append((comp, y, g, la, lb, [c for c in cell if split(c) is True],
                               [c for c in cell if split(c) is False]))
    share = lambda cs, lab, f: sum(lab in c[f] for c in cs) / len(cs)
    out = []
    for comp, y, g, la, lb, a, b in groups:
        if not a or not b:
            continue
        for th, lab, _ in terms.TERMS:
            ao, bo, aa, ba = share(a, lab, "uses"), share(b, lab, "uses"), share(a, lab, "uses_all"), share(b, lab, "uses_all")
            out.append([comp, th, lab, y, g, la, lb, len(a), len(b), round(ao, 4), round(bo, 4), round(ao - bo, 4),
                        round(aa, 4), round(ba, 4), round(aa - ba, 4), round((aa - ba) - (ao - bo), 4)])
    return out


TERM_HEADER = ["list", "family", "status", "theme", "term", "hidden_on_site", "year", "party_group", "comparison",
               "group_a", "a_using", "a_analyzed", "a_share", "group_b", "b_using", "b_analyzed", "b_share",
               "difference_a_minus_b", "difference_low", "difference_high", "fisher_p", "q_benjamini_hochberg",
               "q_benjamini_yekutieli"]


def _term_line(r):
    return [r["list"], r["family"], r["status"], r["theme"], r["term"], int(r["hidden"]), r["year"], r["party_group"],
            r["comparison"], r["group_a"], r["a_using"], r["a_n"], round(r["a_share"], 4), r["group_b"], r["b_using"],
            r["b_n"], round(r["b_share"], 4), round(r["difference"], 4), round(r["low"], 4), round(r["high"], 4),
            f'{r["fisher_p"]:.4g}', f'{r["q_bh"]:.4g}', f'{r["q_by"]:.4g}']


def top_ten(year="2020"):
    """Each party's ten preregistered terms with the largest gap favoring it in `year` (results/term_gaps.csv)."""
    pre = {lab for _, lab, _ in terms_prespecified.TERMS}
    gaps = [(float(r["gap_dem_minus_rep"]), r["term"]) for r in csv.DictReader(open(RESULTS / "term_gaps.csv", encoding="utf-8"))
            if r["year"] == year and r["term"] in pre]
    gaps.sort()
    return {"Democratic": [t for _, t in gaps[::-1][:10]], "Republican": [t for _, t in gaps[:10]]}


def _count(people, labels):
    labels = set(labels)
    return np.array([len(c["uses"] & labels) for c in people], float)


def _perm_row(name, part, years, status, people, values, group, stat_strata, perm_strata, la, lb, predicted):
    group = np.asarray(group, bool)
    stat = lambda g: stratified_difference(values, g, stat_strata)
    obs, p = permutation_test(stat, group, perm_strata)
    return dict(hypothesis=name, part=part, years=years, status=status, test="permutation, tercile-stratified",
                group_a=la, a_n=int(group.sum()), a_mean=round(float(values[group].mean()), 3),
                group_b=lb, b_n=int((~group).sum()), b_mean=round(float(values[~group].mean()), 3),
                statistic=round(obs, 4), p=p, predicted=predicted)


def _fisher_row(name, part, year, status, people, term, split, la, lb, predicted):
    r = term_test(people, term, split)
    return dict(hypothesis=name, part=part, years=year, status=status, test="Fisher's exact, two-sided",
                group_a=la, a_n=r["a_n"], a_mean=round(r["a_share"], 4), group_b=lb, b_n=r["b_n"],
                b_mean=round(r["b_share"], 4), statistic=round(r["difference"], 4), p=r["fisher_p"], predicted=predicted,
                a_using=r["a_using"], b_using=r["b_using"])


def h5_close_gap(people, values):
    """H5 part 2: challenger minus incumbent difference in safe seats minus the same in close seats."""
    close = np.array([c["seat_class"] == "close" for c in people])
    terc = np.array([c["terc"] for c in people])
    def stat(g):
        return (stratified_difference(values[~close], g[~close], terc[~close])
                - stratified_difference(values[close], g[close], terc[close]))
    return stat, close * 3 + terc


def hypotheses(people):
    rows = []
    pre = [lab for _, lab, _ in terms_prespecified.TERMS]
    cur = [lab for _, lab, _ in terms.TERMS]
    sy = seat_years(people)
    by = lambda years, party=None: [c for c in people if c["year"] in years and (party is None or c["party"] == party)]
    status = lambda y: "exploratory (2026)" if y == "2026" else "confirmatory"

    # H4: close against safe seats, one test each.
    for y in sy:
        for party, term, pred, part in (("Democratic", "inflation", "+", "Democrats, inflation"),
                                        ("Republican", "abortion", "-", "Republicans, abortion")):
            st = status(y) if party == "Democratic" else "exploratory"
            split = COMPARISONS["close seat"][2]
            rows.append(_fisher_row("H4", part, y, st, by([y], party), term, split, "close seats", "safe seats", pred))
    for y in YEARS:  # secondary, after-the-fact measure
        for party, term, pred, part in (("Democratic", "inflation", "+", "Democrats, inflation, race result"),
                                        ("Republican", "abortion", "-", "Republicans, abortion, race result")):
            rows.append(_fisher_row("H4", part, y, "exploratory", by([y], party), term, COMPARISONS["close race"][2],
                                    "close races", "safe races", pred))

    # H5 part 1: challengers (non-incumbents) against incumbents, number of terms used.
    def h5(years, labels, st, part, flag="non-incumbent", subset=None):
        p = [c for c in by(years) if subset is None or subset(c)]
        v = _count(p, labels)
        g = [not c["inc"] for c in p]
        if flag == "challenger":
            p2 = [c for c in p if c["inc"] or c["challenger"]]
            v, g, p = _count(p2, labels), [c["challenger"] for c in p2], p2
        terc = np.array([c["terc"] for c in p])
        ystrata = np.array([YEARS.index(c["year"]) * 3 + c["terc"] for c in p])
        la = "challengers" if flag == "challenger" else "non-incumbents"
        rows.append(_perm_row("H5", part, "+".join(years), st, p, v, g, terc, ystrata, la, "incumbents", "+"))

    early = [y for y in YEARS if y != "2026"]
    h5(early, pre, "confirmatory", "challengers use more terms (57 terms)")
    for y in YEARS:
        h5([y], pre, status(y) if y == "2026" else "exploratory (one year)", "challengers use more terms (57 terms)")
    h5(early, cur, "exploratory", "challengers use more terms (current list)")
    h5(early, pre, "exploratory", "challengers use more terms (57 terms, open seats left out)", flag="challenger")
    for g in PARTIES:
        h5(early, pre, "exploratory", f"challengers use more terms (57 terms, {PLURAL[g]} only)", subset=lambda c, g=g: c["party"] == g)

    # H5 part 2: the challenger gap is smaller in close seats.
    for y in sy:
        p = by([y])
        v = _count(p, pre)
        stat, strata = h5_close_gap(p, v)
        g = np.array([not c["inc"] for c in p])
        obs, pv = permutation_test(stat, g, strata)
        close = np.array([c["seat_class"] == "close" for c in p])
        terc = np.array([c["terc"] for c in p])
        dc = stratified_difference(v[close], g[close], terc[close])
        ds = stratified_difference(v[~close], g[~close], terc[~close])
        rows.append(dict(hypothesis="H5", part="challenger gap smaller in close seats (57 terms)", years=y,
                         status=status(y), test="permutation, tercile-stratified, difference of differences",
                         group_a="safe seats: challenger gap", a_n=int((~close).sum()), a_mean=round(ds, 3),
                         group_b="close seats: challenger gap", b_n=int(close.sum()), b_mean=round(dc, 3),
                         statistic=round(obs, 4), p=pv, predicted="+"))

    # H6: own-party safe seats use more of the party's ten most distinctive 2020 terms.
    tens = top_ten()
    for y in sy:
        for g in PARTIES:
            p = by([y], g)
            v = _count(p, tens[g])
            grp = [c["seat_class"] == "safe own" for c in p]
            terc = np.array([c["terc"] for c in p])
            rows.append(_perm_row("H6", f"{PLURAL[g]}, own party's ten terms", y, status(y), p, v, grp, terc, terc,
                                  "safe for own party", "close or safe for other party", "+"))
            # Exploratory: incumbents sit more often in safe seats, so the same test within incumbency groups.
            inc6 = np.array([c["inc"] for c in p])
            rows.append(_perm_row("H6", f"{PLURAL[g]}, own party's ten terms, within incumbency", y, "exploratory", p,
                                  v, grp, terc + 3 * inc6, terc + 3 * inc6, "safe for own party",
                                  "close or safe for other party", "+"))
    for r in rows:
        r["direction_as_predicted"] = (r["statistic"] > 0) == (r["predicted"] == "+")
        r["supported"] = r["direction_as_predicted"] and r["p"] < 0.05
    return rows, tens


HYP_HEADER = ["hypothesis", "part", "years", "status", "test", "group_a", "a_n", "a_using", "a_mean", "group_b", "b_n",
              "b_using", "b_mean", "statistic_a_minus_b", "p", "predicted_sign", "direction_as_predicted",
              "supported_at_0.05"]


def main():
    people = load()
    with open(RESULTS / "incumbency_coverage.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(COVERAGE_HEADER)
        w.writerows(coverage(people))
    rows = term_rows(people)
    with open(RESULTS / "incumbency_terms.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(TERM_HEADER)
        w.writerows(_term_line(r) for r in rows)
    with open(RESULTS / "group_layers.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(LAYER_HEADER)
        w.writerows(layer_rows(people))
    hyp, tens = hypotheses(people)
    with open(RESULTS / "incumbency_hypotheses.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(HYP_HEADER)
        for r in hyp:
            w.writerow([r["hypothesis"], r["part"], r["years"], r["status"], r["test"], r["group_a"], r["a_n"],
                        r.get("a_using", ""), r["a_mean"], r["group_b"], r["b_n"], r.get("b_using", ""), r["b_mean"],
                        r["statistic"], f'{r["p"]:.4g}', r["predicted"], int(r["direction_as_predicted"]),
                        int(r["supported"])])
    print("H6 terms:", tens)
    print("seat years:", seat_years(people))


if __name__ == "__main__":
    main()
