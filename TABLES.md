# Tables

A reference for the result tables in `results/`. `results/` holds 42 files in all; the 20 described here are the ones the study's results rest on.

## Two Layers Of Text

Every term is counted in two layers of each site's text, under the rules in the README's "What a term counts".

- **Own language** is everything the campaign wrote except endorsement and rating passages, legal boilerplate, and proper names. It is the headline rate in every table not marked otherwise.
- **All mentions** adds the endorsement and rating passages: endorsements pages, endorser lists, and every sentence that reports an endorsement or rating, including one that also states the candidate's stance.

Why two: naming Planned Parenthood or the NRA, even in an endorsement, is still rhetoric the project studies, but endorsements come to some candidates more than others (incumbents most of all), so a comparison of groups could reflect who collects endorsements rather than how candidates write. Each comparison is therefore given in both layers, and the gap between them shows how much of a difference rests on endorsements.

The own-language layer keeps Druckman, Kifer and Parkin's (2009) practice of treating an endorsement as a whole unit. A rule that kept sentences stating a stance beside an endorsement in the own-language layer was tried after Carson coded such a sentence Yes (line 280 of his check). Of 300 matches it brought back, the two agents judged 35% the candidate's own use (`context_stays_sample.csv`, `context_stays_coded.csv`), so it was withdrawn. Carson's line 280 sentence is now an endorsement-passage use, counted in the all-mentions layer.

Five unit tests fail against these tables, on `main` as well as here, and are unrelated to them: they still expect the original 57-term list (two in `test_terms`, two in `test_inference`, one in `test_questions`), while the term list now holds 111 entries.

Each file is a CSV, a plain-text table that opens in a spreadsheet. They hold counts, shares, gaps, p-values and words per site, never a site's full text, and cover Democratic and Republican candidates only. Rows for 2026 will change until election day. Every column name is written as it appears in the file and is explained under [Column names](#column-names).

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

### term_precision.csv

Hand-coded matches used as intended, by term.

Columns: `term, sample, coded, intended, precision, wilson_low, wilson_high`

### term_shares_all_mentions.csv

The all-mentions layer of term_shares.csv: each term's share by year, office and party, counting the candidate's own language and the endorsement passages together.

Columns: `theme, term, year, office, party_group, candidates_using, candidates_analyzed, share`

### term_layers.csv

Both layers of each term by year and party, side by side, with the share of the term's users who mention it only in endorsement passages.

Columns: `theme, term, year, party_group, candidates_analyzed, using_own_language, using_all_mentions, share_own_language, share_all_mentions, endorsement_only_share_of_users`

### group_layers.csv

Every group comparison of every term in both layers: Democratic against Republican candidates, and within each party incumbents against non-incumbents, close against safe seats, and close against safe races. Each row gives both groups' shares and their difference in the own-language layer and in the all-mentions layer, and how much the endorsement passages add to the difference.

Columns: `comparison, theme, term, year, party_group, group_a, group_b, a_analyzed, b_analyzed, a_share_own_language, b_share_own_language, difference_own_language, a_share_all_mentions, b_share_all_mentions, difference_all_mentions, difference_from_endorsement_passages`

### endorsements.csv

The endorsement measure: the share of candidates whose endorsement and rating passages name each interest group, or Donald Trump (his counts only on a list entry or a line that speaks of an endorsement), plus the share with any endorsement or rating passage at all. The `theme` column reads "Endorsed or rated by" and `term` names the endorser.

Columns: `theme, term, year, office, party_group, candidates_using, candidates_analyzed, share`

### term_context_change.csv

Each term's rate before and after the context rules, by year and party, with how many candidates each rule removed.

Columns: `term, year, party_group, candidates_analyzed, using_before, using_after, share_before, share_after, change_points, removed_by_endorsement_rule, removed_by_name_rule`

### context_validation.csv

