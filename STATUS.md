# Status: done

- **Tests, from a clean copy:** `19 passed in 0.56s`
- **Demo:** `uv run capafinder demo` (under 1 second, offline, same page from a clean copy)
- Run on 2026-12-31.

| Criterion | Evidence |
|---|---|
| 1. Letters taken apart | `test_letter_is_taken_apart` and four more parser tests; 498 findings from 165 of 170 real letters |
| 2. No rule numbers in the search | `test_rule_numbers_are_removed`, `test_questions_hold_no_rule_numbers` |
| 3. Similar findings with links | search tests; 6 examples in the demo |
| 4. Outline from quotes or blanks | plan tests; five parts from the draft guidance |
| 5. Baselines | 41 newer letters, only the facts: 79% of the first five matches cite the same rule, 74% with keyword search, 13% with the most cited rules. No clear gain with FDA's opening sentence. Requests foreseen: 41%, keyword search 42% |
| 6. Short quotes, no contact details | `test_bundled_quotes_are_short_and_hold_no_contact_details`; quotes for all six examples read by hand |
| 7. Page | no requests, no errors, no overflow at 1200, 390 and 320 px |

## Known gaps

- Only failed replies are public, so there is no example of a good one.
- Tested with FDA's wording, not with notes from real inspectors or firms.
- The split between "promised" and "missing" was read in samples, not scored. One known letter loses two of its three findings.
- The parser was corrected on letters from all three sets. Only the search weight was chosen on separate letters.
