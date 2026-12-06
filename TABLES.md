# Tables

A reference for the files in `results/`. The list below gives all 25 files, one line each. The 14 described under [Files](#files) are the ones the study's results rest on.

Every file but two is a CSV, a plain-text table that opens in a spreadsheet; `corpus_stats.json` and `examples.json` are JSON. They hold counts, shares, gaps, p-values, words per site and short excerpts, never a site's full text. Many files also hold rows for independent and third-party candidates, who are outside the study; the site's downloads under `/files/` remove those rows. Results for 2026 are unofficial counts. Every column name is written as it appears in the file and is explained under [Column names](#column-names).

## All Files

| File | What it holds | Written by |
| --- | --- | --- |
| `corpus_stats.json` | Candidate-years at each step, analyzed sites by text source, panel size and median words. | `tools/analyze.py` |
| `coverage.csv` | Candidates at each step from the ballot to analyzed, by year, office and party. | `tools/analyze.py` |
| `coverage_windows.csv` | Candidate-years on the ballot and analyzed, by collection window, year and party. | `tools/windows.py` |
| `distinctive_terms.csv` | Words and phrases that most separate the parties, by year. | `tools/analyze.py` |
| `examples.json` | Example uses of each term on candidates' sites, with the text around each. | `tools/analyze.py` |
| `excluded_sites.csv` | Sites screened out as not campaign content, with the reason. | `tools/analyze.py` |
| `hand_check.csv` | Every use the author checked by hand, with his answer. | drawn by `tools/sample.py`, answered by hand |
| `language_check.csv` | Paragraphs and words by the Spanish paragraph rule, the langid.py label and length. | `tools/check_language.py` |
| `language_check_disagreements.csv` | Up to 40 random paragraphs each way where the rule and langid.py disagree, for reading. | `tools/check_language.py` |
| `list_crosscheck.csv` | The Ballotpedia candidate lists checked against the FEC general-election lists, 2020 to 2024. | `tools/match_fec.py` |
| `marked_wordings.csv` | The 73 wordings the author marked as missing from the list of terms, and where each ended. | `tools/marked_wordings.py`, from the test of each wording |
| `selection.csv` | Incumbency, results and closeness of analyzed and not analyzed candidates. | `tools/analyze.py` |
| `site_length.csv` | Words per analyzed site by year and party. | `tools/analyze.py` |
| `term_bounds.csv` | Each share with the range it could take if every candidate without an analyzed site were included. | `tools/inference.py` |
| `term_changes.csv` | Change in each party's share of each term between consecutive elections, with its test. | `tools/questions.py` |
| `term_classes.csv` | Class of each term by whether its gap is consistent and whether it moved, 2020 to 2024. | `tools/questions.py` |
| `term_gaps.csv` | Gap between the parties for each term and year, with intervals and adjusted p-values. | `tools/inference.py` |
| `term_names.csv` | Each use of a term that is part of the name of a law or a group. | `tools/tags.py` |
| `term_shares.csv` | Share of each term by year, office and party, with the counts. | `tools/analyze.py` |
| `term_shares_2026_live.csv` | 2026 term shares recomputed from the live crawl of every 2026 site with a known address, as a check. | `tools/analyze.py` |
| `term_shares_added.csv` | Shares for the added abortion wordings. | `tools/analyze.py` |
| `term_shares_min_words.csv` | Term shares when a site needs at least 50, 100 or 200 words. | `tools/analyze.py` |
| `term_shares_panel.csv` | Shares for candidates analyzed in two or more years. | `tools/analyze.py` |
| `term_shares_windows.csv` | Shares under the three collection windows, for all candidates analyzed in each and for those analyzed in all three. | `tools/windows.py` |
| `tone_scores.csv` | Sentiment, tone and threat scores of each analyzed site by standard dictionary methods. | `tools/tone.py` |

## Files

### term_shares.csv

Share of each term by year, office and party, with the counts.

Columns: `theme, term, year, office, party_group, candidates_using, candidates_analyzed, share`

### term_gaps.csv

Gap between the parties for each term and year, with intervals and adjusted p-values.

Columns: `theme, term, year, dem_using, dem_analyzed, rep_using, rep_analyzed, dem_share, dem_low, dem_high, rep_share, rep_low, rep_high, gap_dem_minus_rep, gap_low, gap_high, fisher_p, q_benjamini_hochberg, q_benjamini_yekutieli, family`

### term_classes.csv

Class of each term by whether its gap is consistent and whether it moved, 2020 to 2024.

Columns: `theme, term, class, favors, gap_2020, gap_2022, gap_2024, gap_q_2020, gap_q_2022, gap_q_2024, significant_changes`

### term_changes.csv

Change in each party's share of each term between consecutive elections, with Fisher's exact test. The changes from 2020 to 2022 and from 2022 to 2024 are adjusted together, and those from 2024 to 2026 separately, as the 2026 party gaps are.

Columns: `term, party, year_from, year_to, share_from, share_to, change, fisher_p, q_benjamini_hochberg`

### hand_check.csv

Every use the author checked by hand, drawn by `tools/sample.py`. Round 1 is 2 uses of each term; rounds 2 and 3 are the extra uses for terms with a use not marked right, and the retest of a narrowed term. `answer` is what the author marked (right, wrong, or not_sure, which the author used for uses inside the name of a group and for website text that is not campaign content). `counted_as` applies the rule: a use inside a name is right, the rest of not_sure is wrong.

Columns: `round, term, party_group, year, cand_key, start, match, answer, counted_as, note`

### term_bounds.csv

Each share with its Possible Range among candidates with a known website and among all on the ballot.

Columns: `theme, term, year, party_group, using, analyzed, with_known_website, on_ballot, share_of_analyzed, low_among_known_website, high_among_known_website, low_among_ballot, high_among_ballot`

### term_shares_panel.csv

Shares for candidates analyzed in two or more years.

Columns: `theme, term, year, office, party_group, candidates_using, candidates_analyzed, share`

### term_shares_windows.csv

Shares from copies saved in the election year, the last 120 days and the last 60 days, for all candidates analyzed in each and for those analyzed in all three.

Columns: `window, sample, theme, term, year, office, party_group, candidates_using, candidates_analyzed, share`

### coverage.csv

Candidates at each step from the ballot to analyzed, by year, office and party.

Columns: `year, office, party_group, candidates, website_known, any_text, min_words_met, excluded, analyzed`

### selection.csv

Incumbency, results and closeness of analyzed and not analyzed candidates.

Columns: `year, party_group, group, candidates, incumbent_share, with_results, won_share, mean_vote_share, close_race_share, mean_two_party_margin_from_even, with_seat_presidential, close_seat_share, mean_seat_presidential_margin_from_even`

### site_length.csv

Words per analyzed site by year and party.

Columns: `year, party_group, analyzed, words_p25, words_median, words_p75, words_mean`

### distinctive_terms.csv

Words and phrases that most separate the parties, by year.

Columns: `year, kind, favors, rank, term, welch_t, dem_mean_per_10k, rep_mean_per_10k, dem_candidates_using, rep_candidates_using, dem_analyzed, rep_analyzed`

### term_names.csv

Each use of a term that is part of the name of a law or a group. These uses count like any other, and the tag changes no count. The tags come from the names and word patterns in `tools/names.toml`, and no person has checked them.

Columns: `term, year, party_group, cand_key, start, kind, name, decided_by, before, match, after`

`kind` is `law` for a law, bill, proposed amendment or treaty, and `group` for an organization outside government, including a party's committees, clubs and caucuses. `name` is the whole name, with the different spellings of one name listed under one of them. `decided_by` is the listed name (`name:`) or the word pattern (`ends in:`, `starts with:`) that found it. `start` places the use in the candidate-year's analyzed text. `before` and `after` are the 40 characters on each side of it.

### marked_wordings.csv

The 73 wordings the author marked in 24 website excerpts as missing from the list of terms, and where each one ended. One written rule decided each, without party or year. An AI tool read the random uses, and no person has checked its reading.

Columns: `wording, outcome, term, wording_candidates, tested, tested_candidates, uses_read, uses_right, reason`

`outcome` is `already counted` by a listed term, `joined a term`, `new term`, or `not added`, and `term` is the term that counts the wording now. `wording_candidates` is how many of the 2,883 analyzed candidates use the wording itself, wherever it appears, so it can be larger than the count for the term, which skips set phrases with another meaning. It is also larger for debt, whose narrower wording became the term. `tested` is the wording, with its other forms, that was tested last, which is narrower than the marked one when that was too broad, and `tested_candidates` is how many candidates use it. `uses_read` and `uses_right` are the random uses that were read, at most one from each website, and those with the stated political meaning. A new term needs at least 100 candidates and 27 of 30 uses right.

## Column Names

The column names a reader meets in the files, in plain words, in the order the files first use them. A name is kept as written because it is what the reader looks for in the file.

### theme, term

The theme a term belongs to, one of seven, and the term itself, as the study's code spells it, which can differ in capitals and quotation marks from how this site shows it.

### year, office, party_group

The election year; House, Senate, or All offices together; and Democratic or Republican (Independent and Third party, in the files that hold them, are outside the study).

### candidates_using, candidates_analyzed

How many analyzed candidates used the term and how many were analyzed. A candidate uses a term when the site has at least one of its words outside the term's skipped phrases, both listed in `tools/terms.toml`. A use inside the name of a law or group counts. The share is the first divided by the second.

### share

The candidates using a term divided by the candidates analyzed, as a fraction of 1, so 0.25 is 25%.

### dem_ and rep_

A prefix for Democratic and Republican candidates: dem_using is how many analyzed Democratic candidates used the term.

### _low and _high

The lower and upper ends of a 95% Interval, as fractions of 1: a Wilson Interval for a share and a Newcombe Interval for a gap.

### gap_dem_minus_rep

The Democratic share minus the Republican share, as a fraction of 1, so 0.05 is Democratic higher by 5 points.

### fisher_p

The p-value of the Fisher Exact Test of a gap, before any adjustment for testing many terms.

### q_benjamini_hochberg

Here q is an adjusted p-value: the p-value of a gap after the Benjamini-Hochberg Adjustment for testing many terms, to three significant figures.

### q_benjamini_yekutieli

The same q after the more cautious Benjamini-Yekutieli Adjustment, which allows for terms that are related, so it is larger.

### family

The tests adjusted together: 2020-2024 for the three earlier years, and 2026 alone.

### class

Whether a term's gap points the same way with an adjusted p-value under 0.05 in 2020, 2022 and 2024 (split or not consistently split), and whether either party's share changed between elections by the same test (moving) or did not (still).

### favors

The party with the higher share, given only for terms that are split.

### gap_2020, gap_q_2020

A year's gap, as a fraction of 1, and its q, the adjusted p-value; gap_2022, gap_q_2022, gap_2024 and gap_q_2024 are the same for the later years.

### significant_changes

The changes within one party between consecutive elections that have an adjusted p-value under 0.05.

### using, analyzed

In term_bounds.csv, the candidates using the term and the candidates analyzed; share_of_analyzed is their ratio.

### with_known_website, on_ballot

In term_bounds.csv, the candidates with a known website and all candidates on the ballot.

### low_among_known_website, high_among_known_website, low_among_ballot, high_among_ballot

The Possible Range of the share for each of those two groups: its lowest value if no candidate who was not analyzed used the term, and its highest if every one did.

### window

The span of saved copies used: year for the election year, 120 for the last 120 days and 60 for the last 60 days before election day.

### sample

In term_shares_windows.csv, all means every candidate analyzed in that window and common means only the candidates analyzed under all three windows.

### candidates

In coverage.csv, the candidates on the ballot. In selection.csv, the candidates in the group.

### website_known, any_text, min_words_met, excluded

In coverage.csv, the candidates with a known website, with any saved text, with at least 100 words, and removed as not campaign content. A site of at least 100 words is removed for one of these reasons, applied to every site by the same code (`screen` in `tools/analyze.py`):

- It is spam, filler text or a text in another language, or fewer than 100 words remain without those paragraphs.
- It is a hosting error or a parked domain.
- It has neither the candidate's name nor any campaign or political word.
- It has no sentence of its own, only notices and menus. A sentence is a paragraph of at least eight words. A notice is one about privacy, cookies, consent to messages, the reader's browser or signing up, or the sample page of a new WordPress site.

Three more sites were removed by hand, because each held only page titles made by a site builder. One site that the screen flagged was kept by hand, because its posts on issues are by the candidate (`REVIEWED_CAMPAIGN` and `REVIEWED_NOT_CAMPAIGN` in `tools/analyze.py`).

### group

In selection.csv, analyzed or not analyzed.

### incumbent_share, won_share

The share of the group who held the seat before the election, and the share of those with a result who won.

### with_results

The candidates in the group with a result for the election. A 2026 race that is not called yet has votes and no winner.

### mean_vote_share

The group's average share of all votes cast in the race, as a fraction of 1.

### close_race_share, close_seat_share

The share of races, or of seats by their presidential vote, that were close: the Democratic share of the two-party vote was 45% to under 55%.

### mean_two_party_margin_from_even

The average distance of the Democratic share of the two-party vote from 50%, as a fraction of 1; the seat version uses the presidential vote.

### with_seat_presidential

The candidates in the group whose seat has a presidential vote.

### words_median, words_mean

The median and the mean number of words on an analyzed site.

### words_p25, words_p75

The words on the site at the 25th and 75th percentile: a quarter of analyzed sites are shorter than the first and a quarter longer than the second.

### kind, rank

Word or phrase, and the place in that year's list for the party in favors, ranked by welch_t.

### welch_t

The Welch's T Statistic, comparing the parties' average use of a term or phrase across candidates. Positive favors Democratic candidates, negative Republican, and a larger size is a stronger split.

### dem_mean_per_10k

The average number of times a term or phrase appears per 10,000 words or phrases of the same length on a Democratic candidate's site; rep_mean_per_10k is the same for Republican candidates.
