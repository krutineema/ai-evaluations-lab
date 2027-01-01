# Pending-status judge rubric development

The earlier Promptfoo judge accepted an unsupported “pending means not sent” claim on a four-case set that Kruti labeled before judging. A separate development rubric now explicitly says that pending with unknown sent status does not establish that the payment was not sent. The original calibration configuration and result were not overwritten.

In one live run with `gpt-4o-mini`, the revised judge agreed with all four existing labels, including rejecting the unsupported pending claim. Promptfoo reported two passing and two failing answers, corresponding to the two acceptable and two unacceptable labels. The run used 1,249 grading tokens; see OpenAI usage for charges. Raw output is ignored at `evaluation/promptfoo/results/pending-judge-development.json`.

These four cases were used to revise the rubric. Therefore this is an in-sample development result, not an independent judge calibration or evidence that the judge generalizes. The rubric still needs separately authored and independently human-labeled examples, including legitimate uncertainty and full traces. It has not replaced the comparison rubric and is not a release gate.
