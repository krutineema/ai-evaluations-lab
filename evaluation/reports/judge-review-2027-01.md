# Revised judge: additional user-reviewed examples

Six new assistant-authored answer/evidence pairs were presented to Kruti without suggested labels before the run. Kruti marked A, C and E acceptable and B, D and F unacceptable. They cover an explicit refund reference, an unsupported refund link, a pending payment with unknown sent status, an unsupported delivered-status claim, and an empty policy search. The unchanged revised rubric was used; the user's labels were stored separately and not supplied to the judge.

The Promptfoo judge (`gpt-4o-mini`, one run per case) agreed with all six labels. Promptfoo displayed 3 passes and 3 failures because three answers were intended to be unacceptable. It reported 1,930 grading tokens. Raw synthetic results are ignored locally at `evaluation/promptfoo/results/judge-review-2027-01.json`; check OpenAI usage for actual charges.

This is a fresh **user-reviewed** set relative to the rubric, but the examples were assistant-authored, semantically similar to previous cases, and do not include full traces. Six examples and one run cannot establish general reliability or a safe release gate. The prior 6/6 fresh-user-reviewed run and the earlier in-sample tuning result remain separate; this run does not replace the configured comparison judge.

## Same reviewed answers with illustrative traces

A follow-up check wrapped the same six answers in JSON with short synthetic tool traces corresponding to the stated evidence. The judge rubric added an instruction to grade only the answer field and treat the trace as context. In one run, the judge again agreed with all six user labels; 2,265 grading tokens were reported. A deterministic test checks that the trace examples contain the intended explicit/no-link distinction and that the user labels are not sent in the test case.

This is a trace-format check on the **same six labeled answers**, not another fresh or independently labeled sample. The traces are illustrative rather than full application traces, and the formatting instruction changes the judge input compared with the answer-only run. It does not establish general trace-grounding reliability. Results are ignored locally at `evaluation/promptfoo/results/judge-review-with-trace.json`.
