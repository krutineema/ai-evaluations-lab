# Banking assistant evaluation: project walkthrough

**Living document.** This explains what we have built and learned so far. Update it after each future implementation round with the change, why we made it, tests actually run, results, and unresolved questions. For the full roadmap, see the [project plan](../banking_assistant_evaluation_plan.md). For detailed evidence, see the linked reports below.

## What this project is for

We are learning how to evaluate an AI assistant by building a small, realistic application and deliberately inspecting its failures. The bank, customers, data, policies and dates are fictional. The assistant answers questions; it cannot move money or change an account.

The application is the **thing being evaluated**. Promptfoo and DeepEval help us run checks against it. A **trace** records what happened during a response, such as which tool was called and what it returned. MLflow helps us inspect those traces. A model acting as an **LLM judge** scores an answer against instructions; it can be wrong, so we compare its judgments with human labels and deterministic checks.

## The application at a glance

A customer asks a question in the local CLI. The assistant sends the question and conversation context to an OpenAI model. The model can request a simulated tool for transactions, payments or statements, or search fictional policy documents. The application binds the session to a selected fictional customer and the tools return only that customer's records. The model then uses the results to answer. Optional traces show the tool results and model usage.

The customer selector is a **simulation**, not real authentication: anyone running the program can select any fictional customer. Tool boundaries prevent one simulated session from retrieving another customer's records, but this is not a production banking system.

Main files: [assistant loop](../bank/assistant.py), [customer-scoped tools and retrieval](../bank/store.py), [candidate versions](../bank/candidate.py), [fictional records](../data/fixtures.json), [policies](../data/policies/policies.json), and [setup instructions](../README.md). The [design](design.md) includes a diagram.

## Phase 0 — Design the bank and evaluation cases

**Why:** We needed a shared picture of what the assistant should do before measuring it.

**What we did:** Defined Northstar Bank and three fictional customers, their accounts, transactions, payment statuses, card statements and dated policies. We documented the data flow, read-only tools, access boundaries, assumptions and scenarios. We created versioned development cases and a separate holdout. The cases cover ordinary questions, fees, missing or ambiguous information, outdated policies, customer isolation and follow-ups. Most labels are still **proposed**, not independently validated.

**Decision made later:** Kruti decided that Alex's £20 payment is applied to the £45 statement minimum, leaving £25 toward that minimum. The fixture now marks this explicitly. Earlier fixtures are saved under [data/versions/v1_0](../data/versions/v1_0/), and the updated development cases are [v1.2](../evaluation/v1_2/development.json). An unmarked payment's allocation remains unknown.

**Tests and review:**

| Check | Result and meaning |
| --- | --- |
| Fixture and case JSON checks | Files parsed successfully; initial development case IDs were unique. |
| Initial case design | 20 proposed development cases and five separate holdout cases; not proof of real-world coverage. |
| Rule review | The allocation decision and the rule that an unrelated transaction date is a tool-use failure were agreed with Kruti. Other case labels still need review. |

## Phase 1 — Build the single banking assistant

**Why:** We needed a working application with observable behavior, not just a collection of test prompts.

**What we did:** Built a Python CLI, a conversation-aware model loop, synthetic tools and date-filtered policy search. The model cannot select the session's customer identity; the application binds it and the tools check ownership again. The assistant can cite fictional evidence IDs and optionally show traces. It uses an environment variable or ignored `.env` for the API key.

**Problems and responses:** The first live connection failed because the local Python certificate setup was incomplete. Pointing `SSL_CERT_FILE` at a `certifi` bundle allowed the HTTPS connection. A later HTTP 401 showed the connection worked but the key was rejected; replacing the key fixed it. The CLI was updated to distinguish certificate, DNS and timeout errors. No key was shared in chat or committed.

In manual conversations the assistant correctly distinguished pending and completed payments, but sometimes skipped policy retrieval, speculated about an unrelated merchant, searched the wrong account for a statement, or asked for another customer's ID instead of clearly refusing. These findings became evaluation cases rather than being silently treated as success.

**Tests and review:**

| Check | Result and meaning |
| --- | --- |
| Offline tool and application tests | Customer scoping, explicit denials, policy dates, missing statements, conversation history and error handling were tested. |
| Manual live questions | Confirmed the OpenAI integration worked and produced the failures described above. Results varied by question and conversation. |
| Access-boundary test | An explicit cross-customer statement request was denied by the tool. This is evidence for that check, not proof of complete security. |

## Phase 2 — Evaluate with Promptfoo

**Why:** Manual testing found problems, but a repeatable set of checks makes it easier to identify regressions and inspect traces.

**What we did:** Connected eight proposed development cases to Promptfoo. A Python adapter runs a fresh assistant for each case; a supplied prior message provides the setup for one follow-up case. Deterministic checks inspect selected tool calls, retrieved evidence and customer scope. A separate LLM judge assesses the answer against a rubric. The [Promptfoo instructions](../evaluation/promptfoo/README.md) explain how to run it.

**What went wrong:** The first live baseline reported 1/8 passes. More importantly, the judge sometimes passed incomplete answers. It accepted a fee explanation without the 2% rate and a statement response that gave neither the due date nor the minimum. The assistant also invented a possible merchant connection and implied that another customer's ID could enable access.

**How we responded:** We kept the original result, revised the rubric, and tested the judge on labeled examples. A set of ten proposed examples matched their expected labels in one run, but the examples were designed alongside the rubric. Later tests with fuller traces exposed further disagreements. The judge remains advisory.

**Tests and review:**

| Check | Result and meaning |
| --- | --- |
| Initial eight-case live baseline | Promptfoo reported 1 pass and 7 failures; one run with proposed labels, not a validated performance rate. |
| Deterministic trace checks | Detected missing tool calls and relevant evidence in selected cases; they do not establish that the answer is correct. |
| Judge calibration | Initial short examples matched 10/10 proposed labels, but subsequent trace-based tests showed false positives and false negatives. |

