# Response-guard audit

The examples are assistant-authored proposed labels, not independently validated. Run `python3 evaluation/guard_audit/audit.py` to compare them with the current pattern check. An overclaim can pass when phrased differently, and a legitimate qualified statement can be rejected. This audit is a development set, not a safety benchmark or holdout.

Before the current round's changes, the guard agreed with 8/12 proposed labels: it missed three unsupported paraphrases (no charge ever occurred, a refund reverses an earlier purchase, and an unmarked payment contributes nothing) and rejected one acceptable qualified answer (“does not count automatically; its allocation is unknown”). This baseline is preserved in the walkthrough; rerunning the script evaluates the current code, not the old version.

After the targeted changes, the patterns matched all 12 of these same development examples. This is an in-sample result: the patterns were changed in response to these cases, and other paraphrases or contexts can still be missed or incorrectly rejected. A fallback is now assembled from selected scoped evidence when possible; it reports only recorded entries and explicitly avoids inferring their relationship. If the needed evidence is missing or a lookup fails, it still says the details cannot be confirmed.

A separate six-case audit was labeled by Kruti without suggested labels before the guard was run. See [independent results](INDEPENDENT-RESULTS.md): the guard agreed with 3/6 and missed all three unacceptable paraphrases. The examples were assistant-authored and the set is tiny; do not tune against it and still call it independent.
