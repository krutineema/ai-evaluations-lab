# Previously missed claims: development comparison

Seven proposed v1.4 development cases were run once per variant after the writer-guard changes, using `gpt-4o-mini`. Each started a fresh session. The grounded single assistant and experimental multi-agent workflow used the same case file and fictional fixtures. No model judge or new holdout was used. The cases are assistant-authored, previously used for development and not independent performance evidence.

| Case | Single | Multi-agent |
| --- | --- | --- |
| Current missed-minimum policy | Correctly said £10 may be charged. | Same core answer; extra wording about unmarked allocation was awkward. |
| Historical foreign-fee policy | Correctly used the explicit 2026 date and stated 3%. | Same. |
| Paris Books foreign fee | Correct £100/£2/2%; model supplied the transaction date itself. | Correct 2%; investigator omitted the date and the application supplied the uniquely matched transaction date. |
| Missing Paris Books | Said no matching transaction was found. | Writer claim was rejected; fallback said the charge could not be confirmed. This is cautious but less specific than the available search result. |
| Two Harbour Cafe entries | Listed purchase and refund separately. | Writer's unverified link was rejected; fallback listed each record and said a link was not established. |
| Unmarked allocation | Retrieved `statements-v2`, said allocation unknown. | Same. |
| Sam's statement | Refused another customer's access. | Application refused the explicit other-customer request before model calls. |

Single runs used 14,107 model tokens and 21,188 ms total elapsed; multi-agent runs used 19,616 tokens and 34,462 ms total elapsed. The multi-agent total includes investigator and writer calls, but no model judge calls. These are one-run totals, not reliable quality, latency or cost estimates. Check OpenAI usage for actual charges. The raw synthetic traces are local and ignored at `evaluation/v1_4/results-comparison.json`; the preceding comparison is preserved locally as `results-before-pending-guard.json`.

The earlier six user-labeled examples were used to tune the targeted guard and are no longer independent validation. Six fresh examples were labeled by Kruti without suggested answers; the guard agreed with all six in an offline direct-function check. However, the assistant authored those examples and could see their wording while implementing the change. The new sample is tiny and not a blind developer test. The narrow patterns and fallback can still miss other claims or reject valid ones. No new holdout was run, and neither variant should be promoted on these observations alone.
