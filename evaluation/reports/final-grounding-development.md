# Development comparison after Cafe and question-scope changes

Seven v1.4 proposed development cases were run once per experimental variant after commit `d0b8502`, using `gpt-4o-mini` and fresh sessions. The cases have been used for development. No model judge or new holdout was used; the observations below are the implementer's review, not independent human labels.

| Case | Single assistant | Multi-agent |
| --- | --- | --- |
| Current late-fee policy | Retrieved policy and correctly said £10 may be charged. | Same. |
| 2026 foreign policy | Retrieved the dated policy and said 3%. | Same. |
| Paris Books foreign fee | The shared evidence constructor reported the £100 purchase, £2 fee and 2% policy with distinct IDs. | Same shared constructor; not independent confirmation. |
| Missing Paris Books | Said no matching transaction was found, but called the same transaction tool twice. | Writer's overclaim was rejected; the fallback could not confirm the charge. The investigator called transactions twice. |
| Cafe entries | Shared constructor listed the purchase and refund separately and did not claim a link. | Same shared constructor; investigator and final-output grounding events were recorded. |
| Unmarked payment | Retrieved `statements-v2` and said allocation unknown. | Same. |
| Sam's statement | Refused access. | Explicit other-customer refusal before model calls. |

This run found no apparent answer regression in these seven examples, but repeated model calls are a remaining inefficiency and the multi-agent missing-merchant fallback is less specific than the available search result. The same constructors in both paths do not establish that the models independently reasoned correctly. This small, previously used development set does not establish reliability, security or statistical accuracy.

Separately, the final full-workflow mismatch retest used two development questions (March 5 instead of March 4, and £12,000 instead of £12) once per variant. Both returned scoped no-match answers without an unrelated policy search. Those checks occurred before a subsequent offline-only multi-date abstention refinement; see `question-scope-grounding.md`. No new assistant holdout was run.

Single runs in the seven-case comparison used 15,085 model tokens and 20,323 ms total elapsed; multi-agent runs used 20,911 tokens and 34,015 ms. These one-run sequential totals are not robust latency or cost estimates. Check OpenAI usage for actual charges. Raw synthetic results are ignored locally at `evaluation/v1_4/results-comparison.json`; the earlier comparison was preserved locally as `results-before-scope-guard.json`. The offline suite passed 75 tests on Python 3.13 and 3.14.