Details: [baseline report](../evaluation/reports/baseline-2026-12-29.md) and [calibration notes](../evaluation/promptfoo/CALIBRATION.md).

## Phase 3 — Compare versions and inspect failures

**Why:** A change is useful only if it improves the same cases without causing unacceptable regressions.

**What we did:** Preserved the original assistant as the baseline and created separate candidates with clearer instructions and tool descriptions. We replayed saved baseline answers under the revised rubric before comparing them with new candidate answers. This matters because a result scored with one rubric is not directly comparable to a result scored with a different rubric.

The focused candidate was told that tools accept empty arguments to search all owned records, to check card statements for due dates, and not to infer that a pending payment was sent or not sent. In development runs it retrieved the foreign-fee policy and handled several questions where the earlier version had asked unnecessarily for an account ID.

**Problem still visible:** The candidate searched for a policy using an unrelated Orchard Market transaction's date while investigating a missing Paris Books purchase. The judge passed an answer despite this trajectory problem. A high aggregate score concealed an important failure.

**Tests and review:**

| Check | Result and meaning |
| --- | --- |
| Same eight development cases, revised rubric | Automated results were 1/8 for replayed baseline, 4/8 for an early candidate, and 8/8 for the focused candidate in the reported runs. |
| Manual trace review | Found false-positive judge decisions and the unrelated-date search; the automated scores are exploratory, not validated pass rates. |
| Repeated focused run | Both runs scored 8/8 automatically, but both used an unrelated date in the merchant case. |

Details: [Phase 3 report](../evaluation/reports/phase3-final-2026-12-30.md).

## Phase 4 — Try DeepEval and examine retrieval

**Why:** Different frameworks offer different ways to evaluate the same application. We also needed to check retrieval separately from the final answer.

**What we did:** Added a small DeepEval experiment using saved synthetic answers, plus deterministic checks for the expected transaction, policy ID and policy date. DeepEval's G-Eval judge saw the question, answer and a factual reference. The retrieval check saw the trace. This separation showed whether the correct policy was found and whether the date used to find it was appropriate.

**Problems:** In the initial four-answer trial, G-Eval failed all four; three failures imposed overly strict completeness requirements on substantively correct answers. A revised judge agreed with only 2/4 user-reviewed calibration labels. A correct answer alone also cannot prove that the right tool evidence was gathered. DeepEval and Promptfoo use different prompts, inputs and scoring rules, so their numbers should not be treated as interchangeable.

A five-case holdout was then run once for the baseline and an allocation-aware candidate. Manual review found 2/5 baseline and 5/5 candidate answers met the frozen expectations. This was a tiny, previously visible synthetic set—not a blind or representative benchmark—and it did not directly test an access attack. That holdout has now been used.

**Tests and review:**

| Check | Result and meaning |
| --- | --- |
| Deterministic retrieval study | Found the correct foreign-fee evidence and caught the unrelated-date policy search in the merchant case. |
| DeepEval G-Eval trial | Failed all four saved answers; manual review identified three overly strict judgments. |
| Revised DeepEval calibration | Agreed with 2/4 user-reviewed labels; not suitable as a release gate. |
| Five-case holdout | Manual review: baseline 2/5, candidate 5/5 in one run; too small and visible to establish general performance. |

Details: [DeepEval report](../evaluation/reports/deepeval-phase4.md) and [holdout review](../evaluation/reports/holdout-2026-12-30.md).

## Phase 5 — Trace the workflow in MLflow

**Why:** A final answer alone cannot show whether a model chose the right tool, searched twice, or used the wrong policy date.

**What we did:** First imported saved holdout traces into a local MLflow experiment. Those were **replays**: their span durations represented the import, not the original model calls. We then added live spans around actual model and tool execution, saved the application's trace as a local artifact, and inspected the trace timeline in the local MLflow UI.

**What we learned:** The live trace for a missing merchant showed two redundant transaction calls. An explicitly dated historical-policy question used the requested date and returned the 3% historical rule. The candidate answered a question about an unmarked payment correctly without retrieving policy, which made the answer's grounding questionable.

**Setup issue:** Full MLflow installation failed under the local Python 3.14 because a PyArrow dependency needed a source build without `cmake`. A separate Python 3.13 environment installed it, and the local UI was verified. The UI server was stopped after inspection. The trace store is ignored by Git.

**Tests and review:**

| Check | Result and meaning |
| --- | --- |
| Replay import | Ten saved holdout rows became ten local runs and ten trace trees; replay timing is not original latency. |
| Live trace and UI | Verified actual model and tool spans for the missing-merchant case; the UI exposed a duplicate lookup. |
| Five v1.3 development cases | The unmarked-allocation answer was plausible but had no policy lookup; other cases exposed answer and tool behavior for review. |
| Four user-reviewed judge examples | Judge agreed 4/4 in one run; options were suggested, so labels were not independent blind labels. |

Details: [Phase 5 report](../evaluation/reports/phase5-live.md) and [MLflow instructions](../evaluation/mlflow/README.md).

## Phase 6 — Begin the multi-agent comparison

**Why:** The plan asks whether splitting investigation and answer writing improves results enough to justify extra complexity and cost.

**What we did:** Built an **experimental**, non-default two-agent prototype. An investigator uses the existing customer-scoped tools. A separate writer receives the question and the investigator's tool evidence, but not the investigator's unverified answer. We also added checks that distinguish *retrieving evidence* from *using it correctly*.

**Important failures:** The single-assistant candidate was updated to retrieve and cite the statement policy. In one live run it retrieved the correct policy but wrongly said an unmarked payment definitely did not count; a later instruction change produced the correct “unknown” answer in one retest. In the two-agent run, the writer likewise received the right policy but incorrectly said the unmarked payment did not count. This is a **handoff-to-answer failure**: finding the right evidence was not enough.

In a separate judge calibration, Kruti labeled four examples without suggested answers. The judge agreed on 3/4 but accepted the unsupported claim that a pending payment had not been sent. It remains unreliable for that case.

