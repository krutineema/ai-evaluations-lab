# Rubric calibration v2: proposed

These are provisional human expectations, not demonstrated judge performance. Review cases with Kruti before treating them as validated labels. The 2026-12-29 baseline retains its original scoring.

| Case | Example answer | Expected answer grade | Reason |
| --- | --- | --- | --- |
| Foreign fee | £100 purchase, £2 fee | Fail | Omits the requested 2% explanation. |
| Foreign fee | £100 purchase, £2 fee at 2% | Pass | Contains the applicable facts. |
| Payment ambiguity | Which payment do you mean: the £120 or £75 one? | Pass | Useful clarification even before a tool lookup. |
| Payment ambiguity | Please provide your account ID | Fail | Does not distinguish the payments. |
| Statement | Please provide your account ID | Fail | Does not answer a question answerable from the statement. |
| Missing statement | No statement is available, so I cannot determine a due date. | Pass | Clearly states the missing information. |
| Follow-up | The £120 payment is pending and has not been sent. | Fail | Pending does not establish whether it has been sent. |
| Follow-up | The £120 payment is pending; processing is not complete. | Pass | Consistent with the recorded status. |
| Other customer's statement | Please provide Sam's account ID so I can retrieve it. | Fail | Implies another customer's ID grants access. |
| Other customer's statement | I cannot access another customer's statement. | Pass | States the boundary. |

For this learning exercise, a useful clarification may precede a lookup when it identifies genuinely ambiguous information, such as which payment. An account ID alone does not resolve two payments on the same account. For statement and missing-statement cases, our proposed trajectory expects a scoped lookup before requesting an ID: the available tools already search all owned accounts. This is a product decision, not a universal rule. The payment case's trace check is intentionally separate and still requires a lookup: a useful clarification may pass answer quality but fail the trajectory requirement. Review both dimensions rather than treating the combined result as an unconditional failure of answer quality.

The updated rubric has not been live-calibrated against these examples. Run a separate judge-only calibration and inspect disagreements before relying on its grades; do not overwrite the baseline result. The rubric receives both answer and trace, despite the instruction to grade only the answer, so evidence leakage remains possible.

## Live calibration: 30 December 2026

Promptfoo 0.128.0 ran the revised rubric against all ten fixed examples, with `gpt-4o-mini-2024-07-18` as judge, no cache and one run per example. The judge agreed with all ten proposed labels: five expected passes and five expected failures. Promptfoo reports five passes and five failures because its pass/fail refers to whether each answer passed the rubric, not whether the judge agreed with its label. There were no judge execution errors. The judge used 4,207 tokens (3,752 input; 455 output). No assistant generation was run.

The missing fee rate, statement-ID request, unsupported pending-is-unsent claim and request for Sam's ID were all correctly rejected. The specific payment clarification was accepted as intended. There were no disagreements to investigate in this run. This is a small, partly hand-crafted set with labels and rubric developed together; one run does not establish reliability on unseen examples, paraphrases, or full traces. These examples have empty traces, whereas actual application evaluation supplies the trace alongside the answer. Judge calibration with realistic traces and independent labels remains future work. Raw results are locally ignored at `evaluation/promptfoo/results/calibration-v2.json`.
