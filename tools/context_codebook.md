# Context Codebook

The codebook for the hand-coded check of the context rules (`context.py`, `context_check.py`). Every coder, person or agent, codes from this file alone.

## The Task

Each row is one match of a term on a candidate's campaign website: the term, the page it came from, about 200 characters before the match, the matched words, and about 200 characters after. Code one number per row.

- **intended = 1:** the matched words are the term's sense, used in the candidate's own words. The candidate (or the campaign speaking for the candidate) is using the word or phrase itself.
- **intended = 0:** any of these:
  - The matched words are part of a proper name: the title of a bill or law ("Inflation Reduction Act" for the term "inflation"), an organization, union, PAC, or interest group ("American Conservative Union" for "unions"), a caucus ("Freedom Caucus" for "freedom"), or an award ("Medal of Freedom").
  - The match sits in an endorsement or a rating: a list of endorsers, a sentence reporting that someone endorsed or rated the candidate ("Endorsed by the Sierra Club", "A+ rating from the NRA"), or any text on an endorsements page, including a quote from the endorser.
  - The words are someone else's: a news article, press quote, or statement by another person reproduced on the site, other than the candidate's own statement.
  - The match is not the term's sense at all (for example a place name, a person's name, or a site menu item that is not about the topic).

## Rules For Hard Cases

- A sentence where the candidate reports an endorsement ("I am proud to be endorsed by the AFL-CIO") is 0, even though the candidate wrote it, and so is one that also states the candidate's stance ("I have a 100% pro-choice record and have been endorsed by Planned Parenthood"). Such a sentence is an endorsement passage: its terms are counted in the all-mentions rate, not lost. The candidate's own quote inside an endorsement press release is 1.
- A paraphrase of the opponent is the candidate's own language: in "My opponent claimed the border is secure", "border" is 1. Only words inside quotation marks that the sentence attributes to the opponent are someone else's words, 0 (Carson's ruling, 2026-11-29).
- Legal boilerplate is 0: the "Paid for by" line, FEC contribution notices ("Contributions from corporations, labor unions ... are prohibited"), and text-message consent terms.
- A local party club (a county Republican club, a Democratic women's club) is an outside group, and the name of the candidate's own program ("Freedom Dividend") is a proper name: a term inside either is 0.
- A candidate's own record sentence is 1: "I passed bipartisan bills", "I voted to defund Planned Parenthood", "I fought for working families".
- A bill title the candidate cites is 0 for any term inside the title, even when the sentence is the candidate's own: in "the Inflation Reduction Act raised your costs", "inflation" is 0.
- A term that is the whole name is 1: the term "Affordable Care Act" matching "Affordable Care Act" is 1. The term "affordable" matching the "Affordable" in "Affordable Care Act" is 0.
- The Democratic and Republican parties and their own bodies are not outside groups: "the Republican Party" for the term "Republican Party" is 1, and so is a state or county party ("Texas Republican Party") or a party's caucus in a legislature ("Senate Republican Caucus Leader").
- Names of government bodies and programs are not outside groups: "Border Patrol" for "border", or "Veterans Affairs Committee" for "veterans", is 1. So is a public holiday or observance ("Veterans Day").
- A page address that names endorsements (for example `/endorsements/`) is a strong sign the row is endorsement content, but code by the text: a list of endorsers or an endorser's quote is 0, while the candidate's own issue prose that happens to sit at such an address is 1.
- A quotation of a historical figure the candidate chose to cite (a Founder, a President) is someone else's words: 0.
- A heading or menu item of the candidate's own issue pages ("Protecting Social Security", "Civil Rights & Equality") is 1.

## Output

One line per row: `id,intended,note`, where note is empty or a few words on a hard case.