The hand-coded check of the context rules (round 2), by term: how many kept matches were the term's sense, and how many removed matches were wrongly removed, each with a 95% Wilson interval; then agreement between coders.

Columns: `term, kept_coded, kept_intended, kept_precision, kept_low, kept_high, removed_coded, removed_intended, false_exclusion, removed_low, removed_high`, then `coder_a, coder_b, lines, rows_both_coded, agreement, krippendorff_alpha`

### incumbency_coverage.csv

Analyzed candidates by year and party, with how many are incumbents and how many have each measure of how close the seat was.

Columns: `year, party_group, analyzed, incumbents, non_incumbents, challengers, with_seat_presidential, close_seat, safe_seat_own_party, safe_seat_other_party, with_race_result, close_race`

### incumbency_terms.csv

Each term's use by incumbents against non-incumbents, and in close against safe seats and races, within each party and year, with intervals and adjusted p-values.

Columns: `list, family, status, theme, term, hidden_on_site, year, party_group, comparison, group_a, a_using, a_analyzed, a_share, group_b, b_using, b_analyzed, b_share, difference_a_minus_b, difference_low, difference_high, fisher_p, q_benjamini_hochberg, q_benjamini_yekutieli`

### incumbency_hypotheses.csv

Each test of hypotheses H4, H5 and H6 of the analysis plan, with its result.

Columns: `hypothesis, part, years, status, test, group_a, a_n, a_using, a_mean, group_b, b_n, b_using, b_mean, statistic_a_minus_b, p, predicted_sign, direction_as_predicted, supported_at_0.05`

## Column names

The column names a reader meets in the files, in plain words, in the order the files first use them. A name is kept as written because it is what the reader looks for in the file.

### theme, term

The theme a term belongs to, one of five, and the term itself, as the study's code spells it, which can differ in capitals and quotation marks from how this site shows it.

### year, office, party_group

The election year; House, Senate, or All offices together; and Democratic or Republican.

### candidates_using, candidates_analyzed

How many analyzed candidates used the term and how many were analyzed. The share is the first divided by the second.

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

Here q is an adjusted p-value: the p-value of a gap after the Benjamini-Hochberg Adjustment for testing many terms, to three significant figures. It is the one this site prints. The site rounds the unrounded value, so it can differ by one in the last place from the file's value rounded again.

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

In term_shares_windows.csv, all means every candidate analyzed in that window and common means only the candidates analyzed under all three windows. In term_precision.csv, v1 is the original pattern and v2 the revised pattern.

### candidates

In coverage.csv, the candidates on the ballot. In selection.csv, the candidates in the group.

### website_known, any_text, min_words_met, excluded

In coverage.csv, the candidates with a known website, with any saved text, with at least 100 words, and removed as not campaign content.

### group

In selection.csv, analyzed or not analyzed.

### incumbent_share, won_share

The share of the group who held the seat before the election, and the share of those with a result who won.

### with_results

The candidates in the group with a result for the election. 2026 has none.

### mean_vote_share

The group's average share of all votes cast in the race, as a fraction of 1.

### close_race_share, close_seat_share

The share of races, or of seats by their presidential vote, that were close: the Democratic share of the two-party vote was 45% to under 55%.

### mean_two_party_margin_from_even

The average distance of the Democratic share of the two-party vote from 50%, as a fraction of 1; the seat version uses the presidential vote.

### with_seat_presidential

The candidates in the group whose seat has a presidential vote.

### words_median, words_mean

The median and the mean number of words on an analyzed site. Where the count of sites is even, words_median is the higher of the two middle counts, so it can be a few words above the midpoint of those two counts.

### words_p25, words_p75

The words on the site at the 25th and 75th percentile: a quarter of analyzed sites are shorter than the first and a quarter longer than the second.

### kind, rank

Word or phrase, and the place in that year's list for the party in favors, ranked by welch_t.

### welch_t