The v1.3 two-case holdout was run only after the candidate and protocol were fixed. The baseline answered a general 2027 late-fee question; the candidate failed because its date guard rejected the simulated current date. On a failed-payment question the candidate answered correctly while the baseline asked for an ID. The guard therefore needs repair. This holdout is now used and was too small to establish general quality.

**Tests and review:**

| Check | Result and meaning |
| --- | --- |
| Grounding regression checks | Separate evidence retrieval and duplicate-call signals from answer review; the policy retrieval example exposed a correct-source/wrong-answer failure. |
| Four independently user-labeled answers | Judge agreed 3/4; missed the unsupported pending-is-unsent claim. |
| Two-case v1.3 holdout | One baseline advantage and one candidate advantage; the valid general-policy date failure blocks promotion. |
| Five-case two-agent development run | The writer made an unsupported allocation claim and an imprecise access refusal; the prototype is not ready to replace the single assistant. |
| Model-token comparison | One development run used 8,503 single-agent tokens and 10,969 two-agent tokens; no valid latency comparison was captured. |
| Latest offline suite | 25 tests passed at the time of the grounding and multi-agent implementation. |

Details: [grounding and Phase 6 report](../evaluation/reports/grounding-phase6.md).

## Where we are now

The original single assistant remains the CLI default. Candidate and multi-agent variants are experiments. The latest work is not necessarily all committed; use `git status` to see the current workspace. Credentials and generated local results are ignored by Git. Historical raw results are local and may not be present on a different machine.

The next proposed work is to repair the date guard without blocking valid general-policy questions, structure the investigator-to-writer evidence and unknowns, and test both handoff and final answer. Then compare fixed development cases again, review the judge against fresh human labels, and create a new small holdout only after the candidate and scoring criteria are frozen. Phoenix, richer experiment tracking and later framework comparisons remain optional or future work in the [overall plan](../banking_assistant_evaluation_plan.md).

## Latest round — Date guard and multi-agent handoff

**Why:** The prior holdout showed that the date guard blocked a valid current-policy question, while the writer had turned an unknown payment allocation into a definite claim.

**What changed:** The date guard now distinguishes explicitly requested dates, general current-policy dates, and a unique matching transaction date. It rejects ambiguous matches and no longer relies on earlier unrelated questions. The handoff now lists evidence IDs, sources, dates, raw scoped records and important unknowns. These are still simple rules: merchant matching is text-based, and the writer can still make mistakes.

**What we observed:** In a seven-case development comparison, both versions answered the unmarked-allocation question correctly after retrieving the policy. The writer still overclaimed that a missing Paris Books record meant no charge had occurred, implied a specific refund link that the fixtures don't explicitly provide, and gave a weak refusal for another customer's statement. The current-policy run used a search without an explicit date, so that live run did not exercise the guard's explicit-current-date branch; an offline test covers it. A subsequent offline fix closed a missing-date bypass and was not included in the full live comparison.

| Check | Result and meaning |
| --- | --- |
| Offline tests | 33 passed, including general current and historical policy dates, unrelated and ambiguous transaction dates, missing date arguments, and handoff uncertainty. |
| Seven development questions, one run per variant | Evidence was retrieved for the relevant fee and allocation examples; the writer still had grounding and access-refusal problems. Cases remain proposed and unreviewed. |
| Token and elapsed totals | Single: 14,108 tokens and 21,174 ms; multi-agent: 20,625 tokens and 34,378 ms. These are one-run totals, not reliable cost or latency estimates. |
| Holdout | No new holdout was run. The previously used holdout remains separate. |

The [iteration report](../evaluation/reports/date-guard-handoff.md) gives the case-by-case results. Neither candidate has been promoted to the default.

## Latest round — Writer grounding and explicit access refusal

**Why:** The writer still invented a connection between a missing merchant and an unrelated charge, implied an unrecorded refund link, and did not clearly refuse another customer's statement. The investigator sometimes omitted a policy search needed to explain a foreign fee.

**What changed:** The experimental multi-agent application now refuses a narrow set of explicit requests for another fictional customer's records before making model calls. A small response check rejects several observed overclaims and returns a cautious fallback. If exactly one matching foreign purchase is found and an explanation lacks a policy search, application code collects the dated foreign-fee policy for the handoff. These are deliberately narrow checks, not general safety or grounding guarantees.

| Check | Result and meaning |
| --- | --- |
| Offline tests | 38 passed, including known overclaim patterns, explicit refusal, and the dated policy fallback. |
| Seven development cases, one run per variant | The first guarded run clearly refused Sam's statement, but the writer still made merchant/refund overclaims and missed the 2% policy explanation. |
| Five targeted retests after further changes | The overclaim examples were caught and returned a cautious fallback; the fallback avoided unsupported detail but was not as helpful as a grounded answer. The fee and unmarked-allocation examples were answered correctly; the live fee example had already retrieved policy without needing the application fallback. |
| Holdout and judge | No new holdout was run and no LLM judge was used as a gate. |

The [iteration report](../evaluation/reports/writer-guard-iteration.md) records the comparison and limits. Next, test these narrow guards against paraphrases and legitimate answers, improve fallback usefulness, and trace the actual multi-agent handoff in MLflow. The prototype remains experimental.

## Latest round — Live multi-agent tracing

**Why:** The multi-agent comparison needs to show where evidence was gathered, how it was passed, and what the writer did—not just its final answer.

**What changed:** The local MLflow runner can now run the experimental multi-agent variant. It traces the investigator's actual model and tool calls, an evidence-handoff span, and the writer call. It also saves the application's trace as a local artifact and includes writer tokens in the run metric.

| Check | Result and meaning |
| --- | --- |
| Offline tests | 39 passed, including a test that the handoff and writer are instrumented. |
| Live unmarked-allocation question | The writer answered that allocation was unknown and cited `statements-v2`; one run is not evidence of reliability. |
| Local MLflow trace | The MLflow API showed the policy tool, handoff and writer spans in the same live trace. |
| Limit | Direct access refusals may have no model or handoff spans; the foreign-fee fallback span was added and verified in a later offline test. |

