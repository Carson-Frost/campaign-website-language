"""Which term matches count as a candidate's own language.

Two rules apply to every term, in this order:

1. Endorsement and rating passages are not the candidate's language. A passage is every paragraph of an
   endorsements page, a list of endorsers under an endorsement heading, and any sentence that reports an
   endorsement or a group's rating of the candidate. These passages are removed before any term is
   matched, and the outside groups they name form the endorsement measure instead. A sentence of more
   than 12 words that reports an endorsement, outside an endorsements page, feeds the endorsement
   measure and also stays language (split_page).
2. A match inside a proper name is not the term: the title of a bill or law, the name of an outside
   organization (an interest group, a union, a PAC, a party other than the two major ones), a caucus,
   or an award. "inflation" does not count in "Inflation Reduction Act", nor "freedom" in "Freedom
   Caucus", nor "human rights" in "Human Rights Campaign". A match that covers the whole name still
   counts, so the term "Affordable Care Act" counts the law's name.

Legal boilerplate (the "Paid for by" line, FEC contribution notices, text-message consent terms) leaves
term counts on every page, before either rule (strip_boilerplate).

A candidate's own sentences about the record stay language: "I passed bipartisan bills" and "I voted
to defund Planned Parenthood" both count for their terms (the group's name itself is masked by rule 2).
"""
import re
from functools import lru_cache

# Rule 1: endorsement and rating passages.
ENDORSE_PAGE = re.compile(r"endors", re.I)  # in a page URL
# An endorsement is received ("endorsed by", "her endorsement") or given to a named person or group ("the AFL-CIO
# endorses Jane Smith"). A candidate endorsing a policy ("he has endorsed legislation to") is not one (round 1).
ENDORSE = re.compile(
    r"(?i:\bendorsed by\b|\bendorsements?\b|\bproud(?:ly)? (?:to be )?(?:supported|backed) by\b|\bbacked by\b|"
    r"\bearned the (?:support|backing) of\b|\brecommended by\b)|"
    r"(?i:\bendors(?:es|ed|ing)) (?:(?:the|our|her|him|his) )?(?=[A-Z])")
RATING_WORD = re.compile(r"\brat(?:ing|ings|ed)\b|\bscorecards?\b|\bscored?\b|\bgrades?\b", re.I)
RATING_MARK = re.compile(r"(?<![\w])[\"'‘“]?[A-F][+-]?[\"'’”]?(?= rating\b| grade\b|$|[\s,.;)])|\b\d{2,3} ?%|"
                         r"\b\d{2,3} percent\b|\blifetime\b|\bperfect\b|\bzero\b")
LIST_LINE_WORDS = 12  # a line this short under an endorsement heading is one entry of the list
# A list of endorsers ends at the site's menu (a bare "Endorsements" link is often a menu item) or at a sentence.
LIST_END = re.compile(
    r"^\W*(?:home|about\b.*|issues|the issues|on the issues|priorities|.*\bnews\b.*|press\b.*|media|blog|donate|"
    r"volunteer\b.*|contribute|get involved|join\b.*|sign up\b.*|events?|contact\b.*|shop|store|menu|toggle\b.*|"
    r"meet\b.*|accomplishments|record|paid for by\b.*|copyright\b.*|share|email|facebook|twitter|instagram|youtube)\W*$|"
    r"^\S+(?: \S+){4,}[.!?]$", re.I)

SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[\"'“A-Z0-9])")

# Legal boilerplate is not the candidate's language either, on any page: the "Paid for by" line, the FEC
# contribution notices of a donation form, and text-message consent terms. A sentence that holds one leaves the
# text every term is counted in, and the endorsement measure too ("labor unions" in "Contributions from
# corporations, labor unions ... are prohibited" is not about unions; the owner's ruling, 2026-11-29).
BOILERPLATE = re.compile(
    r"\bpaid for by (?:the )?(?-i:[A-Z])|\bauthorized by (?:any|the|this) candidate\b|"  # not "paid for by cutting"
    r"\bcontributions?\b.{0,120}\b(?:not (?:tax[- ])?deductible|prohibited|federal law|fec\b|federal election commission)|"
    r"\b(?:corporations|labor unions|federal contractors|foreign nationals)\b.{0,80}\b(?:prohibited|may not contribute)|"
    r"\bfederal law requires\b.{0,80}\b(?:best efforts|collect|report)\b|"
    r"\b(?:msg|message) (?:&|and) data rates\b|\breply stop\b|\bconsent to receive\b.{0,80}\b(?:texts?|messages|calls)\b|"
    r"\bby providing your (?:phone|mobile|cell)\b", re.I | re.S)


def is_endorsement(sentence):
    """True when one sentence reports an endorsement or a group's rating."""
    if ENDORSE.search(sentence):
        return True
    return bool(RATING_WORD.search(sentence) and RATING_MARK.search(sentence))


def strip_boilerplate(paragraphs, out=None):
    """paragraphs without their legal boilerplate sentences, which go to the list out when one is given."""
    kept = []
    for para in paragraphs:
        sents = SENTENCE.split(para)
        legal = [s for s in sents if BOILERPLATE.search(s)]
        if out is not None and legal:
            out.append(" ".join(legal))
        rest = [s for s in sents if not BOILERPLATE.search(s)]
        if rest:
            kept.append(" ".join(rest) if legal else para)
    return kept


