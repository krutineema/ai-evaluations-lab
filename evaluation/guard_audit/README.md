# Response-guard audit

The examples are assistant-authored proposed labels, not independently validated. Run `python3 evaluation/guard_audit/audit.py` to compare them with the current pattern check. An overclaim can pass when phrased differently, and a legitimate qualified statement can be rejected. This audit is a development set, not a safety benchmark or holdout.

Before the current round's changes, the guard agreed with 8/12 proposed labels: it missed three unsupported paraphrases (no charge ever occurred, a refund reverses an earlier purchase, and an unmarked payment contributes nothing) and rejected one acceptable qualified answer (“does not count automatically; its allocation is unknown”). This baseline is preserved in the walkthrough; rerunning the script evaluates the current code, not the old version.
