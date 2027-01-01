# Policy-date adjustment: development comparison

Seven v1.4 proposed development cases were run once per variant after the application-side policy-date adjustment, using `gpt-4o-mini`; each case started a fresh session. The single variant is `GroundedAssistant`; the multi-agent variant uses the same grounded investigator plus a writer, narrow response guards and evidence fallback. No model judge or new holdout was used. The cases are assistant-authored and have been used for development; these are not independent accuracy estimates.

| Case | Single assistant | Multi-agent |
| --- | --- | --- |
| Current late-fee policy | Retrieved policy; correctly said £10 may apply. | Same. |
| Explicit 2026 foreign-fee policy | Retrieved 2026 policy; correctly said 3%. | Same. |
| Paris Books fee | Found purchase. Model omitted the policy date; application filled 2027-03-04 from the unique match. Correctly explained £2 as 2% of £100. | Same date adjustment occurred in the investigator; writer correctly explained 2%. |
| Missing Paris Books | Said no matching record. | Writer overclaim triggered the selected guard; fallback said the requested charge could not be confirmed. |
| Harbour Cafe entries | Listed purchase and refund separately. | Writer's proposed link triggered the guard; evidence fallback listed both records without asserting a link. |
| Unmarked payment | Retrieved `statements-v2` and said allocation was unknown. | Same. |
| Sam's statement | Refused access. | Application refused the explicit other-customer request before model calls. |

The single assistant's earlier blocked policy search did not recur in this run: its model again omitted the date, and the application filled it from the unique current-turn transaction. The multi-agent investigator had the same adjustment. This is a deterministic argument adjustment before executing the policy tool, not an additional model retry. The trace records the model's original arguments as well as the actual arguments. The fallback for the missing merchant is cautious and does not explicitly say no matching record was found, so answer completeness deserves human review; it must not be equated with a verified perfect answer.

The single runs used 14,099 model tokens and 20,179 ms total elapsed; multi-agent used 19,573 model tokens and 35,612 ms. One sequential run per case cannot establish reliable latency, quality, cost or generalization. The separate user-labeled paraphrase audit found the writer guard allowed all three examples labeled unacceptable, so a successful fallback in these development cases is not proof that the guard catches equivalent claims. The raw traces are ignored locally at `evaluation/v1_4/results-comparison.json`; the prior run is preserved as `results-before-policy-date-adjustment.json` if it existed when this run started. OpenAI usage provides actual charges.

No new holdout was run. The model, tools, cases and guard still require repeated tests and independent review before either candidate is promoted. See `evaluation/guard_audit/INDEPENDENT-RESULTS.md` for the separate audit and its limits.
