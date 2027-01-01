# Cafe grounding: development comparison

Seven v1.4 proposed development cases were run once per variant after the Cafe relationship wording refinement, using `gpt-4o-mini` with fresh sessions. These cases have been used for development; no model judge or new holdout was used. Manual review is by the implementer, not independent validation.

| Case | Single assistant | Multi-agent |
| --- | --- | --- |
| Current late-fee policy | Retrieved policy; correctly said £10 may be charged. | Same. |
| Historical foreign-fee policy | Retrieved 2026 policy; correctly said 3%. | Same. |
| Paris Books foreign fee | Evidence-checked constructor reported £100 purchase, £2 fee and 2% with separate IDs. | Same shared constructor; not an independent confirmation. |
| Missing Paris Books | Said no matching transaction was found. | Writer overclaim was rejected; fallback said the charge could not be confirmed. |
| Harbour Cafe entries | Constructed separate purchase/refund entries and said it could not confirm a link. | Same shared constructor; the trace records both investigator and final response grounding stages. |
| Unmarked allocation | Retrieved `statements-v2` and said unknown. | Same. |
| Sam's statement | Clearly refused. | Application refused the explicit other-customer request before model calls. |

The Cafe response uses a deliberately narrow fixture-specific constructor. It triggers only for supported plural-entry questions and complete scoped records; other phrasings and record shapes return to the model/guard path. An explicit related-transaction reference is reported if present. The shared constructor means the two matching answers are not independent evidence that two separate agents reasoned correctly. The missing-merchant fallback remains cautious and does not explicitly state that no match was found. Do not infer general grounding or security from this run.

Single runs used 14,085 model tokens and 19,130 ms total elapsed; multi-agent used 18,303 tokens and 27,695 ms. One sequential run per case is not a reliable quality, latency or cost estimate. Check OpenAI usage for actual charges. The locally ignored result is `evaluation/v1_4/results-comparison.json`; the preceding result is saved locally as `results-before-cafe-grounding.json`. No new holdout was run.

Separately, on six assistant-authored examples independently labeled by Kruti before its first run, the original grounding judge agreed 4/6; it incorrectly accepted pending-as-unsent and no-policy-exists-after-empty-search claims. The v2 rubric was changed using those failures and agreed 6/6 on the same examples; that is in-sample, not independent validation. See `fresh-grounding-judge.md`.