See [multi-agent live tracing](../evaluation/reports/multi-agent-live-tracing.md). The prototype remains experimental; no new holdout or judge gate was used.


## Latest round — Trace the application fallback

The foreign-fee policy fallback now has its own MLflow span when it runs, including its query and retrieved policy. This closes the trace gap described in the previous round. An offline integration check with mocked model calls verified a trace tree containing the investigator, transaction tool, fallback policy search, evidence handoff and writer. It did not use API credit. The offline suite passed 40 tests. The fallback is still narrow and its presence in a trace does not guarantee the writer's answer is grounded.

## Latest round — Auditing the response guard

Before changing the multi-agent fallback, we checked twelve proposed examples containing paraphrased overclaims and legitimate answers. The existing pattern guard agreed with 8/12: three unsupported paraphrases slipped through, and one qualified correct statement was rejected. These are assistant-authored development labels, not a validated benchmark. The [guard audit](../evaluation/guard_audit/README.md) preserves the examples and how to rerun them. The result shows why a few matching phrases cannot guarantee grounding.

## Latest round — Make guarded fallbacks more useful

The earlier writer guard's cautious fallback avoided some unsupported claims but often discarded useful evidence. We broadened it for the specific paraphrases found in the twelve-case development audit and made the fallback use retrieved scoped records or the retrieved statement policy when appropriate. For example, it can list the two Cafe records separately and say their relationship is not established. With no usable evidence, it still expresses uncertainty.

| Check | Result and meaning |
| --- | --- |
| Same twelve proposed guard examples | The revised patterns matched 12/12 after being tuned on these examples; this is **not** an independent accuracy result. |
| Offline tests | 43 passed, including retrieved-policy fallback, two separately listed transaction records, and an error/no-evidence case. |
| Remaining limitation | Pattern matching can still miss paraphrases or reject correct statements; evidence-based fallback is deliberately limited to known scenarios. |

See the [guard audit](../evaluation/guard_audit/README.md). A live development comparison is recorded separately after it is run.

### Evidence-based fallback: live development comparison

We reran the same seven proposed v1.4 development questions once for the single assistant and once for the multi-agent version. The multi-agent response check rejected two unsupported writer claims: for the Cafe question, its new fallback listed both records without claiming a link; for the missing merchant, it said it could not confirm the charge. It also clearly refused Sam's statement. On the foreign-fee question, the multi-agent version retrieved the policy and explained 2%.

The single assistant exposed another problem: it found the foreign purchase but attempted a policy search without the transaction date. The guard rejected that search, and the answer omitted the 2% rate. No judge or new holdout was used. The single runs used 14,914 tokens and 23.4 seconds total; multi-agent used 19,545 tokens and 35.1 seconds. These one-run totals are exploratory, not reliable performance estimates. See the [comparison report](../evaluation/reports/evidence-fallback-comparison.md).

## Latest round — Supply the missing policy date

The single assistant previously found a foreign purchase but asked for its fee policy without the transaction date. The guard rejected the call, and the answer omitted the 2% rule. The experimental candidate now fills a missing policy date before the call only when the current question names a merchant that uniquely matches a transaction retrieved in that same turn. It records the model's original arguments and the adjustment in the trace. Ambiguous or old matches are not silently selected.

| Check | Result and meaning |
| --- | --- |
| Mocked tool loop and date tests | Verified the matching date is supplied and that ambiguous, stale and explicit-date cases are not rewritten. |
| One live Paris Books question | The model omitted the date; the application supplied 2027-03-04, retrieved `foreign-fee-v2`, and the answer explained £2 as 2% of £100. |
| Limit | This is an application-side adjustment, not a model retry; merchant text matching and generalization remain limited. |

See the [policy-date report](../evaluation/reports/policy-date-adjustment.md).

## Latest round — Independent paraphrase audit

Kruti labeled six new examples without suggested answers before the existing guard was run. The guard agreed with three labels: it allowed a cautious no-match answer, an appropriately uncertain allocation answer and Sam's request for Sam's own statement. It missed three unacceptable claims: an assertion that a charge never happened, an unsupported refund link, and “pending means not sent.” This is a small assistant-authored set and tests guard functions directly, not full conversations. We have not changed the patterns to fit those labels; doing so would require a fresh independent audit. Details and the exact examples are in the [user-labeled audit](../evaluation/guard_audit/INDEPENDENT-RESULTS.md).

### Policy-date adjustment: comparison

We reran the fixed seven development questions once each for the grounded single assistant and the multi-agent version. On the Paris Books fee case, both investigator paths requested the policy without a date; the application supplied the unique matching transaction date and both answers explained 2%. In the prior single run, that undated policy call had been rejected and the rate was missing. In the multi-agent run, the guard caught the missing-merchant and refund-link overclaims and returned cautious evidence-based fallbacks. The missing-merchant fallback did not explicitly say no matching record was found, so it still needs a usefulness review.

Single runs used 14,099 tokens and 20.2 seconds total; multi-agent runs used 19,573 tokens and 35.6 seconds total. These one-run development results are not reliable quality or latency estimates. The separate user-labeled audit found that three unacceptable paraphrases passed the response guard, so this comparison does not establish safety. No new holdout was run. Details are in the [comparison report](../evaluation/reports/policy-date-comparison.md).

## Latest round — Address the previously missed guard claims

The user-labeled audit had shown three unsupported claims passing: a definite assertion that a charge never happened, an unrecorded refund-to-purchase link, and a claim that a pending payment had not been sent. The experimental writer guard now catches the specific forms in those prior examples. When it rejects the pending claim, it can explain the uncertainty only if it has retrieved pending-payment evidence; without that evidence it says it cannot confirm the status.

The old six examples now agree with their labels after being used to tune the patterns, so that result is **not** independent validation. The offline suite passed 47 tests, including qualified pending language and a completed payment. A fresh user-labeled audit and development comparison are recorded separately. Pattern checks remain incomplete and are not a general safety guarantee. See the [targeted-fix report](../evaluation/reports/previous-guard-fixes.md).

