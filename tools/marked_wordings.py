"""Writes results/marked_wordings.csv: where each of the 73 wordings the author marked ended, counted on the current text.

The outcomes, the random uses read and the reasons are rulings made by the rule in
artifacts/tagging-and-words/carson-reading/RULE.md: on 2026-12-04, and on 2026-12-05 for six wordings left out for
having fewer than 100 candidates that reached 100 on the recounted text (accessibility, insecurity,
independent-minded, emergency, hatred, surveillance), whose uses were read then. This file only recounts the candidates that use each wording,
each term, and each wording that was tested, on the analyzed Democratic and Republican sites. A new term needs at
least 100 candidates, and a wording left out for having fewer than 100 still needs fewer. Any row that no longer
holds is printed, and its outcome is not changed here.

  python marked_wordings.py
"""
import csv

from rule import Finder
from terms import ENTRIES

FLOOR = 100
TERM = {e["name"]: e for e in ENTRIES}

# The wordings tested that are not terms: (words, skipped phrases).
TESTED = {
    "security": (["security"], ["social security*"]),
    "leadership": (["leadership"], []),
    "conservative leadership": (["conservative leadership"], []),
    "private equity": (["private equity"], []),
    "accessible": (["accessible", "accessibility"], []),
    "accessible health care": (["accessible health care", "accessible healthcare", "access to accessible health*",
                                "accessible, affordable health*", "health care accessible", "healthcare accessible",
                                "affordable and accessible health*", "accessible and affordable health*",
                                "affordable, accessible health*"], []),
    "insecurity": (["insecurity", "insecurities", "insecure"], []),
    "food insecurity": (["food insecurity"], []),
    "charity": (["charity", "charities", "charitable"], []),
    "charities": (["charities"], []),
    "lockdowns": (["lockdown", "lockdowns", "lock down", "lock downs", "locked down", "locking down"], []),
    "debt": (["debt", "debts"], ["debt of gratitude"]),
    "innovation": (["innovation", "innovations", "innovative", "innovate", "innovates", "innovating", "innovator",
                    "innovators"], []),
    "people over profits": (["people over profit", "people over profits", "people before profit",
                             "people before profits", "profits over people", "profit over people", "people not profits",
                             "people, not profits"], []),
    "intersectional": (["intersectional", "intersectionality", "intersectionally"], []),
    "diverse": (["diversity", "diverse"], ["biological diversity", "crop diversity", "diverse energy", "diverse economy",
                                           "diverse ecosystem*", "diverse agricultur*", "diverse career",
                                           "diverse experience*", "diverse array", "diverse range", "diverse set",
                                           "as diverse as", "geographically diverse"]),
    "diversity": (["diversity"], ["biological diversity", "crop diversity"]),
    "both": (["both parties", "both sides", "both major parties", "both political parties"],
             ["both sides of the border", "both sides of a", "both sides of our", "both sides of the debate"]),
    "independent-minded": (["independent minded", "independent mind", "independent mindedness", "independent voice",
                            "independent voices", "independent leader", "independent leaders", "independent leadership",
                            "independent thinker", "independent thinkers", "independent thinking", "independent spirit",
                            "independent streak", "fiercely independent", "independently minded"], []),
    "welfare": (["welfare"], ["animal welfare", "child welfare", "children's welfare", "youth welfare", "general welfare",
                              "corporate welfare", "health and welfare", "safety and welfare", "welfare and safety",
                              "public welfare", "morale, welfare", "welfare of", "social welfare organization*"]),
    "emergency": (["emergency", "emergencies"], []),
    "declared emergency": (["national emergency", "national emergencies", "public health emergency",
                            "public health emergencies", "state of emergency", "states of emergency",
                            "climate emergency", "emergency powers"], []),
    "hate": (["hate", "hatred", "hateful"], []),
    "hatred": (["hatred", "hate crime", "hate crimes", "hate speech", "hate group", "hate groups", "hate motivated",
                "anti hate"], []),
    "surveillance": (["surveillance", "surveil", "surveils", "surveilled", "surveilling"], []),
}

