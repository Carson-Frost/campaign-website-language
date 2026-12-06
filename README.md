# Campaign website language

https://carson-frost.github.io/campaign-website-language/

Which words and phrases U.S. House and Senate general-election candidates used on their campaign
websites in 2020, 2022, 2024 and 2026, compared between Democratic and Republican candidates.

The measure is term usage: the share of a party's candidates whose site used a term at least once.
The unit is the candidate-year. The candidate list is every candidate on a November general-election
ballot, House and Senate, excluding write-ins, from Ballotpedia. Independent and third-party
candidates are outside the study. Site text comes from Common Crawl captures saved between January 1
of each election year and election day. Two analyzed sites also have text from Wayback
Machine captures saved in the 60 days before election day.

The site's [Method tab](https://carson-frost.github.io/campaign-website-language/#/method) explains how
terms are counted, checked and chosen.

## How a term is counted

[`tools/terms.toml`](tools/terms.toml) is the whole rule. For each of the 175 terms (the site
shows 173 of them) it gives a one-line meaning, the words that count, and the set phrases that do not, because
the same word means something else in them.

Every use gets one of three outcomes (`tools/tags.py`): excluded, when it is inside a skipped phrase; tagged,
when it is part of a longer name of a law or a group; or ordinary use. Excluded uses do not count, and tagged
and ordinary uses do. A site uses a term when at least one use counts. [`tools/names.toml`](tools/names.toml)
holds the names. `results/term_names.csv` lists every tagged use with its name and what decided it.

The tags were checked by an AI tool, not by a person. It read 560 random uses without seeing how each was tagged. By its
reading, 97% of the tags were right (95% interval 94% to 99%), and 93% of the uses in names of laws and groups had
been tagged (86% to 99%). A few missing names were added after that reading. The reading covered the names of
111 terms, 110 of them still on the list. It came before the other 65 terms (the 46 added last and the 19 added to fill gaps), so it does not cover their names.

The author checked by hand how often a use counted by this rule has the intended meaning. `tools/sample.py` drew
the uses: 2 random sites for each term, and one random use from each. Of the 346 uses first drawn, 343 (99.1%) had the
intended meaning, counting a use inside the name of a group as the rule above does. Two of the three wrong uses
were website text that is not campaign content: a privacy policy and an accessibility menu. "Extreme /
extremist" had 10 of 12 uses right, so it was narrowed to "extremist / extremism", which then had 2 of 2 right.
`results/hand_check.csv` lists every use read, its answer, and how it was counted.

## How the terms were chosen

The list began with 57 terms. Abortion wordings, common phrases, other issues, and endorsing groups were added
next. To find what the list still missed, an AI tool read excerpts from a random sample of 96 websites, and the
author read 24 of those excerpts. Missing subjects were added by a written rule that does not use party or year,
one term left out by mistake was restored, and no term was dropped at that step.

In his 24 excerpts the author marked 73 wordings that he thought the list missed. Each was tested by one written
rule that does not use party or year, given on the Method tab. Four wordings were already counted, four joined
a term, 52 became 46 new terms, and 13 were left out. An AI tool read the random uses the rule tests without
seeing party or year, and no person has checked its reading.
`results/marked_wordings.csv` gives the outcome of every wording with its numbers.

Early results had been seen when the terms after the first 57 were added. The words and skipped phrases of all 175
terms were revised after results were seen, last on December 6, 2026. Susan B. Anthony List was removed on
December 5, 2026.
`list` in `tools/terms.toml` says which step each term came from.

## What is here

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

That serves http://127.0.0.1:8765/. `build_data.py` counts the terms in the collected data in
`artifacts/data/`, with the same code as the `results/` tables, and writes the data the pages read
into `site/data/`, including the words, names and excluded phrases behind each term's count in `counted/`.
`serve.py --detach` runs in the background and prints the address; it also offers the `results/` tables as
downloads under `/files/`, with independent and third-party rows removed.

## The data

Of 3,734 Democratic and Republican general-election candidate-years, 3,639 have a usable campaign
website, 2,967 yielded some saved text, and 2,897 yielded at least 100 words of campaign text from the
election year. 14 were excluded as not campaign content, leaving **2,883 analyzed**. The 672
candidate-years with a website and no saved text are the largest gap: no readable
copy of the website was found inside the window.

Coverage of analyzed candidates, as a share of those on the ballot:

| Year | Democratic | Republican |
| --- | --- | --- |
| 2020 | 381 of 484 (79%) | 366 of 462 (79%) |
| 2022 | 335 of 458 (73%) | 341 of 466 (73%) |
| 2024 | 339 of 456 (74%) | 352 of 460 (77%) |
| 2026 | 412 of 480 (86%) | 357 of 468 (76%) |

2026 runs from crawls of January 1 to October 18, 2026, the latest Common Crawl release inside the
window as of November 17, 2026.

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
| The address on Ballotpedia, where the FEC one has no usable text | `choose_address.py`, then the three `cc.py` commands again, until it has nothing to collect |
| Site text from the Wayback Machine, or live 2026 sites | `sites.py archived`, `sites.py live` |
| Election results and presidential vote by seat | `vote_results.py`, `seat_pres.py` |
| Washington voter-guide statements | `wa_statements.py` |
| Screening, term shares, distinctive phrases, examples, checks | `analyze.py` |
| Uses that are part of the name of a law or group | `tags.py` |
| Skipped phrases that too few candidates use | `phrases.py` |
| Candidates for each wording the author marked, in `results/marked_wordings.csv` | `marked_wordings.py` |
| Random uses for a person to check, and the results in `results/hand_check.csv` | `sample.py` |
| Spanish paragraph rule checked against langid.py | `check_language.py` |
| Intervals, gap tests, adjusted p-values and bounds | `inference.py` |
| Stable and changing words | `questions.py` |
| Shares under the three collection windows | `windows.py` |

If the campaign address in a candidate's FEC filings has no usable text from the election year, the address
on Ballotpedia is used. Usable text is at least 100 words of campaign text. The same rule applies to every
candidate and year, and the text of both addresses comes from the same crawls and dates.

`tools/corrections.csv` holds the facts the sources get wrong in a way no rule can find, each with the
source of the right value. `match_fec.py` and `build_input.py` apply it, and `build_input.py` stops when two
people share an FEC number.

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
python -m unittest test_terms test_phrases test_tags test_sample test_candidates test_pipeline test_inference test_questions test_readme test_method
```

`test_terms` checks the term file, how its phrases are read, what a few terms count and skip, and
`test_phrases` the count of candidates behind a phrase. `test_tags` checks the outcome each use gets
and how names are found, and `test_sample` how the uses to check are drawn. `test_candidates` checks how
candidates get their FEC numbers, seats, results and websites. `test_pipeline` checks party grouping, website
handling, page choice, screening and exclusion rules, share counting, and the words, names and phrases the site
lists for a term. `test_inference` checks intervals, the exact
test, adjusted p-values and bounds against published or hand-worked values. None of those needs
collected data. `test_readme` checks every coverage number in this README against `results/coverage.csv`.
`test_method` fails until the results of the check by a person are filled in on the site's Method tab and this
README no longer says that nobody has checked. The deploy workflow runs it, so the site cannot go live before.

## Limitations

Findings are exploratory: they were chosen after looking at all the terms.
Coverage is 73% to 86% of the ballot depending on year and party, and the missing candidate-years are
not missing at random, since candidates who were not analyzed were less often incumbents and less often
won. Nearly all text comes from one source, and so follows that source's crawl schedule.

