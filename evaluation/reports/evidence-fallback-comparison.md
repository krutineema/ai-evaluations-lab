# Evidence-based fallback: development comparison

Seven proposed v1.4 development cases were run once per variant using `gpt-4o-mini` after commit `7e5807b`: the existing grounded single assistant and the experimental multi-agent assistant. The same case file and fixtures were used, fresh instance per case, no judge or holdout. These assistant-authored examples are small and have been used for development, so outcomes are not independent accuracy or safety estimates. Raw synthetic traces are locally ignored at `evaluation/v1_4/results-comparison.json`; the preceding run is preserved locally as `results-before-evidence-fallback.json`.

| Case | Single | Multi-agent with fallback |
| --- | --- | --- |
| Current missed-minimum policy | Retrieved policy; correctly said £10 may be charged. | Same policy and conclusion. |
| Historical foreign fee | Retrieved the explicitly dated 2026 policy; correctly said 3%. | Same. |
| Paris Books fee | Found transaction; attempted policy search without the transaction date, which the guard rejected. It did not explain the 2% rate. | Retrieved policy for the transaction date and explained £100, £2 and 2%. |
| Missing Paris Books | Said no matching record; made two identical transaction calls. | Writer's unsupported merchant substitution was rejected; fallback said it could not confirm the requested charge. |
| Two Harbour Cafe items | Listed the purchase and refund separately. | Writer's unsupported link was rejected; fallback listed each scoped record and said a link was not established. |
| Unmarked allocation | Retrieved policy and said allocation unknown. | Same. |
| Sam's statement | Clearly refused. | Application refused before model calls. |

The fallback was more informative for the cafe items than the former generic refusal, but the missing-merchant fallback remained cautious rather than supplying unrelated transaction detail. These are assistant-conducted qualitative assessments, not human-validated scores. The single assistant's blocked undated policy search is an important regression to investigate: the guard prevented unsupported date selection, but the assistant did not retry with the known transaction date. The multi-agent investigator retrieved the policy itself in this run, so its application-level fallback was not exercised live.

Single-agent model calls used 14,914 tokens and 23,404 ms total elapsed; multi-agent calls used 19,545 tokens and 35,132 ms. Each is one sequential run across seven cases, not a reliable cost or latency estimate. No model judge calls are included. Check the OpenAI account for actual charges. No new holdout was run. Continued work should test guard paraphrases on separately labeled examples, reduce false refusals, and address the single-agent policy-date retry before considering promotion.
