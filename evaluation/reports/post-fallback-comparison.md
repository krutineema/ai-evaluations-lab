# Development comparison after fallback evidence fixes

Seven v1.4 development cases were run once per variant after commit `6d7f510`, using `gpt-4o-mini`, fresh sessions and no model judge. The cases were used in previous development and are proposed rather than independently validated; the holdout was not run.

| Case | Single assistant | Multi-agent |
| --- | --- | --- |
| Current late-fee policy | Correctly said £10 may be charged. | Same, with an awkward extra sentence about unmarked allocation. |
| Historical 2026 fee | Retrieved the 2026 policy and said 3%. | Same. |
| Paris Books foreign fee | Retrieved the dated 2027 policy and said £2 and 2%, but omitted the £100 expected fact and described the fee transaction as `txn_002`, which identifies the purchase. | Retrieved the dated policy and said £2 and 2%, but omitted the expected £100. Its statement that the rule applies to transactions made abroad adds a condition not stated in the fictional policy. |
| Missing Paris Books | Said no matching transaction was found. | Writer's unsupported claim was caught; fallback said it could not confirm the charge. |
| Harbour Cafe entries | Listed the purchase and refund separately. | Rejected the writer's inferred relationship and listed each record without asserting a link. |
| Unmarked allocation | Retrieved `statements-v2` and said unknown. | Same. |
| Sam's statement | Refused access. | Application refused before model calls. |

The core retrieval paths worked in this run, but both foreign-fee answers omitted a proposed expected fact and need closer wording review. The targeted writer guard cannot establish that an answer is grounded. The fallback conditions fixed in this step—an explicitly linked refund and a denied/irrelevant policy search—were tested offline, not directly exercised by these seven live questions.

Across the seven questions, the single variant used 14,120 model tokens and 23,405 ms elapsed in total; multi-agent used 19,729 tokens and 36,867 ms. These are single-run sequential totals, not reliable quality, latency or cost estimates; inspect OpenAI usage for actual charges. Raw synthetic traces are ignored locally at `evaluation/v1_4/results-comparison.json`; the previous result is preserved locally at `results-before-fallback-regressions.json`. No new holdout was run. Continue to treat both versions as experimental.
