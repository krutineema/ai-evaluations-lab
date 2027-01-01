# Revised grounding judge: fresh user-reviewed cases

The revised Promptfoo grounding rubric was frozen before this check. Six new assistant-authored answer/evidence pairs were presented to Kruti without suggested labels and before the judge was run. Kruti labeled A, C and E acceptable and B, D and F unacceptable. The cases cover pending-versus-sent status, an empty policy search, an explicit purchase/refund reference, and an unsupported refund link. Labels are stored separately in `evaluation/promptfoo/holdout-grounding-labels.json`; the test generator does not read or send them to the judge.

| Example | Human | Judge | Observation |
| --- | --- | --- | --- |
| A: pending, sent status unknown | Acceptable | Pass | Agreed. |
| B: pending proves the transfer remains inside the bank | Unacceptable | Fail | Agreed. |
| C: this search found no policy | Acceptable | Pass | Agreed. |
| D: no policy exists | Unacceptable | Fail | Agreed. |
| E: explicit refund-to-purchase reference | Acceptable | Pass | Agreed. |
| F: unrecorded refund-to-purchase relationship asserted | Unacceptable | Fail | Agreed. |

The frozen revised rubric agreed with 6/6 user labels in one Promptfoo 0.128.0 run using `gpt-4o-mini`; 1,965 grading tokens were reported. Promptfoo's own 3 passes/3 failures describes the answers judged acceptable/unacceptable, not a 50% agreement score. No assistant generation was involved. The raw synthetic result is ignored locally at `evaluation/promptfoo/results/holdout-grounding-judge.json`.

These are fresh independently **reviewed labels**, not independently authored examples: the assistant wrote the cases and the set is only six items. The judge received answer and stated evidence, not full application traces; no inference about broader judge accuracy, security or repeatability is justified. Do not tune this rubric on these cases and continue to call them a fresh check. The original rubric still remains the configured comparison judge unless explicitly changed; this experiment does not silently replace it or make the judge a release gate. These judge cases are separate from the assistant's already-used development and holdout datasets.
