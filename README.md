# Campaign website language

https://carson-frost.github.io/campaign-website-language/

Which words and phrases U.S. House and Senate general-election candidates used on their campaign
websites in 2020, 2022, 2024 and 2026, compared between Democratic and Republican candidates.

The measure is term usage: the share of a party's candidates whose site used a term at least once.
The unit is the candidate-year. The candidate list is every candidate on a November general-election
ballot, House and Senate, excluding write-ins, from Ballotpedia. Independent and third-party
candidates are outside the study. Site text comes from Common Crawl for every year, with a few
analyzed sites from the Wayback Machine, collected between January 1 of each election year and
election day.

The project is three things:

| | |
| --- | --- |
| `tools/` | The code that collected and cleaned the data, plus its tests. |
| `results/` | The tracked result tables the project produced. |
| `site/` | frontend interface showing the charts |

## The documents

| | |
| --- | --- |
| [TABLES.md](TABLES.md) | What each result table in `results/` holds, and what every column name means. |
| [RELATED-WORK.md](RELATED-WORK.md) | The five studies closest to this one, how this one differs, and the full reference list. |

## The site

From the project root:

```text
artifacts/.venv/Scripts/python site/build_data.py
python site/serve.py --detach
```

That serves http://127.0.0.1:8765/. `build_data.py` reads only the tracked `results/` tables and the
project's own code, and writes the data the pages read into the ignored `artifacts/site-data/`, so a
result never exists in two places. `serve.py --detach` runs in the background and prints the address;
it also offers the `results/` tables as downloads under `/files/`, with independent and third-party
rows removed.

## The data

Of 3,712 Democratic and Republican general-election candidate-years, 3,616 have a usable campaign
website, 2,810 yielded some saved text, and 2,737 yielded at least 100 words of campaign text from the
election year. 19 were excluded as not campaign content, leaving **2,718 analyzed**. The 806
candidate-years with a website and no saved text are the largest gap: no archive saved a usable copy
inside the window.

Coverage of analyzed candidates, as a share of those on the ballot:

| Year | Democratic | Republican |
| --- | --- | --- |
| 2020 | 370 of 482 (77%) | 353 of 462 (76%) |
| 2022 | 317 of 454 (70%) | 322 of 462 (70%) |
| 2024 | 316 of 453 (70%) | 335 of 458 (73%) |
| 2026 | 384 of 476 (81%) | 321 of 465 (69%) |

2026 runs from crawls of January 1 to October 18, 2026, the latest Common Crawl release inside the
window as of November 17, 2026.

## What a term counts

A term's headline rate counts only the candidate's own language. Rules in `tools/context.py` apply to
every term, replacing the hand-written exclusions single patterns once carried:

1. **Endorsements and ratings are their own layer.** Every paragraph of an endorsements page, a list
   of endorsers under an "Endorsed By" heading, and any sentence that reports an endorsement or a
   group's rating of the candidate (even one that also states the candidate's stance) form the
   endorsement layer. The headline rate leaves it out; a second rate, all mentions, counts both layers
   (`results/term_shares_all_mentions.csv`, `results/term_layers.csv`), so a term named mostly in
   endorsements is measured, not lost. Every group comparison (party, incumbency, close seat, close
   race) is reported in both layers with the gap between them (`results/group_layers.csv`): a
   difference between groups that rests on endorsements, which incumbents collect more of, shows as a
   large gap. The endorsement measure (`results/endorsements.csv`) gives the share of candidates whose
   endorsement and rating passages name each interest group, and Donald Trump. On the site every term
   card says what share of the candidates who mention it do so only in endorsement passages, a switch
   redraws the cards counting all mentions, and each interest group's card shows "Endorsed Or Rated By"
   and "Named In Their Own Text".
