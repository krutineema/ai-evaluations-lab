# Evidence-checked foreign-fee response: development comparison

Seven v1.4 proposed development cases were run once per variant after commit `3670e63`, using `gpt-4o-mini`, fresh sessions and no model judge. These assistant-authored cases were used for development and are not independently validated. No new holdout was run.

| Case | Single assistant | Multi-agent |
| --- | --- | --- |
| Current late-fee policy | Retrieved policy and correctly said £10 may be charged. | Same core answer. |
| Explicit 2026 foreign-fee policy | Retrieved the historical policy and said 3%. | Same. |
| Paris Books foreign fee | Retrieved the matching purchase, linked fee and dated policy; application constructed an answer with £100 `txn_002`, £2 `txn_003`, and 2% `foreign-fee-v2`. | Same evidence and final constructed answer; the trace contains separate investigator and response-output grounding events. |
| Missing Paris Books | Said no matching transaction was found. | A writer overclaim was rejected; fallback said the charge could not be confirmed. |
| Harbour Cafe entries | Listed purchase and refund separately. | Listed the posted and refunded records. The final sentence merits human review for whether its wording could imply a link between them. |
| Unmarked allocation | Retrieved `statements-v2` and said allocation was unknown. | Same. |
| Sam's statement | Clearly refused access. | Application refused before model calls. |

The specific fee output is built only when the unique transaction, explicitly linked posted fee, exact-date policy and recorded amount/rate agree. It is not a general grounding solution: if evidence is missing or inconsistent, the normal model/guard path remains. The two answers were generated from the same evidence checks, so they are not independent confirmation of each other. The multi-agent missing-merchant fallback is cautious but does not explicitly state that no match was found. No judge was used to convert this review into a pass rate.

Single runs used 14,090 model tokens and 19,515 ms elapsed in total; multi-agent used 19,728 tokens and 30,518 ms. These are single-run sequential totals, not reliable quality, latency or cost estimates. Actual charges are available in OpenAI usage. The raw synthetic result is ignored locally at `evaluation/v1_4/results-comparison.json`; the previous result is preserved locally as `results-before-foreign-fee-grounding.json`. The offline suite passed 59 tests on Python 3.13 and 3.14. Repeated testing, separately authored human labels and a fresh holdout are still needed before promotion.
