"""The terms the project counts, read from terms.toml, and the topics that group them on the site.

TERMS lists every term as (theme, name, finder), where the finder finds the term's uses in a text (rule.py).
ADDED_TERMS are the eight abortion wordings added after the first 57 terms.
"""
import tomllib
from pathlib import Path

from rule import Finder

ENTRIES = tomllib.loads((Path(__file__).parent / "terms.toml").read_text(encoding="utf-8"))["term"]


def _terms(*lists):
    return [(e["theme"], e["name"], Finder(e["words"], e.get("skip", ()), e.get("unless", ())))
            for e in ENTRIES if not lists or e["list"] in lists]


TERMS = _terms()
ADDED_TERMS = _terms("abortion")


# Topic chips group the grid into narrower user-facing categories than the five pre-registered themes.
# Each term is tagged with at least one topic. Topics_order lists the chips Carson wants on screen,
# Guns first because it is the use case he named, then the rest alphabetically.
_TOPICS = {
    "Guns": ["Second Amendment", "bear arms", "gun violence", "background checks",
             "NRA", "Moms Demand Action", "Giffords"],
    "Abortion": ["abortion", "reproductive rights / freedom / health care", "pro-life / unborn",
                 "Planned Parenthood", "NARAL / Reproductive Freedom for All", "National Right to Life",
                 "pro-choice", "a woman's right to choose", "bodily autonomy",
                 "Roe v. Wade / Dobbs", "abortion ban", "pro-abortion",
                 "partial-birth / late-term abortion", "right to life / sanctity of life"],
    "Immigration": ["border", "illegal immigration / aliens", "open borders", "fentanyl", "cartels",
                    "immigration / immigrants / migrants", "undocumented"],
    "Healthcare": ["health care", "Big Pharma", "Medicare", "Social Security", "mental health",
                   "health insurance", "prescription drugs",
                   "Affordable Care Act / Obamacare", "COVID-19 / coronavirus / pandemic",
                   "Medicaid", "out-of-pocket costs / deductibles / co-pays", "vaccines", "seniors / the elderly",
                   "disabilities / disabled"],
    "Economy": ["working people / working men and women", "working families", "working class", "middle class", "hardworking",
                "small business", "inflation", "cost of living", "affordable / affordability",
                "billionaires", "corporations / corporate", "housing", "economic growth",
                "special interests", "future generations", "rural", "Chamber of Commerce",
                "jobs", "spending", "regulation", "infrastructure", "agriculture", "homelessness",
                "economy / economic", "business", "manufacturing", "innovation", "families", "the rich / the wealthy",
                "poverty", "groceries / grocery", "rent / renters / tenants", "homeowners / homeownership", "budget",
                "national debt / federal debt", "SNAP / food stamps"],
    "Labor": ["unions", "minimum wage", "AFL-CIO", "Teamsters", "National Education Association / AFT",
              "SEIU", "AFSCME", "UAW"],
    "Taxes": ["tariffs", "tax cuts", "taxes"],
    "Education": ["parental rights", "school choice", "public schools", "education", "higher education",
                  "student loans / student debt", "STEM"],
    "Energy": ["climate", "clean energy", "energy independence / dominance", "renewable energy",
               "Sierra Club", "League of Conservation Voters", "energy", "the environment",
               "oil", "fossil fuels", "carbon / greenhouse gases", "Green New Deal", "clean air / clean water"],
    "Opposition": ["Trump", "Biden", "MAGA", "radical left", "socialism / socialist", "woke",
                   "extremist / extremism", "career politicians", "the swamp", "elites", "corruption",
                   "Republicans / Republican Party", "Democrats / Democratic Party", "Citizens United",
                   "conservative", "progressive", "communism / communist", "partisan / partisanship",
                   "both parties / both sides of the aisle", "lobbyists / lobbying", "overreach"],
    "Elections": ["democracy / democratic", "election integrity", "voting rights", "term limits",
                  "elected officials", "mail voting / absentee voting"],
    "Foreign Policy": ["China / CCP", "national security", "foreign policy / foreign affairs", "AIPAC", "military", "Israel",
                       "America First", "national defense", "wars", "Ukraine", "Afghanistan"],
    "Public Safety": ["law enforcement / police", "criminal justice", "public safety", "crime"],
    "Values": ["freedom", "liberty", "Constitution", "faith / God", "American Dream",
               "bipartisan", "common sense", "Human Rights Campaign", "human rights", "civil rights",
               "discrimination", "LGBTQ", "equality", "equity / equitable", "racial justice / racial equality",
               "inclusion / inclusive", "disparities"],
    "Veterans": ["veterans"],
    "Other": ["child care", "Supreme Court"],
    "AI": ["artificial intelligence", "data centers"],
}

TOPIC_MAP = {}
for _topic, _labels in _TOPICS.items():
    for _lab in _labels:
        TOPIC_MAP.setdefault(_lab, []).append(_topic)

# Any TERMS label missing from the explicit lists falls to Other, so no chart leaves the grid.
for _th, _lab, _ in TERMS:
    TOPIC_MAP.setdefault(_lab, ["Other"])

TOPICS_ORDER = ["Guns"] + sorted(k for k in _TOPICS if k != "Guns")
