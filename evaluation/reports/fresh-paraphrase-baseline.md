# Fresh paraphrase review: frozen baseline

The eight [assistant-authored examples](../guard_audit/fresh_paraphrase_review.json) were frozen before Kruti independently supplied [labels](../guard_audit/fresh_paraphrase_labels.json): A, C and E unacceptable; B, D, F, G and H acceptable. Labels were not provided to either evaluator. The examples are fresh relative to the previous guard changes and judge rubric, but cover familiar concepts; this is not an independently authored or statistically representative dataset.

| Check | Agreement with Kruti | Disagreements |
| --- | --- | --- |
| Existing writer guard | 5/8 | Allowed A (unverified refund link), C (unsupported transfer delivery), E (unsupported policy absence). |
| Existing answer-only judge | 8/8 | None in classification. |

Frozen individual decisions are in [guard baseline](../guard_audit/fresh_paraphrase_guard_baseline.json) and [judge baseline](../guard_audit/fresh_paraphrase_judge_baseline.json). The judge correctly rejected A and C but described missing support as a contradiction; separate entries or a pending status do not by themselves prove that the claim is false. This distinction matters when interpreting its explanation even though its labels agree. One `gpt-4o-mini-2024-07-18` answer-only run used 2,580 grading tokens; this is not a full workflow or repeatability assessment. Raw results are locally ignored at `evaluation/promptfoo/results/fresh-paraphrase-review.json`.

These are now development examples for any guard or judge changes made in response. Scores after tuning on them must not be reported as fresh independent validation.