def split_page(url, paragraphs, boilerplate=None):
    """(language, endorsement) paragraph lists for one page's paragraphs, in order.

    Sentences that report an endorsement or a rating go to the endorsement side. STAYS: one longer than
    LIST_LINE_WORDS words also stays language, because the owner ruled that a candidate's own stance in a
    sentence that also reports an endorsement ("I have a 100% pro-choice record and have been endorsed by
    ...") is the candidate's language (2026-11-29); the group's name in it is still masked by rule 2. A
    short line (a list entry, an "Endorsed By" heading) and every paragraph of an endorsements page leave.
    Legal boilerplate leaves both sides first, into the list boilerplate when one is given.
    """
    paragraphs = strip_boilerplate(paragraphs, boilerplate)
    if ENDORSE_PAGE.search(url or ""):
        return [], list(paragraphs)
    lang, endo, in_list = [], [], False
    for para in paragraphs:
        words = len(para.split())
        if in_list and words <= LIST_LINE_WORDS and not LIST_END.match(para):
            endo.append(para)
            continue
        in_list = False
        kept, cut = [], []
        for s in SENTENCE.split(para):
            if is_endorsement(s):
                cut.append(s)
                if len(s.split()) > LIST_LINE_WORDS:
                    kept.append(s)  # a full sentence also states the candidate's own words (STAYS, above)
            else:
                kept.append(s)
        if cut:
            endo.append(" ".join(cut))
            in_list = words <= LIST_LINE_WORDS  # a short endorsement line is a heading over a list
        if kept:
            lang.append(" ".join(kept))
    return lang, endo


# Rule 2: proper names.
_W = r"(?:[A-Z][\w'’.&-]*|[0-9]+)"  # a capitalized word, an acronym, or a number
_C = r"(?:of|and|for|the|to|in|on|a|an|with|from|against|by|at|&)"  # lowercase words inside a title
_RUN = rf"{_W}(?: (?:{_W}|{_C}))*?"  # words joined by single spaces, never across a line
# Round 1 of the hand check dropped four designators that mostly end headings rather than names: "Law"
# ("Public Safety and Law Enforcement"), "Action" ("Fighting For Climate Action"), "Fund" ("Social Security
# Trust Fund") and "Voters". The names they did catch are listed in NAMED instead.
LAW = rf"\b{_RUN} (?:Act|ACT)\b(?: of \d{{4}})?"
ORG_END = (r"Association|Federation|Union|Council|Foundation|Institute|Alliance|League|Club|Campaign|PAC|"
           r"Society|Coalition|Network|Caucus|Party|Award|Awards|Prize|Medal|Project|Organization")
ORG = rf"\b{_RUN} (?:{ORG_END})\b"
ORG_START = r"\b(?:League|Medal|Chamber|Friends|Club|Hall|Order) (?:of|for) " + rf"{_RUN}\b"
NAMED = [  # names the patterns above miss: no designator word, or a lowercase start
    r"planned parenthood", r"national right to life", r"susan b\.? anthony(?: list| pro-life america)?",
    r"sba (?:list|pro-life america)", r"moms demand action", r"everytown(?: for gun safety)?", r"giffords",
    r"naral(?: pro-choice america)?", r"emily'?s list", r"aipac", r"j street",
    r"americans for prosperity", r"freedomworks", r"heritage action", r"club for growth", r"end citizens united",
    r"nra", r"afl-?cio", r"seiu", r"afscme", r"uaw", r"teamsters", r"votevets", r"moveon", r"indivisible",
    r"our revolution", r"justice democrats", r"turning point(?: usa| action)?", r"protect our care",
    r"gun owners of america", r"american federation of teachers", r"aft",
    r"american rescue plan", r"one big beautiful bill", r"build back better", r"bipartisan infrastructure law",
    r"clean water action", r"league of conservation voters",
]
CASED = [  # names that are also everyday phrases, so they count only when capitalized as a name
    r"Reproductive Freedom [Ff]or All", r"REPRODUCTIVE FREEDOM FOR ALL",
    r"(?:[A-Z][\w.'’-]* )+Right [Tt]o Life",  # a state group ("Texas Right to Life"), as "National Right to Life"
]
NAME = re.compile("|".join([LAW, ORG, ORG_START] + [rf"(?i:\b{n}\b)" for n in NAMED] + [rf"\b{n}\b" for n in CASED]))
# The two major parties and their own bodies (the Texas Republican Party, the House Democratic Caucus) are not
# outside groups.
MAJOR_PARTY = re.compile(r"\b(?:democrat\w*|republican|gop)\b(?: \w+)? (?:party|caucus|conference)$", re.I)
# A capitalized run often starts before the name itself: "President Trump's Tax Cuts and Jobs Act",
# "Pass the John Lewis Voting Rights Act". The name starts after the last possessive or the last "the",
# unless that would leave only the designator ("State of the Union" stays whole).
TRIMS = (re.compile(r"\w['’]s "), re.compile(r"(?:^|(?<= ))(?:the|a|an) ", re.I))


def _trim(s):
    """Offset in s where the name starts."""
    start = 0
    for t in TRIMS:
        ends = [m.end() for m in t.finditer(s, start)]
        if ends and " " in s[ends[-1]:]:
            start = ends[-1]
    return start


@lru_cache(maxsize=4096)
def name_spans(text):
    """(start, end) of every proper name in text."""
    out = []
    for m in NAME.finditer(text):
        s = m.group(0)
        if MAJOR_PARTY.search(s):
            continue
        out.append((m.start() + _trim(s), m.end()))
    return tuple(out)


def counts(m, spans):
    """True unless match m sits inside a proper name without covering all of it."""
    a, b = m.span()
    return not any(s <= a and b <= e and (a, b) != (s, e) for s, e in spans)


def matches(pattern, text):
    """Every match of pattern in text that counts as the term (rule 2). Text is already language only."""
    spans = name_spans(text)
    return [m for m in pattern.finditer(text) if counts(m, spans)]


def search(pattern, text):
    """The first counting match of pattern in text, or None."""
    spans = name_spans(text)
    return next((m for m in pattern.finditer(text) if counts(m, spans)), None)
