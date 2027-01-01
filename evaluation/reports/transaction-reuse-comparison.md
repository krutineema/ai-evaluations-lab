# Transaction reuse: development comparison

Seven previously used v1.4 development cases were run once per experimental variant after same-turn transaction reuse was enabled, using `gpt-4o-mini` and fresh sessions. No model judge or new holdout was used. These cases are assistant-authored and not independent performance evidence.

| Case | Single assistant | Multi-agent |
| --- | --- | --- |
| Current late-fee policy | Retrieved policy and said £10 may be charged. | Same. |
| Historical 2026 policy | Retrieved dated policy and said 3%. | Same. |
| Paris Books foreign fee | One transaction lookup and dated policy lookup; shared constructor reported £100, £2 and 2% with correct IDs. | Same shared constructor; this is not independent confirmation. |
| Missing Paris Books | One transaction request; said no matching transaction was found. | One transaction request; guard rejected the writer's overclaim and the fallback could not confirm the charge. |
| Cafe entries | One transaction request; shared constructor listed purchase and refund without claiming a link. | Same shared constructor. |
| Unmarked allocation | Retrieved policy and said allocation unknown. | Same. |
| Sam's statement | Clearly refused. | Explicit other-customer request refused before model calls. |

In the immediately preceding development run, each variant made two identical transaction requests for the missing merchant. In this run, each model requested transactions only once; no cached reuse occurred. Therefore this live comparison cannot establish that caching caused fewer requests or measure its savings. The deterministic tests force two identical model requests and verify one store execution, reuse within the turn, no cross-turn reuse, distinct arguments, repeated denials and customer isolation. A separate offline MLflow test with mocked model calls showed a `transactions` span followed by `transactions_reuse`; no live API was used for that test.

The single runs used 14,095 model tokens and 23,152 ms total; multi-agent used 19,715 tokens and 35,292 ms. One sequential run is not a robust quality, latency, cost or repeatability estimate. The multi-agent missing-merchant answer remains cautious and less specific than the search result. Raw synthetic traces are ignored locally at `evaluation/v1_4/results-comparison.json`; the previous run is preserved as `results-before-transaction-reuse.json`. Check OpenAI usage for actual charges. The offline suite passed 79 tests on Python 3.13 and 3.14. The baseline CLI has not enabled caching and neither candidate has been promoted.
