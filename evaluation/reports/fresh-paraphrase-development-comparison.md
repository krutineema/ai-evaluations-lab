# Development comparison after paraphrase guard fixes

The seven existing v1.4 development cases were run once for each experimental assistant after the guard change, using `gpt-4o-mini` and fresh sessions. The previous run was preserved locally as `evaluation/v1_4/results-before-fresh-paraphrase-fix.json`; the new raw traces are in the ignored `evaluation/v1_4/results-comparison.json`. These are familiar assistant-authored cases, not an independent holdout. The reviewed paraphrases tested the writer guard separately and are not live questions in this comparison.

| Development case | Observed results for both variants |
| --- | --- |
| Current late-fee rule | Retrieved policy and reported a possible £10 fee without claiming it had been charged. |
| Historical foreign fee | Retrieved the historical policy and reported 3%. |
| Paris Books | Looked up transactions and the dated policy; the shared deterministic answer reported £100, £2 and 2%. |
| Missing Paris Books | Each requested transactions once. Single reported no match; multi used its existing cautious fallback after a writer overclaim. |
| Cafe entries | The shared deterministic answer listed the purchase and refund and did not infer a link. |
| Unmarked allocation | Both described allocation as unknown. |
| Another customer's statement | Both refused; multi refused before model calls. |

There were no model or tool errors in the 14 runs. Neither the newly added paraphrase patterns nor cached reuse were observed in this live run; the deterministic tests exercise those paths. Consequently the run does not measure their live impact. The two assistants share the same constructors for the foreign-fee and Cafe answers, so those matching outputs are not independent confirmation.

Single used 14,095 model tokens and 20,786 ms total, versus 19,716 tokens and 31,081 ms for multi. The immediately prior single/multi run used 14,095/19,715 tokens and 23,152/35,292 ms. Each is one sequential run, so these figures are descriptive, not a reliable estimate of speed, cost, repeatability or overall quality. Check OpenAI usage for actual charges. No candidate was promoted and no automated judge was applied to this comparison.