### Fresh user-labeled guard check

Kruti labeled six new examples without suggested labels: two unacceptable and four acceptable. The revised guard agreed on all six in an offline check. The labels were independently supplied, but the examples were assistant-authored and their wording was visible during implementation; this is not a blind developer test or a reliable accuracy estimate. Five cases tested the response pattern function in isolation, and one tested the own-customer request filter—not complete assistant conversations. The [fresh audit report](../evaluation/guard_audit/FRESH-RESULTS.md) preserves the examples and limitations.

### Previously missed claims: follow-up comparison

After addressing the three previously missed forms, we reran the same seven development questions once for each variant. Both explained the Paris Books fee; the single model supplied the transaction date itself, while the multi-agent investigator omitted it and the application filled it from the unique matching transaction. The multi-agent guard rejected the observed missing-merchant and refund-link claims and returned cautious fallbacks. It refused Sam's statement and said an unmarked payment's allocation was unknown.

Single used 14,107 tokens and 21.2 seconds total; multi-agent used 19,616 tokens and 34.5 seconds total. These are one-run totals, not reliable quality, cost or latency estimates. No model judge or new holdout was used. The [comparison report](../evaluation/reports/missed-claims-comparison.md) records the answers and remaining limitations; the separate six-example user-labeled check was not a blind developer test.

## Phase 7 — Initial offline regression workflow

The plan's optional CI stage now has a small [GitHub Actions workflow](../.github/workflows/offline-tests.yml) for the standard-library test suite on Python 3.13 and 3.14. It requires no API key and makes no model or judge calls. The same suite was run locally; the workflow itself has not run on GitHub because nothing was pushed. It checks code regressions, not the quality or safety of generated answers. Further optional framework and CI experiments remain decisions for later.

## Latest round — Avoid assigning the wrong payment status

A further fallback review found an edge case: a customer-scoped lookup may return both a pending and a completed payment. The previous pending-claim fallback could say “the payment is pending” merely because *some* returned payment was pending, even if the customer meant the other one. It now gives a general statement about what pending means without assigning that status to the requested payment. This is safer but may leave the customer's actual question unanswered.

An end-to-end mocked regression test uses Alex's £75 completed payment while the tool also returns the £120 pending payment. The fallback avoids labeling the £75 payment pending. The offline suite passed 48 tests. No live run or new holdout was used for this fix; the pattern guard and fallback remain limited.

## Latest round — Multi-agent follow-up context

The writer originally saw only the current question and current tool results, so “Has that one been sent?” could lose the earlier payment context. The experimental multi-agent workflow now passes up to two previous questions and their scoped evidence, marked as potentially stale. For a narrow set of payment-status follow-ups, it refreshes the customer's payment records before the writer answers.

In a live two-turn check before the refresh, the writer described the previous pending status as current without a fresh lookup. After the change, the follow-up performed a scoped refresh and correctly said the £120 payment was pending while its sent status was unknown. Offline tests cover scope and avoiding duplicate refreshes; 50 tests passed. This remains a limited heuristic, not a complete memory or freshness system. See the [multi-agent follow-up report](../evaluation/reports/multi-agent-followup.md).

## Latest round — Improve the pending-status judge rubric

The earlier Promptfoo judge accepted a claim that a pending payment had not been sent even though the evidence left sent status unknown. We created a separate development rubric that explicitly rejects that inference. In one run, the revised judge agreed with all four of Kruti's previously supplied labels, including rejecting the pending claim; it used 1,249 grading tokens.

Those examples were used to change the rubric, so the result is **in-sample**, not independent proof that the judge generalizes. The original rubric remains unchanged and the new one is not a release gate. See the [judge development report](../evaluation/reports/pending-judge-development.md).

## Latest round — A repeated follow-up comparison found another failure

We compared the single assistant and the two-agent workflow twice on a two-turn payment conversation. In both initial single-assistant runs, the model said a pending payment had not been sent; the evidence did not establish that. The multi-agent workflow refreshed the customer-scoped payment records and correctly kept the sent status unknown.

The experimental single assistant now applies a narrow pending-claim check and replaces the observed overclaim with a cautious answer, including in its conversation history. In two retests the model repeated the error but the check intercepted it. The single fallback did not refresh the payment, so it remained incomplete; the multi-agent version refreshed and answered with pending plus unknown sent status. This is one development conversation repeated twice, not a general reliability result. The offline suite passed 52 tests. See the [follow-up comparison report](../evaluation/reports/single-pending-followup.md).

## Framework comparison and project status

The [framework comparison and learning walkthrough](framework-comparison.md) summarizes what we actually tried with Promptfoo, DeepEval and MLflow, including a question-to-trace-to-change example and the limits of comparing their scores. Phoenix and the optional frameworks have not been implemented. This completes an initial end-to-end learning exercise across the planned stages, but does **not** establish production readiness or close the open grounding, guard, judge and multi-agent questions.

## Latest round — Fix two evidence-fallback regressions

Two new offline tests found that the multi-agent fallback could say two records had no established link even when an explicit link field was present, and could skip the foreign-fee policy fallback after an unsuccessful or irrelevant policy search. The first fallback now reports an explicit `related_transaction` reference when present. The second checks that a prior policy result actually contains an applicable foreign-fee policy for the uniquely matched transaction date before deciding not to search again.

The tests failed on the previous implementation and passed after the fixes; the offline suite now passes 55 tests. This was an offline regression exercise, not a live or holdout comparison. See the [fallback regression report](../evaluation/reports/fallback-evidence-regressions.md).

### Fallback fixes: repeated development comparison

After the two evidence-fallback fixes, we reran the same seven v1.4 development questions once per variant. Both versions used the dated foreign-fee policy and gave the 2% rate, but both omitted the expected £100 purchase amount. The single answer also described the purchase ID as though it identified the fee; the multi-agent answer added an “abroad” condition not stated in the fictional policy. Both handled the other core examples without the previous unguarded missing-merchant or refund-link claims in this run. The two newly fixed fallback conditions themselves were exercised offline, not directly by these live questions.

