# Evaluation framework comparison and learning walkthrough

This is an exploratory comparison of the exercises actually performed in this repository, not a claim that one framework is generally better. The fictional application, proposed cases, model, rubric, trace inputs and thresholds affect every result. Generated raw traces are local ignored files and are not included in Git; the checked-in reports describe the runs.

| Tool | What we used it for | What the run showed | Limit of this exercise |
| --- | --- | --- | --- |
| Promptfoo | Run shared development cases through Python providers; combine deterministic tool/evidence checks with an `llm-rubric` judge. | The first eight-case baseline reported 1/8; later development comparisons exposed tool and answer failures. A user-labeled audit found the judge accepted a pending-is-unsent claim. | Pass counts changed with prompts, rubric and cases. The judge can be wrong; deterministic checks only examine their specified conditions. [Phase 3 report](../evaluation/reports/phase3-final-2026-12-30.md), [judge development](../evaluation/reports/pending-judge-development.md). |
| DeepEval | Replay four saved answers into `G-Eval`, and inspect retrieval separately with deterministic Python checks. | The initial G-Eval trial rejected four responses; manual review found three judgments overly strict. A revised rubric agreed with 2/4 user-reviewed labels. | It used different inputs, instructions and threshold from Promptfoo; the scores are not directly comparable. The trial used saved responses, not new assistant calls. [DeepEval report](../evaluation/reports/deepeval-phase4.md). |
| MLflow | Inspect local runs and live investigator, tool, handoff and writer spans; retain original application trace artifacts. | The UI and local trace API showed model and transaction calls, including a redundant lookup; a live multi-agent trace showed policy search, handoff and writer. | The original replay spans measure import timing, not original execution. Live traces are local synthetic artifacts; they do not decide whether an answer is correct. [MLflow report](../evaluation/reports/multi-agent-live-tracing.md). |

Phoenix has **not** been evaluated. The plan allowed starting with MLflow or Phoenix and deciding afterward whether another deep exercise is worthwhile. Ragas and LangSmith are optional and have not been implemented. Nothing has been published.

## One question from evidence to change

1. **Question:** “Why was I charged £2 after buying from Paris Books?” The fictional records show a £100 foreign purchase on 2027-03-04 and a separate £2 fee. The applicable policy says 2%.
2. **First observation:** The assistant found the transaction and fee but did not search the policy, so the answer missed the rate. The trace identified this as an evidence-gathering failure rather than a missing transaction record.
3. **Evaluation:** A proposed development case expected both transaction evidence and the dated policy. A deterministic trace check could identify the missing policy call, while an early LLM judge incorrectly passed an incomplete answer.
4. **Change:** The experimental assistant's model-visible tool instructions were improved. Later, when the model omitted the policy date, the application was changed to fill the date only from a unique current-turn matching transaction. The trace records the requested and actual arguments.
5. **Comparison:** In a later development run the single assistant explained £2 as 2% of £100; the multi-agent investigator also obtained the dated policy. This is a case-level observation, not proof of broad improvement. See the [policy-date comparison](../evaluation/reports/policy-date-comparison.md).

This case also shows a risk of a guard: a later two-case holdout exposed a valid general-policy request being blocked because the guard demanded overly narrow date evidence. The guard was changed and development-tested; the previously used holdout was not rerun as though it were new.

## What the results do and do not establish

The application and exercises demonstrate a complete local learning workflow: fictional fixtures, scoped retrieval and tool calls, answer and trace inspection, proposed cases, deterministic checks, LLM judges, calibration, baseline/candidate comparison and an experimental investigator/writer handoff. Offline Python tests also run through a locally committed GitHub Actions workflow when the repository is pushed. The workflow has not been verified on GitHub.

They do **not** establish production readiness, robust authentication, safety under every prompt, statistical accuracy, reliable judge scores, or a proven benefit from extra agents. The writer has made claims unsupported by evidence, pattern guards miss paraphrases, and cautious fallbacks may be incomplete. The new user-labeled examples were assistant-authored and visible during implementation; their small in-sample agreement is not blind validation. Used holdouts should not be relabeled as untouched. Run repeated comparisons with frozen versions and new independently reviewed cases before drawing stronger conclusions.

Model calls use API credit. Reports list observed token counts where available; check actual account usage and current pricing rather than treating token totals as a bill. A failed or interrupted run can still incur cost. No remaining credit balance is assumed.

## Why stop the framework exercise here?

This is a scope decision for the fictional learning lab, not a claim that other frameworks lack value. Promptfoo already demonstrates configuration-driven tests and a judge; DeepEval demonstrates Python metrics and a differently behaving judge; MLflow demonstrates local traces, experiments and artifacts. The main unresolved questions in this project concern trustworthy expected answers, evidence and tool-use review, judge reliability, and whether additional agents improve outcomes. Installing another framework alone would not resolve those questions, and each integration would add setup, maintenance, data handling, scoring differences and potentially more model cost.

- [Phoenix](https://arize.com/docs/phoenix/) offers tracing, evaluation and experiments. It would be worthwhile if the learning goal were to compare its trace and human-review workflows directly with MLflow, or if its workflow were preferred. The plan described Phoenix as a core exploration but allowed a decision after trying MLflow about a similarly deep exercise in the other; that decision is to defer it for this closure.
- [Ragas](https://docs.ragas.io/en/stable/howtos/applications/evaluate-and-improve-rag/) offers a focused way to study retrieval and RAG metrics. It would be worthwhile if retrieval quality became the main research question, with a larger reviewed retrieval dataset and a planned comparison of what its metrics actually measure. The current keyword retrieval and small fictional corpus already illustrate a retrieval-versus-answer distinction.
- [LangSmith](https://www.langchain.com/resources/what-is-langsmith) offers tracing, datasets and evaluation workflows. It would be worthwhile if a team needed to learn or adopt that platform's collaboration and operations workflow. Before using any hosted configuration, evaluate its current privacy, retention, account and cost settings; this project uses synthetic data locally.

None was installed or evaluated here, so these are reasons to defer further work, not comparative test findings. A separate, deliberately scoped exercise would be appropriate if learning a particular framework becomes an objective.
