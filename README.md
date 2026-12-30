# Capafinder

A medicine factory that gets a finding from an FDA inspector has little time to write a reply, and FDA often answers that the reply is not enough. FDA explains why in public warning letters, but they are long and hard to search by problem.

Capafinder takes a finding in plain words, finds the same problem in past letters, and shows what other firms promised next to what FDA said was missing. It then lays out an outline for a corrective plan (often called a CAPA), where every line is a quote with a source or a blank for you to fill.

![The demo page](demo/screenshot.png)

## Quick start

```sh
uv run capafinder demo     # offline, writes demo/index.html
uv run capafinder find "The same tank is used for two products and cleaning was never tested."
uv run pytest
```

Without the downloaded letters, `find` searches only the 36 shortened findings in this repo, and says so.

To search all the letters, or to run the comparison again:

```sh
uv run python scripts/list_letters.py     # the list of letters
uv run python scripts/fetch_letters.py    # about 90 minutes: one letter every 30 seconds, as FDA's site asks
uv run python scripts/prepare.py          # takes the letters apart into data/findings.json
uv run python scripts/pack.py design      # compares settings on the design letters only
uv run python scripts/pack.py             # the held-out test, and the file that the demo reads
```

FDA adds and changes letters, so a new download will not give exactly the same figures.

## How it works

1. **Take the letter apart.** Rules find each numbered finding, the sections of 21 CFR 210 and 211 that it cites, what the firm promised, what FDA found missing, and what FDA asked for.
2. **Search.** Keyword search (BM25) ranks the past findings. The 15 nearest then vote on which rule the problem is about, and findings on that rule move up. Rule numbers are removed from every text first.
3. **Outline.** FDA's requests in the 12 most similar letters are grouped when at least half of their words are shared. The most common ones go under the five parts that FDA's draft guidance of March 2026 describes.

No language model is used. The outline does not write a reply and does not judge one.

## Results

Recorded on 2026-12-31 with 165 letters and 498 findings, issued from 2025-03-24 to 2026-12-18. The oldest 99 letters are the library. The next 25 were used to choose the weight of the vote. The newest 41 are the test. A match counts when both findings cite the same section.

| Search text | Method | First match, same rule | First five, same rule | Requests foreseen |
|---|---|---|---|---|
| Only the facts (111 questions) | **Capafinder** | 81% | **79%** | 41% |
| | Keyword search alone | 78% | 74% | 42% |
| | Always the five most cited rules | 20% | 13% | 16% |
| FDA's opening sentence (120 questions) | **Capafinder** | 98% | 97% | 41% |
| | Keyword search alone | 98% | 97% | 42% |
| | Always the five most cited rules | 19% | 12% | 16% |

- With only the facts, the vote adds 5.4 points to the first five matches (95% range 2.5 to 8.6).
- With the opening sentence it adds nothing clear (0.2 points, range -0.7 to 1.2). That sentence mostly repeats the words of the rule, so this is an easy test.
- The vote does not help to foresee FDA's requests. Plain keyword search is about one point better.

"Requests foreseen" is the share of what FDA asked for in the newer letter that was already in the outline, in nearly the same words. FDA reuses many of its requests, which makes this easier.

## Limits

- Warning letters show only replies that failed. This tool cannot show you a good one.
- The test questions are FDA's words. Notes from an inspector or from your own team may be harder to match, and this was not tested.
- The rules that take letters apart were corrected by reading letters from the whole period, test letters included. Only the weight of the vote was chosen on separate letters. After the test, a filter was added so that a sentence such as "We acknowledge your commitment" is not shown as a fault. It changed no figure.
- The split between "promised" and "missing" follows simple language rules, and some sentences land on the wrong side. It was read in samples, not scored.
- Known miss: in one letter of February 2026, the parser finds only the first of three findings. The outline can also contain a request from a letter about a different product, so read each source.
- Letters to pharmacies that compound drugs often list findings without discussion. Only the headings of those are used.
- Letters may have been changed or closed since. The guidance is a draft and not binding.
- This is not legal, tax or medical advice.

## Data and licence

Code: MIT, see [LICENSE](LICENSE). FDA's letters are in the public domain, but they are not copied here: the repo has only summary results and short quotes with links. See [DATA_LICENSES.md](DATA_LICENSES.md).