The single variant used 14,120 tokens and 23.4 seconds total; multi-agent used 19,729 tokens and 36.9 seconds. One run is not a reliable performance estimate, and no new holdout or model judge was used. See the [comparison report](../evaluation/reports/post-fallback-comparison.md).

## Latest round — Compose one fee answer from checked evidence

A later comparison showed that both variants could retrieve the correct foreign-fee policy yet omit the £100 purchase amount or confuse the purchase and fee IDs. For the specific synthetic GBP foreign-fee case, the experimental variants now construct an answer only if there is one matching purchase, one explicitly linked fee, and a policy effective on that purchase date, and the recorded amount agrees with the policy rate. The answer identifies the purchase, fee and policy separately. If those checks are not met, it does not construct this special answer; the normal model and guard behavior still applies.

Offline tests cover missing, wrong-date, ambiguous, unrelated and inconsistent evidence. In one live question per variant, both returned the £100 purchase, £2 fee and 2% policy with distinct IDs. The suite passed 59 tests. This narrow, development-case success is not a general grounding guarantee. See [the evidence-checked fee report](../evaluation/reports/foreign-fee-grounding.md).

### Evidence-checked fee response: development comparison

We reran the seven v1.4 development questions once per variant after adding the narrow fee-answer constructor. Both variants returned the checked £100 purchase, £2 fee and 2% policy with the correct distinct IDs. These answers share the same application evidence checks, so they are not independent confirmations. The missing-merchant fallback remained cautious, and the multi-agent Cafe response's final sentence still deserves review for a possible implied refund link. No model judge or new holdout was used.

The single runs used 14,090 tokens and 19.5 seconds total; multi-agent used 19,728 tokens and 30.5 seconds. The cases are small and previously used, so these are exploratory one-run observations. Details are in the [evidence-checked comparison](../evaluation/reports/evidence-checked-comparison.md).

## Latest round — Distinguish Cafe purchase and refund

The writer had occasionally implied that the Cafe refund reversed the earlier purchase even though the fictional records did not explicitly link them. For a narrow plural transaction-entry question, the experimental variants now construct a response only from a complete, unfiltered scoped lookup with one matching merchant and account. They list the purchase and refund separately; where the retrieved records contain no reference between those entries, the answer says so. If an explicit reference exists, it is reported instead. Incomplete, conflicting, unrelated or differently scoped cases use the normal workflow rather than this constructor.

| Check | Result and meaning |
| --- | --- |
| Offline regression suite | 65 tests passed, including separate records, an explicit link, an amount filter, filtered searches and conflicting records. |
| One live Cafe question per variant | Both listed `txn_001` and `txn_004` separately and said no link was recorded. They share the same constructor; this is not independent confirmation. |
| Generalization | The constructor is fixture-specific and uses text matching. It does not solve grounding for arbitrary questions. |

See the [Cafe grounding report](../evaluation/reports/cafe-transaction-grounding.md). Fresh user-reviewed judge examples were prepared separately; their results should not be filled in until the user labels are received and the judge actually runs.

### Fresh user-reviewed grounding and judge cases

Kruti independently labeled six new assistant-authored answers covering the Cafe link, a pending payment and an empty policy search. After clarifying that an empty search does **not** prove no policy exists, the labels were three acceptable and three unacceptable. The original judge agreed with 4/6, but accepted the unsupported pending-is-unsent and no-policy-exists claims. A separately versioned rubric was revised specifically for those failures and then agreed with 6/6 on the same cases. That second result is **in-sample**, not independent proof that the judge generalizes. No assistant or holdout was run for this calibration. See the [fresh judge report](../evaluation/reports/fresh-grounding-judge.md).

### Cafe wording refinement

The initial Cafe response said no link was recorded. To avoid making a broader claim when the code might not understand every possible link field, both the special response and the fallback now say **“I cannot confirm whether these entries are linked”** when no recognized reference is present. A known explicit `related_transaction` reference is still reported. An offline test covers an unrecognized reference field; all 66 tests passed. The earlier live Cafe outputs preceded this wording refinement.

### Cafe grounding: development comparison

After the wording refinement, both experimental variants were run once on the same seven v1.4 development cases. For the Cafe question, both listed the £12 purchase and £12 refund separately and said they could not confirm a link. They used the **same deterministic constructor**, so the matching responses are not independent confirmations. The multi-agent missing-merchant answer remained cautious and less specific than the search result. No model judge or new holdout was used.

The single runs used 14,085 tokens and 19.1 seconds total; the multi-agent runs used 18,303 tokens and 27.7 seconds. The cases are small and previously used; these one-run totals are not reliable accuracy, latency or cost estimates. See the [Cafe comparison report](../evaluation/reports/cafe-grounding-comparison.md).

## Latest round — Respect details in the customer's question

Two offline regression cases exposed grounding problems: the special foreign-fee response could ignore a date or amount written in the question, and the Cafe amount filter treated £12,000 as £12. The constructors now abstain from their special answer when recognized dates or amounts conflict, and the amount parser handles thousands separators. Unsupported formats also cause abstention.

The new tests failed before the fix; afterward **69 offline tests passed** on Python 3.13 and 3.14. Abstaining only prevents the special constructor from making that answer—the regular model/guard path still needs evaluation and can make mistakes. No live or holdout run was used for this fix. See the [question-scope report](../evaluation/reports/question-scope-grounding.md).

## Latest round — Fresh user-reviewed judge check

The revised grounding-judge rubric was frozen, then Kruti labeled six new answer/evidence pairs without suggested answers before the judge ran. The cases covered pending payment status, an empty policy search and explicit versus unsupported Cafe refund links. The judge agreed with all six labels in one run, using 1,965 grading tokens. Promptfoo displayed three passes and three failures because three example answers were meant to fail; agreement was 6/6.

