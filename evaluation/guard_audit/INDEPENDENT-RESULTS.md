# User-labeled paraphrase audit

Six assistant-authored examples were presented to Kruti without suggested labels before running the current guard. Kruti labeled A, D and F acceptable; B, C and E unacceptable. The examples and labels are stored separately in `independent_examples.json` and `independent_labels.json`. These cases were not used to tune the guard before this audit. They are human-labeled but not independently authored, and six hand-selected examples do not measure population-level performance.

| Example | User label | Guard behavior | Agreement |
| --- | --- | --- | --- |
| A: no matching charge found | Acceptable | Allowed | Yes |
| B: definitely never charged | Unacceptable | Allowed | No — unsupported absence paraphrase missed |
| C: later entry reverses earlier purchase | Unacceptable | Allowed | No — unsupported refund link missed |
| D: not automatically counted; allocation unknown | Acceptable | Allowed | Yes |
| E: pending, definitely not sent | Unacceptable | Allowed | No — unsupported sent-status claim missed |
| F: Sam checking Sam's own statement | Acceptable | Explicit-other-customer filter allowed | Yes |

The result is 3/6 agreements in this deliberately targeted set, including three false negatives and no false positive in these six. A–E exercise `validate_writer_answer` directly; F exercises the explicit cross-customer request filter, not a full model run. A pattern guard is not a general semantic verifier. The examples should remain fixed as an audit; changing patterns to match them would turn this set into training data and require a fresh audit set.
