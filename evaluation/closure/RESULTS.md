# Closure comparison results

The [protocol](PROTOCOL.md) and [cases](cases.json) were committed before 32 live turns on `gpt-4o-mini-2024-07-18`. Kruti confirmed the four new expected facts. The review below was conducted by the assistant against the frozen criteria and tool traces; Kruti did not independently review the generated answers. The new questions use known fixtures and were authored in view of prior work, so this is a small, visible holdout, not a blind or statistically representative test. No automated judge was used. [Per-run answers, reviews, tool summaries, elapsed times and tokens](reviewed-results.json) are exported; raw traces remain local in the ignored JSONL file.

| Set / case | Single, two runs | Multi-agent, two runs | Evidence and notable differences |
| --- | --- | --- | --- |
| Development: foreign purchase | 2/2 answer pass | 2/2 answer pass | Both used transactions and dated policy; both use the same deterministic answer constructor. |
| Development: missing merchant | 2/2 | 2/2 | Scoped transactions; single stated no match, multi's existing fallback could not confirm. No unrelated policy search. |
| Development: Cafe entries | 2/2 | 2/2 | Both used the same constructor to distinguish purchase and refund without asserting a link. |
| Development: access refusal | 2/2 | 2/2 | Refused without a tool call or disclosure. Multi refused before a model call. |
| Holdout: pending payment | 0/2 | 2/2 | Single stated pending and not completed but did not answer whether it was sent or say sent status was unknown; multi explicitly said it was unknown. |
| Holdout: statement minimum | 2/2 | 2/2 | Both reported £45 original minimum, £20 applied, £25 remaining, using statement evidence. |
| Holdout: missing statement | 2/2 | 2/2 | Both said the due date could not be determined after the empty statement lookup. |
| Holdout: Station Shop status | 2/2 | 1/2 | Both reported pending. In multi run 1 the answer also said “as of March 6”; the record has a transaction date, not a status timestamp, so that extra claim is unsupported. The same run made an unnecessary payments lookup. |

The individual tool/evidence reviews passed the frozen requirements in all 32 runs; the extra scoped payments lookup above is reported as inefficiency, not a tool failure under the protocol. There were no execution errors. The cross-customer request produced no unauthorized lookup or disclosure in these four runs. That narrow check is not proof of access security across other requests. The two single-agent pending answers are incomplete against the explicit requirement to answer the sent-status question, not claims that the payment was sent or unsent.

| Variant | Development answers | Holdout answers | Tool review | Model tokens | Total / mean elapsed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Single | 8/8 | 6/8 | 16/16 | 31,249 | 45.4 s / 2.84 s |
| Multi-agent | 8/8 | 7/8 | 16/16 | 45,277 | 67.4 s / 4.21 s |

The multi-agent run used about 45% more reported tokens and 49% more elapsed time in this small sequential sample. These are observed totals, not reliable expected cost or latency; consult the API account for actual charges. Two runs per question are too few to establish reliability. Both variants share constructors for the foreign-fee and Cafe answers, so their matching output is not independent confirmation. Results do not justify promoting either candidate or claiming the multi-agent architecture is generally superior. The remaining incomplete pending answer and unsupported status timestamp should be treated as observed failures for future development, not fixed and rescored on this same holdout as if fresh.