# Uses right of the 30 read for each new term.
RIGHT = {"economy / economic": 30, "equality": 30, "equity / equitable": 28, "America First": 30, "oil": 30,
         "racial justice / racial equality": 30, "disabilities / disabled": 30, "Afghanistan": 30, "Ukraine": 29,
         "lobbyists / lobbying": 27, "communism / communist": 30, "families": 27, "business": 29,
         "out-of-pocket costs / deductibles / co-pays": 29, "groceries / grocery": 29, "rent / renters / tenants": 29,
         "STEM": 29, "national debt / federal debt": 30, "national defense": 29, "wars": 28, "poverty": 30,
         "SNAP / food stamps": 30, "innovation": 28, "inclusion / inclusive": 27,
         "both parties / both sides of the aisle": 30, "vaccines": 30, "seniors / the elderly": 29,
         "student loans / student debt": 30, "partisan / partisanship": 30, "manufacturing": 30, "Medicaid": 30,
         "undocumented": 30, "Green New Deal": 30, "carbon / greenhouse gases": 29, "fossil fuels": 30,
         "clean air / clean water": 30, "overreach": 29, "homeowners / homeownership": 30, "conservative": 30,
         "progressive": 30, "budget": 28, "disparities": 29, "mail voting / absentee voting": 30,
         "the rich / the wealthy": 29}

N, J, A, X = "new term", "joined a term", "already counted", "not added"
PASSED = "Enough candidates use it, and it has one political meaning."
NARROWER = "The wider list first tested ({}) is used by {{{}}} candidates and {} of 30 uses were right: {}. The narrower wording passed."
DEBT = NARROWER.format("debt and debts", "debt", 17, "the rest were student, medical and household debt")
INNOVATION = NARROWER.format("innovation, innovative and innovate", "innovation", 22, "innovative often only praised a person or a program")
BOTH = NARROWER.format("both parties and both sides", "both", 26, "the rest were the two sides of a river, a contract or a sale")
EMERGENCY = NARROWER.format("emergency and emergencies", "emergency", 21, "the rest were emergency rooms and personal or medical emergencies")
FEWER = "Fewer than 100 candidates."