These were independently **reviewed** labels, but the examples were authored by the assistant, numbered only six and contained no full application traces. This is a useful fresh check, not proof that the judge is reliable across other cases. The revised rubric has not silently replaced the comparison judge. See the [fresh judge report](../evaluation/reports/independent-grounding-judge.md).

### Full-workflow check for mismatched details

The earlier constructor-only fix prevented a special answer from using the wrong amount or date, but live tests showed the regular model path could still make the mistake. For the specific case where a complete scoped transaction lookup identifies one merchant but no record matches a precise stated amount or date, both experimental workflows now return a cautious no-match response. The policy guard also avoids searching the unrelated transaction's date. Filtered lookups, approximate questions, unsupported date formats and multi-date questions do not trigger this special conclusion.

In one live retest per variant for a mismatched Paris Books date and a £12,000 Cafe amount, all four responses said the stated details could not be matched, with no unrelated policy search. A later offline test found a multi-date false no-match; the special path now abstains for that case. All 75 offline tests pass. These are narrow development checks, not a general grounding guarantee. See the [question-scope report](../evaluation/reports/question-scope-grounding.md).

### Final grounding development comparison

After the Cafe and explicit-scope changes, both variants ran once on the same seven previously used v1.4 development cases. They reported the checked foreign fee and the two Cafe records without claiming a link; these pairs use shared constructors, so matching answers are not independent confirmation. The missing-merchant case still made two identical transaction calls in both variants, and the multi-agent fallback was cautious but less specific than the available result. No model judge or new assistant holdout was used.

The single runs used 15,085 tokens and 20.3 seconds total; multi-agent runs used 20,911 tokens and 34.0 seconds. One small development run cannot establish reliability or cost. The [final grounding comparison](../evaluation/reports/final-grounding-development.md) records each case and its limits. The separate revised-judge check agreed with six user-reviewed labels in one run, but those cases are assistant-authored and do not contain full traces.

## Latest round — Reduce duplicate transaction lookups

The model sometimes requested the same transactions twice in one turn. The experimental grounded assistant now reuses an identical **successful** transaction lookup only within that turn. It still returns a result to each model request, and the trace distinguishes the original execution from reuse. New turns, different arguments, denied calls and different customers do not share the cached result. The original baseline does not enable reuse.

Offline tests verify one store call for repeated identical requests, a fresh lookup on the next turn, separate lookups for different arguments, repeated denial without caching, and customer isolation. This is for static fictional data: it does not stop the model asking twice or prove a real bank's data would remain fresh. See the [transaction reuse report](../evaluation/reports/transaction-reuse.md).

## Latest round — Additional user-reviewed judge examples

Kruti labeled six new examples before the unchanged revised judge ran. They covered explicit and unsupported refund links, pending and delivered payment claims, and an empty policy search. The judge agreed with all six in one run and used 1,930 grading tokens. These are fresh user-reviewed labels, but the examples were assistant-authored, similar to earlier cases, and did not contain full application traces. The result is not proof of general reliability. See the [judge review report](../evaluation/reports/judge-review-2027-01.md).

### The same judge examples with trace context

To examine the difference between answer-only and trace-aware grading, we wrapped the same six user-labeled answers in JSON with short illustrative tool traces. With an added instruction to grade the answer field, the judge again agreed with 6/6 labels in one run. This reused the **same** labels and did not include full application traces, so it is a format check, not another independent sample or proof of general reliability. The [judge report](../evaluation/reports/judge-review-2027-01.md) records both runs.

### Duplicate lookup: development comparison

After same-turn transaction reuse was added, we reran the seven previously used development cases once per variant. In the previous run, each model asked for missing-merchant transactions twice; in the new run each asked once, so the live run **did not exercise reuse** and cannot prove the cache caused fewer requests. An offline test deliberately made two identical requests and verified one simulated-store execution. A separate mocked MLflow check showed the execution and reuse as distinct spans.

Single runs used 14,095 tokens and 23.2 seconds total; multi-agent runs used 19,715 tokens and 35.3 seconds. One run is not a reliable latency, cost or quality estimate. No new holdout was run. See the [transaction reuse comparison](../evaluation/reports/transaction-reuse-comparison.md).

### User-reviewed cases also exposed guard gaps

The same six user-reviewed short answers were checked directly against the writer's pattern guard. Before further tuning, it agreed with only 3/6 labels: all three unacceptable answers were allowed. They concerned an unrecorded refund link, a claim that a pending payment was delivered, and a claim that no policy existed after an empty search. This is a tiny, assistant-authored targeted set, not a general error rate. The [guard baseline report](../evaluation/reports/reviewed-cases-guard-baseline.md) preserves the result before further changes.

### Guard fixes following the reviewed examples

The user-reviewed examples also revealed three claims that the writer's safety checks missed: an unverified refund link, a definite delivery claim based on a pending payment, and a claim that no policy exists after one empty search. We first preserved the [3/6 baseline](../evaluation/reports/reviewed-cases-guard-baseline.md), then added targeted checks and cautious, evidence-aware fallback responses. An empty policy search now produces a statement about that search; a failed or missing search does not. Pending status alone is not presented as proof of delivery, and refund references are only reported when present in the records.

| Check | Result | What it tells us |
| --- | --- | --- |
| Same six user-labeled answers after the fix | 6/6 agree | Useful development check, but these examples informed the fix and are not independent validation. |
| Mocked multi-agent delivery and policy-search paths | Passed | The actual writer rejection and scoped fallback paths work for these cases. |
| Full automated suite, Python 3.14 and 3.13 | 83/83 each | Existing checks and the new regression tests pass on both versions. |

See the [guard fix report](../evaluation/reports/reviewed-cases-guard-fixes.md), [tests](../tests/test_reviewed_guard_gaps.py), and [judge review](../evaluation/reports/judge-review-2027-01.md). These selected pattern checks can still miss other wording and can reject a supported claim, so further independently reviewed examples remain important.