1. **Legal boilerplate leaves every count**: the "Paid for by" line, FEC contribution notices ("labor
   unions ... are prohibited"), and text-message consent terms.
2. **A term does not count inside a proper name**: a bill or law title ("inflation" in "Inflation
   Reduction Act"), an outside organization, union or PAC ("unions" in "American Conservative Union"),
   a caucus, or an award. A match that is the whole name still counts, so "Affordable Care Act" counts
   the law. The two major parties and their own bodies, government bodies, and public holidays are
   not outside groups.

A candidate's own record sentences stay language: "I passed bipartisan bills" counts for "bipartisan".
So does a paraphrase of the opponent ("my opponent claimed the border is secure"); only words in
quotation marks attributed to the opponent are someone else's.
This follows Druckman, Kifer and Parkin (2009), who coded endorsements on congressional campaign sites
as their own variable, and the practice of keeping proper nouns out of dictionary counts (the
Lexicoder dictionary; Gentzkow and Shapiro 2010).

`context_check.py change` writes each term's rate before and after the rules
(`results/term_context_change.csv`) and a validation sample: for every term the rules move by at least
2 percentage points in either party (27 terms), up to 50 matches the rules removed and 50 they kept.
Coders decide each match from `tools/context_codebook.md` without seeing what the rules did. One
Claude Opus agent coded every match and a Claude Sonnet agent a random 20 percent. A first round
(`results/context_*_round1.csv`) found rule errors, such as "Public Safety and Law Enforcement" read as
a law title, which were fixed; the reported check is a fresh second round. In it the two agents agree
on 97.4% of 540 shared matches (Krippendorff's alpha 0.947); 5.6% of 1,350 removed matches were the
candidate's own use of the term (most of them candidate prose inside an endorsement announcement);
and 90.7% of 1,350 kept matches are the term's intended sense, the rest mostly a pattern's other
meanings (such as "Union County"). No random sample was hand-coded by a person, so these rates rest on
the two agents. Carson decided the hard cases only (matches the agents disagreed or were unsure on,
less those plain from the text), and the agents' agreement with him is reported for those alone.
`context_check.py score` writes `results/context_validation.csv`.

## How the data was collected

Tools run from `tools/` with the project virtual environment (`artifacts/.venv/Scripts/python`;
packages in `requirements.txt`). Every network fetch is cached under `artifacts/cache/`, so reruns are
cheap and every collector resumes where it stopped. `artifacts/` is not in Git. Run in this order.

| Step | Tool |
| --- | --- |
| Candidate lists from Ballotpedia | `universe.py 2020 2022 2024`, `universe.py 2026` |
| FEC candidate IDs, and the FEC list as a cross-check | `match_fec.py`, `fec_universe.py` |
| Campaign websites from FEC Form 1 | `fec_websites.py` |
| Ballotpedia pages: website link, quoted text, survey answers | `bp_profiles.py [lists]` |
| Merge into the collection list | `build_input.py` |
| Site text from Common Crawl, and its two comparison windows | `cc.py 2020 2022 2024 2026`, `cc.py --window 120 ...`, `cc.py --window year ...` |
| Site text from the Wayback Machine, or live 2026 sites | `sites.py archived`, `sites.py live` |
| Election results and presidential vote by seat | `vote_results.py`, `seat_pres.py` |
| Washington voter-guide statements | `wa_statements.py` |
| Screening, term shares, distinctive phrases, examples, checks | `analyze.py` |
| Match precision from the hand-coded sample | `precision.py` |
| Spanish paragraph rule checked against langid.py | `check_language.py` |
| Intervals, gap tests, adjusted p-values and bounds | `inference.py` |
| Stable and changing words | `questions.py` |
| Incumbency and closeness of the seat | `incumbency.py` |
| Shares under the three collection windows | `windows.py` |

Page text extraction is serial, because trafilatura shares one parser across threads, and repeated
full runs give byte-identical page text and results (SHA-256).

The page text can be rebuilt without the network, because `pages_*.jsonl` store only extracted text
while the raw inputs stay cached. Move the old `pages_*.jsonl` aside, then run `cc.py 2020 2022 2024
2026`, `sites.py archived` and `sites.py live` with `OFFLINE=1` set: a cache miss then raises instead
of fetching. A full rebuild *from the network* will not reproduce the tracked `results/`, because live
sites and Ballotpedia change.

## Tests

From `tools/`:

```text
python -m unittest test_terms test_pipeline test_inference test_questions test_incumbency test_context
```

`test_terms` checks the 57 patterns against every hand-coded match. `test_pipeline` checks party
grouping, website handling, page choice, screening and exclusion rules, and share counting.
`test_inference` checks intervals, the exact test, adjusted p-values and bounds against published or
hand-worked values. `test_incumbency` checks seat classes, site-length terciles, the stratified
difference, the permutation test and the per-term test on made-up candidates. `test_context` checks the
endorsement and proper-name rules on made-up sentences, including each error the first validation round
found. None needs collected data.

The term list is `tools/terms.py`. It was fixed before any results were examined, and six patterns
were narrowed after the precision check.

## Limitations

Findings are exploratory: they were chosen after looking at all 57 terms, so the site labels them so.
Coverage is 66% to 77% of the ballot depending on year and party, and the missing candidate-years are
not missing at random, since smaller campaigns are archived less. One text source means one source's
crawl schedule.

