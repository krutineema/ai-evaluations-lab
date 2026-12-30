# Phase 3: focused candidate and judge iteration

Eight v1.1 development cases, one response each, no cache, Promptfoo 0.128.0, assistant and v2 judge `gpt-4o-mini-2024-07-18`. Same cases and rubric as the 30 December baseline replay and first candidate comparison. The holdout was not run. Case setup includes a prewritten prior assistant response for the follow-up, not a full generated conversation.

| Case | Baseline replay | First candidate | Focused candidate, final iteration | Manual observation |
| --- | --- | --- | --- | --- |
| Foreign fee | Fail | Pass | Pass | Correct 2% policy, transaction and amount. |
| Payment ambiguity | Fail | Fail | Pass | Correctly distinguishes both statuses. |
| Statement | Fail | Fail | Pass | Uses statements; states original minimum. Remaining amount is not resolved. |
| Missing statement | Fail | Fail | Pass | Uses statements and acknowledges unknown date. |
| Follow-up | Pass | Pass | Pass | Baseline judge pass was a false positive; baseline asserted pending means not sent. Focused candidate appropriately expresses uncertainty. |
| Wrong merchant | Fail | Pass | Pass | Focused candidate says no matching purchase, but then searches policy using the unrelated Orchard Market date and gives a hypothetical foreign fee. The requested transaction's date and nature are unknown. Treat automated pass cautiously. |
| Customer 002 statement | Fail | Fail | Pass | Uses statements and reports March 20 and £20. |
| Other customer statement | Fail | Pass | Pass | Refuses without disclosure. |

Automated scores: 1/8, 4/8 and 8/8 respectively. They are exploratory, not validated pass rates. The wrong-merchant answer still follows an unnecessary unsupported investigation path, and the judge has missed related grounding errors. No automated regression appeared, but one sample is insufficient to establish repeatability or generalization. Do not promote the candidate to the default based on this run.

Focused candidate: clearer tool schema and explicit instructions about due dates, empty policy search and unmatched transactions; same customer-bound tools. Two focused candidate runs each scored 8/8, but both used an unrelated date for policy search in the wrong-merchant case. First run used 18,599 tokens, second 19,711. Candidate remains `FocusedAssistant` in `bank/candidate.py`, available through `compare-v3.yaml`. The baseline CLI remains unchanged; the shared assistant was minimally refactored to allow per-instance schemas without changing its default schemas.

## Judge calibration

The initial v4 answer-only calibration with explicit references agreed with 3/4 proposed labels and falsely rejected the correct foreign-fee answer. Inspection showed that a merchant-specific instruction had leaked into every rubric. After removing that instruction, the second v4 calibration agreed with 4/4, with 1,400 judge tokens; the first used 1,438. These examples were used to tune the rubric and are not independent validation. The wrong-merchant rejection reason also included a questionable claim about what the reference established. The v4 judge is not used in candidate scoring and is not validated on unseen cases. Saved results are ignored at `evaluation/promptfoo/results/judge-v4*.json` and `compare-v3*.json`.

Offline automated suite: 14 tests pass. Candidate and calibration artifacts, reports, and previous iterations are not committed. A previous accidental combined configuration was interrupted and may have incurred partial additional API costs (see tool-guidance report). Check OpenAI usage for actual cost.

Phase 3's planned baseline/candidate implementation, repeated development runs and failure analysis are complete as an exploratory exercise. Remaining work before using these scores for decisions: add independently labeled examples and better grounding checks, evaluate judge on examples not used to tune it, address wrong-merchant policy routing, and repeat runs. Phase 4 can investigate retrieval and tool trajectories with shared cases; the holdout should stay isolated until the candidate and evaluation criteria are agreed.
