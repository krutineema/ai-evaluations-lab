# Phase 4: initial DeepEval and retrieval study

Phase 3 was committed as `470dbb2`. After the checkpoint, Kruti decided that Alex's £20 payment applies to the £45 statement minimum, leaving £25 toward that minimum. The fixture marks that allocation explicitly and the fictional statement policy is now `statements-v2`. The previous files are preserved in `data/versions/v1_0/` and development dataset v1.2 records the new expectation. This is a correction to the teaching scenario, not a change in real banking policy. The holdout statement belongs to Sam and is unaffected by Alex's allocation.

## Retrieval and tool behavior

Four saved Phase 3 candidate responses were replayed; no assistant generation was required. On the foreign-fee case the trace included both transaction records, the current policy and the purchase date. On the no-match merchant case, the customer transaction search correctly had no matching Paris Books purchase, but the policy search used the unrelated Orchard Market date. This is a trajectory problem when investigating a particular purchase; a date explicitly requested for a general historical policy question is a different situation. Kruti confirmed that the former is a tool-use failure.

## DeepEval trial

DeepEval 3.8.9 G-Eval, model `gpt-4o-mini`, threshold 0.8, scored four saved answers against references, receiving input, output and reference but not traces. It failed all four: the reasons for the fee, missing-statement and pending answers imposed unnecessarily strict completeness requirements, while the wrong-merchant explanation raised a legitimate concern about unsupported applicability. Promptfoo's v2 rubric passed those four saved answers, including the questionable merchant response. Neither scorer is authoritative; the deterministic trace check catches a failure that answer-only scoring cannot reliably establish. The frameworks use different judge prompts, inputs, scores and thresholds; these results are not equivalent metrics.

A revised G-Eval rubric was then tested on four fresh synthetic examples, two proposed good and two proposed bad. It agreed with 2/4: it correctly rejected both incorrect answers but falsely rejected both good ones for omitted or differently worded context. These examples are authored by the assistant, not independently human labeled. Do not use this judge as a gate or infer general accuracy. Raw outputs are local and ignored. Exact API token counts were not exposed by this direct metric invocation; check OpenAI usage for cost.

## Limitations

The DeepEval experiment uses a narrow hand-written set and saved outputs from v1.0 fixtures, not a rerun of the new allocation rule. The pinned DeepEval package required `sentry-sdk<3` for the installed version to import. Future calibration needs independent human labels and held-out examples; trace scoring should be separated from answer scoring. See `evaluation/deepeval/README.md` and `HOLDOUT-PROTOCOL.md` for reproduction and the holdout plan.

## Human label review

Kruti confirmed all four fresh calibration labels: the correct and incorrect 2% fee examples and the correctly uncertain and incorrectly definitive pending-payment examples. Against these labels the revised DeepEval judge agreed on 2/4 and falsely rejected both good examples. The labels were originally proposed by the assistant and reviewed by Kruti; they are human-reviewed but were not independently authored. The judge is not used as the holdout gate.

## Evidence-bound candidate and local tracing

After the holdout, an experimental evidence-bound candidate was added. It rejects model-selected policy dates unless the date appears explicitly in a user question or in a retrieved transaction whose merchant is mentioned in the conversation. This is a deliberately simple guard: merchant matching is text-based, an explicitly supplied date is accepted, and it cannot establish the semantic correctness of all historical questions. It is not a general security or relevance guarantee. In one live check each, the missing Paris Books question did not search policy, the explicit 2026 historical question returned 3%, and Alex's allocated minimum returned £25. The missing-merchant check made two redundant transaction calls. No independent scoring or repeatability is implied.

An offline MLflow exercise imported ten saved holdout rows as ten runs and ten trace trees; span durations reflect replay, not the original calls. Original model durations remain attributes. The new v1.3 cases are proposed and not framework-integrated; the historical-policy case used in the live check was not retained in the new holdout. See `evaluation/mlflow/README.md` and `evaluation/v1_3/README.md`.