The Welch's T Statistic, comparing the parties' average use of a term or phrase across candidates. Positive favors Democratic candidates, negative Republican, and a larger size is a stronger split.

### dem_mean_per_10k

The average number of times a term or phrase appears per 10,000 words or phrases of the same length on a Democratic candidate's site; rep_mean_per_10k is the same for Republican candidates.

### coded, intended, precision

The matches coded by hand, how many were used as intended, and the second divided by the first.

### using_before, using_after, share_before, share_after, change_points

Candidates whose text matches the term before the context rules and after them, those as shares of the analyzed candidates, and the change in percentage points.

### removed_by_endorsement_rule, removed_by_name_rule

Candidates who no longer use the term after the rules, by the rule that removed them. A candidate whose matches the endorsement rule removed counts there even when other matches sat inside names.

### kept_precision, false_exclusion

The share of kept matches coded as the term's intended sense in the candidate's own words, and the share of removed matches coded that way (removed in error). Each comes from the main coder, with its 95% Wilson interval in the `_low` and `_high` columns.

### coder_a, coder_b, lines, agreement, krippendorff_alpha

Two coders, which lines both coded (`all` for the two agents; `hard` for each agent against Carson), the share they coded the same, and Krippendorff's alpha for two coders, where 1 is perfect agreement and 0.80 is the usual floor for relying on the coding. Carson decided only hard cases: matches where the agents disagreed or one was unsure, less those whose answer is plain from the text (`results/context_carson_lines.csv`). His agreement with the agents describes those calls, not the sample as a whole. No random sample was hand-coded by a person, so the precision and false-exclusion rates rest on the two agents.

### using_own_language, using_all_mentions, endorsement_only_share_of_users

Candidates using the term in their own language, and mentioning it at all (own language or endorsement passages); and of the candidates who mention it at all, the share who mention it only in endorsement passages.

### difference_own_language, difference_all_mentions, difference_from_endorsement_passages

Group a's share minus group b's in each layer, and the all-mentions difference minus the own-language difference. A large value means the gap between the groups rests on endorsement passages more than on how the candidates write.

### challengers

Non-incumbents running in a race where an incumbent also runs. The rest of the non-incumbents ran for open seats.

### close_seat, safe_seat_own_party, safe_seat_other_party

A seat is close when the Democratic share of the two-party presidential vote in it is from 45 to under 55 percent. Otherwise it is safe, either for the candidate's own party or for the other party.

### with_race_result, close_race

Candidates whose race has a two-party result (uncalled and uncontested races have none), and how many of those races fell from 45 to under 55 percent Democratic.

### list, hidden_on_site

The term list a row belongs to: the 57 terms fixed in the analysis plan, or the current list the site uses. hidden_on_site is 1 for a term the site does not show.

### status

Confirmatory for a test the analysis plan fixed with its direction before the result was seen, and exploratory for every other test.

### comparison, group_a, group_b

What is compared, and the two groups: incumbents against non-incumbents, close against safe seats (by the presidential vote), or close against safe races (by the race's own result).

### a_using, a_analyzed, a_share, b_using, b_analyzed, b_share

For each group, how many candidates used the term, how many were analyzed, and the share.

### difference_a_minus_b, difference_low, difference_high

Group a's share minus group b's, with its 95% Newcombe Interval.

### hypothesis, part, years, test

The hypothesis of the analysis plan, which part of it a row tests, the years pooled in the test, and the test used.

### a_n, a_mean, b_n, b_mean, statistic_a_minus_b

For each group, its number of candidates and its mean: the share using the term for a Fisher test, and the mean number of terms used for a permutation test. The statistic is the share difference for a Fisher test, and for a permutation test the difference in means within each site-length tercile, averaged with equal weights across the three terciles.

### p, predicted_sign, direction_as_predicted, supported_at_0.05

The two-sided p-value, the sign the plan predicts for the statistic, whether the observed sign matches it, and whether it matches with p below 0.05.
