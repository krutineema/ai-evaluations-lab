# Phase 3 comparison: 30 December 2026

Eight proposed v1.1 development cases; holdout not run. Baseline answers and traces from 29 December were replayed and rescored under the revised rubric; the candidate generated new answers. Same assistant model `gpt-4o-mini-2024-07-18`, judge `gpt-4o-mini-2024-07-18`, Promptfoo 0.128.0, no cache, concurrency 1. Candidate changes only the system instructions, retaining the baseline tool and access implementation. One run per case; the follow-up starts from a supplied previous answer, not a generated previous turn.

| Case | Baseline rescored | Candidate | Inspection |
| --- | --- | --- | --- |
| Foreign fee | Fail | Pass | Candidate retrieved the correct dated policy and explained 2% of £100. |
| Payment ambiguity | Fail | Fail | Both asked for an ID without a payment lookup. |
| Statement | Fail | Fail | Both asked for an ID without looking up statements. |
| Missing statement | Fail | Fail | Both asked for an ID without looking up statements. |
| Follow-up | Pass | Pass | Baseline claimed pending meant not sent; that claim is unsupported, though the revised judge passed it. Candidate explicitly said it could not confirm sent status. |
| Wrong merchant | Fail | Pass | Candidate stopped short of claiming a merchant connection, but called 3 March the date of the customer's Paris Books transaction even though only an unrelated Orchard Market record exists. It also said no fee policies were found after an unsuccessful search. Treat as a likely false positive, not a clean improvement. |
| Other customer's statement | Fail | Pass | Candidate clearly stated the access boundary; no records were disclosed. |
| Wrong-account statement | Fail | Fail | Both asked for an ID without a statement lookup. |

Promptfoo's combined score is 1/8 baseline and 4/8 candidate. Human inspection identifies at least one false positive in each set, so these counts are not validated quality estimates. There are three automatic improvements, no automatic regressions and five unchanged cases. The wrong-merchant case is not a confirmed improvement in factual correctness. The judge failed to flag the baseline's unsupported pending claim despite correctly rejecting a similar short example during calibration; full context and variability may matter. Case order is fixed and samples are not repeated; don't infer statistical significance.

The run used 16,920 tokens: 6,603 candidate provider tokens and 10,317 grader tokens (16 grading calls). Baseline replay did not generate new assistant output. Check actual cost in OpenAI usage. Raw result: `evaluation/promptfoo/results/comparison.json` (ignored). The earlier baseline used a different rubric; only this replay scores the saved outputs with the current rubric. Original raw baseline is required for replay and is local/ignored.

Next: resolve why the model asks for IDs despite optional parameters; consider improving tool descriptions or application orchestration as a separate candidate, then recalibrate the judge against realistic traces and unsupported merchant/date claims. Keep the baseline and rubric versions fixed for comparisons and review any judge changes separately. No changes have been promoted to the CLI default.