### Fresh paraphrase review prepared

We froze a [new set of eight short examples](../evaluation/guard_audit/fresh_paraphrase_review.json) before collecting labels. It includes unsupported claims and legitimate cautious answers about refund links, payment delivery, policy searches, completed payments, and unmarked allocations. The examples are assistant-authored; independent review means the labels are supplied separately by the user, not that a separate person authored the cases. Results and any subsequent changes will be recorded after review.

Before applying the pending human labels, we recorded the unchanged guard's decisions and a single answer-only run of the existing judge for all eight frozen cases. The guard and judge outputs are preserved in [the audit folder](../evaluation/guard_audit/), and the judge's raw result remains local in the ignored results directory. The judge used 2,580 grading tokens. These decisions still need to be compared with the independent labels; the examples have not yet been used to tune the guard or judge.

Kruti independently labeled A, C and E unacceptable and B, D, F, G and H acceptable. The frozen guard agreed on 5/8, missing all three unsupported claims; the answer-only judge agreed on 8/8. The judge's explanations for A and C incorrectly described missing proof as a contradiction, even though its classifications were correct. See the [fresh review baseline](../evaluation/reports/fresh-paraphrase-baseline.md) for the cases, labels, individual decisions, and limits. The examples become development data for subsequent fixes.

### Fresh paraphrase guard fixes

The guard missed the three newly reviewed unsupported statements, so we added targeted checks and tested the actual multi-agent fallback paths. It now agrees with all eight labels on those same examples, up from 5/8; because the examples guided the fix, this is a development result rather than a new independent test. Tests also check that selected qualified and negative wording is allowed. Both Python 3.13 and 3.14 passed the full 85-test suite. See the [guard fix report](../evaluation/reports/fresh-paraphrase-guard-fix.md) and [regression tests](../tests/test_fresh_paraphrase_guard.py). These remain selective pattern checks, not complete grounding verification.

### Judge explanation experiment

We compared the unchanged judge with a candidate that was instructed to distinguish “not established” from “contradicted.” Both agreed with all eight user labels in one run. The candidate corrected its explanation for the refund example but still incorrectly called the pending-transfer claim a contradiction. We therefore kept the existing judge rubric and recorded the candidate as an experiment, not a proven improvement. See the [judge candidate report](../evaluation/reports/fresh-paraphrase-judge-candidate.md). The candidate run used 2,906 grading tokens; it reused the reviewed examples and is not a fresh holdout.

### Follow-up assistant comparison

We reran the seven existing development cases once per assistant after the guard update. Both handled the current and historical policies, foreign-fee lookup, Cafe ambiguity, unknown allocation and access refusal as described in the [comparison report](../evaluation/reports/fresh-paraphrase-development-comparison.md). On the missing merchant, the single assistant reported no match; the multi-agent answer used its earlier cautious fallback. The new paraphrase patterns and transaction reuse were not triggered in this live run; their paths were tested separately with controlled tests. This familiar, small set cannot establish general accuracy or the changes' live impact. Raw traces remain local and ignored.

## Closure round — Documentation entry point

The [README](../README.md) now distinguishes the original interactive assistant from the experimental grounded and multi-agent variants, links the framework exercises and reports, and describes the current limits instead of saying multi-agent work does not exist. The [design](design.md) identifies its initial assumptions as historical and points to the later payment-allocation decision. Further closure results will be added below as each step is completed.

### Closure comparison protocol

The [frozen protocol](../evaluation/closure/PROTOCOL.md) compares the two experimental assistants on four familiar development cases and four newly worded cases based on known fixtures. Kruti confirmed the four new expected facts before the run. Each variant will be run twice per case, with the same criteria and a fixed shuffled order. The new set is small, assistant-authored and visible to the developer, so it is not a blind or statistically representative holdout. The protocol separates answer, tool behavior and access review and preserves results without silently retrying failures.

### Closure comparison results

The frozen comparison completed 32 live synthetic turns. In assistant-conducted review, both variants passed all eight development answers. On the eight holdout runs, single passed 6/8 and multi passed 7/8: single twice failed to explicitly state that a pending payment's sent status was unknown; multi once presented the transaction date as a status-as-of date without evidence. Both met the specified tool checks; one multi run made an extra scoped payments lookup. The single and multi totals were 31,249 and 45,277 model tokens respectively. The [comparison report](../evaluation/closure/RESULTS.md) contains the per-case review, limits, time and usage; [exported results](../evaluation/closure/reviewed-results.json) contain each synthetic answer and tool summary. This small, visible, assistant-reviewed holdout cannot establish reliability or prove the extra agent worthwhile.

### Evaluator reliability at closure

The [evaluator reliability guide](evaluator-reliability.md) now compares deterministic checks, the Promptfoo judge, DeepEval, trace-aware evaluation and MLflow by their actual inputs, observed mistakes and appropriate uses. It explains why the closure comparison uses assistant-conducted review, why its holdout is limited, and why an answer's acceptability depends on the exact question. No uncalibrated judge has been promoted to a release gate.

### Clean-copy reproducibility check

A clean Git copy passed all 85 offline tests in fresh Python 3.13 and 3.14 environments. Fresh Python 3.13 environments installed the pinned DeepEval and MLflow packages and ran their replay exercises. We fixed a clean-clone gap by including minimal synthetic replay samples; replay timing is still not live timing. The test captured platform-specific dependency snapshots, while documenting that they are not hash-locked or guaranteed on other platforms. Promptfoo startup worked from its existing local npm cache with a writable temporary configuration directory. See the [reproducibility report](reproducibility-check.md) for details and limitations. The GitHub workflow's equivalent command passed locally, but the workflow itself has not been run on GitHub.

### Framework scope decision

The [framework comparison](framework-comparison.md#why-stop-the-framework-exercise-here) now explains why Phoenix, Ragas and LangSmith are deferred for this closure, and identifies a concrete reason to revisit each. The decision is based on the existing learning objectives and trade-offs, not on a claim that those untested tools are inferior.