# (wording, outcome, term, tested, uses_read, uses_right, reason). For a new term with no uses read here, tested is
# the term and the reading is in RIGHT. Otherwise tested names a TESTED list. {name} in a reason is that TESTED list's count.
ROWS = [
    ("economy", N, "economy / economic", None, None, None, PASSED),
    ("security", X, None, "security", 30, 22, "Too broad: private, data, job and school security, and military jobs. The narrower wording, national security, is already a term, and border security is counted by the term border."),
    ("equality", N, "equality", None, None, None, PASSED),
    ("leadership", X, None, "conservative leadership", None, None, "Too broad: of 30 uses of leadership ({leadership} candidates) 10 had the stated meaning, and the rest were jobs, awards and praise. The most used narrower wording has fewer than 100 candidates."),
    ("America first", N, "America First", None, None, None, PASSED),
    ("oil", N, "oil", None, None, None, PASSED),
    ("private equity", X, None, "private equity", None, None, FEWER),
    ("accessibility", X, None, "accessible health care", 30, 30, "Too broad: of 30 uses of accessible and accessibility ({accessible} candidates) 23 had the stated meaning. The others were website notices, buildings and open public officials. The narrower wording, accessible health care, had 30 of 30 right, but the term health care already counts every use of it."),
    ("insecurity", X, None, "insecurity", 30, 26, "26 of 30 uses were about economic hardship, one under the limit. The others were border insecurity, energy supply and fear in general. The narrower wording, food insecurity, has {food insecurity} candidates."),
    ("racial justice", N, "racial justice / racial equality", None, None, None, "Racial justice, racial equality and racial equity are wordings for one idea, so they make one term."),
    ("war crimes", A, "crime", None, None, None, "The term crime counts it."),
    ("disabled", N, "disabilities / disabled", None, None, None, PASSED),
    ("Afghanistan", N, "Afghanistan", None, None, None, PASSED),
    ("Ukraine", N, "Ukraine", None, None, None, PASSED),
    ("disabilities", N, "disabilities / disabled", None, None, None, PASSED),
    ("charities", X, None, "charities", None, None, "Too broad: of 30 uses of charity, charities and charitable ({charity} candidates) 6 were about politics or policy, and the rest were volunteer work and biography. The plural alone has fewer than 100 candidates."),
    ("lobbyists", N, "lobbyists / lobbying", None, None, None, PASSED),
    ("Communist", N, "communism / communist", None, None, None, PASSED),
    ("families", N, "families", None, None, None, "Families as the people that policy affects. Singular family is left out, because it is mostly the candidate's own family."),
    ("business", N, "business", None, None, None, "Companies and the people who own and run them. The term small business is inside it."),
    ("deductibles", N, "out-of-pocket costs / deductibles / co-pays", None, None, None, "Deductibles, co-pays and out-of-pocket costs are wordings for one idea: what insured patients pay themselves."),
    ("co-pays", N, "out-of-pocket costs / deductibles / co-pays", None, None, None, "Deductibles, co-pays and out-of-pocket costs are wordings for one idea: what insured patients pay themselves."),
    ("groceries", N, "groceries / grocery", None, None, None, PASSED),
    ("rent", N, "rent / renters / tenants", None, None, None, PASSED),
    ("equitable", N, "equity / equitable", None, None, None, PASSED),
    ("STEM", N, "STEM", None, None, None, PASSED),
    ("lockdowns", X, None, "lockdowns", None, None, FEWER),
    ("overspending", J, "spending", None, None, None, "Another form of spending. It adds {overspending} candidates."),
    ("debt", N, "national debt / federal debt", None, None, None, DEBT),
    ("federal debt", N, "national debt / federal debt", None, None, None, DEBT),
    ("national defense", N, "national defense", None, None, None, PASSED),
    ("wars", N, "wars", None, None, None, PASSED),
    ("public housing", A, "housing", None, None, None, "The term housing counts it."),
    ("poverty", N, "poverty", None, None, None, PASSED),
    ("SNAP", N, "SNAP / food stamps", None, None, None, PASSED),
    ("innovation", N, "innovation", None, None, None, INNOVATION),
    ("inclusive", N, "inclusion / inclusive", None, None, None, PASSED),
    ("people over profits", X, None, "people over profits", None, None, FEWER),
    ("intersectional", X, None, "intersectional", None, None, FEWER),
    ("diverse", X, None, "diversity", 30, 25, "Too broad: of 30 uses of diverse and diversity ({diverse} candidates) 25 were about people, and the rest were economies, landscapes and lists of things. Diversity alone had 25 right too."),
    ("both sides", N, "both parties / both sides of the aisle", None, None, None, BOTH),
    ("vaccine", N, "vaccines", None, None, None, PASSED),
    ("senior citizens", N, "seniors / the elderly", None, None, None, PASSED),
    ("student loans", N, "student loans / student debt", None, None, None, PASSED),
    ("communism", N, "communism / communist", None, None, None, PASSED),
    ("partisan", N, "partisan / partisanship", None, None, None, PASSED),
    ("independent-minded", N, "independent-minded / independent voice", "independent-minded", 30, 29, "Independence from party, in the wordings independent voice, independent leader and independent thinker. The marked wording alone is rare."),
    ("both parties", N, "both parties / both sides of the aisle", None, None, None, BOTH),
    ("manufacturing", N, "manufacturing", None, None, None, PASSED),
    ("welfare", X, None, "welfare", 30, 26, "26 of 30 uses were right, one under the limit, both before and after more phrases were skipped. The others were the well-being of troops or consumers, child welfare, and tax-exempt social welfare organizations."),
    ("Medicaid", N, "Medicaid", None, None, None, PASSED),
    ("illegal migrants", J, "illegal immigration / aliens", None, None, None, "Another wording for the same people. Illegal migrant, illegal migrants and illegal migration were added."),
    ("emergency", N, "national emergency / public health emergency", "declared emergency", 30, 30, EMERGENCY),
    ("migrants", J, "immigration / immigrants / migrants", None, None, None, "Another wording for the same people. The term now counts immigrants, migrants and immigrate too, and its name says so."),
    ("undocumented", N, "undocumented", None, None, None, PASSED),
    ("hatred", X, None, "hatred", 30, 26, "Too broad: of 30 uses of hate, hatred and hateful ({hate} candidates) 22 were about hostility to a group of people. Of 30 uses of the narrower wordings, 26 were, one under the limit. The others were hatred of the country, rancor in politics and hatred in general. Hate crimes, the most used of them, is already counted by the term crime."),
    ("climate change", A, "climate", None, None, None, "The term climate counts it."),
    ("Green New Deal", N, "Green New Deal", None, None, None, PASSED),
    ("carbon footprint", N, "carbon / greenhouse gases", None, None, None, "Too narrow alone, so it is one of the wordings for carbon and other gases that warm the climate."),
    ("fossil fuels", N, "fossil fuels", None, None, None, PASSED),
    ("clean air", N, "clean air / clean water", None, None, None, "Clean air and clean water are named together on most of these sites, so they make one term."),
    ("federal overreach", N, "overreach", None, None, None, "Federal, government and regulatory overreach are one idea."),
    ("homeowners", N, "homeowners / homeownership", None, None, None, PASSED),
    ("conservative", N, "conservative", None, None, None, PASSED),
    ("surveillance", X, None, "surveillance", 30, 20, "20 of 30 uses were about watching people as a privacy issue. The others were border technology, military reconnaissance, disease tracking, drug safety and spam. The most used narrower wording, government surveillance, has fewer than 100 candidates."),
    ("budget", N, "budget", None, None, None, PASSED),
    ("disparities", N, "disparities", None, None, None, PASSED),
    ("progressives", N, "progressive", None, None, None, PASSED),
    ("absentee voting", N, "mail voting / absentee voting", None, None, None, "States use both names for voting with a ballot sent by mail, so they make one term."),
    ("pandemic", J, "COVID-19 / coronavirus / pandemic", None, None, None, "Another wording for the same thing. Its name says so now. The next pandemic is skipped."),
    ("fossil fuel", N, "fossil fuels", None, None, None, PASSED),
    ("police violence", A, "law enforcement / police", None, None, None, "The term law enforcement / police counts it."),
    ("the rich", N, "the rich / the wealthy", None, None, None, PASSED),
]
HEADER = ["wording", "outcome", "term", "wording_candidates", "tested", "tested_candidates", "uses_read", "uses_right",
          "reason"]
# How a TESTED list is named in the tested column, where that differs from its key.
SHOWN = {"accessible health care": "accessible health care, in any word order",
         "insecurity": "insecurity and its other forms", "lockdowns": "lockdowns and its other forms",
         "people over profits": "people over profits and its other wordings",
         "intersectional": "intersectional and its other forms",
         "independent-minded": "independent-minded, and independent voice, leader or thinker",
         "welfare": "welfare, with more phrases of other meanings skipped",
         "declared emergency": "national, public health or climate emergency, and state of emergency",
         "hatred": "hatred, hate crimes, hate speech and hate groups",
         "surveillance": "surveillance and its other forms"}


def users(texts, words, skip=(), unless=()):
    f = Finder(words, skip, unless)
    return {k for k, t in texts.items() if f.search(t)}


def rows(texts):
    """The rows of marked_wordings.csv, counted on texts ({(year, cand_key): text})."""
    count = {name: len(users(texts, *lst)) for name, lst in TESTED.items()}
    term = lambda name: users(texts, TERM[name]["words"], TERM[name].get("skip", ()), TERM[name].get("unless", ()))
    spend = TERM["spending"]
    count["overspending"] = len(term("spending") - users(texts, [w for w in spend["words"] if w != "overspending"],
                                                         spend.get("skip", ()), spend.get("unless", ())))
    out = []
    for wording, outcome, name, tested, read, right, reason in ROWS:
        reason = reason.format(**{k: f"{v:,}" for k, v in count.items()})
        if outcome == N and read is None:
            tested, tested_n, read, right = name, len(term(name)), 30, RIGHT[name]
        elif tested:
            tested, tested_n = SHOWN.get(tested, tested), count[tested]
        else:
            tested = tested_n = None
        out.append([wording, outcome, name or "", len(users(texts, [wording])), tested or "",
                    "" if tested_n is None else tested_n, read or "", right or "", reason])
    return out


def off_the_floor(rows):
    """The wordings whose outcome the 100-candidate floor no longer gives: a new term under it, or a wording
    left out for its count (no uses were read) that now reaches it."""
    return [r[0] for r in rows if (r[1] == N and r[5] < FLOOR) or (r[1] == X and r[6] == "" and r[5] >= FLOOR)]


def main(texts):
    import analyze
    out = rows(texts)
    with open(analyze.RESULTS / "marked_wordings.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([HEADER, *out])
    for wording in off_the_floor(out):
        print(f"the 100-candidate floor no longer gives the outcome for: {wording}")


if __name__ == "__main__":
    import analyze
    meta, *_, analyzed = analyze.analyzed_texts()
    main({k: t for k, t in analyzed.items() if meta[k]["party_group"] in ("Democratic", "Republican")})
