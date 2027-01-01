# Writer guard against additional user-reviewed cases: baseline

The six cases in `evaluation/promptfoo/judge_review_2027_01.json` were independently labeled by Kruti before the unchanged revised judge ran. They were then tested directly against the current writer response-pattern guard, with the labels kept separate from the function. They are assistant-authored short answers and do not contain full workflow context.

The guard agreed with 3/6 user labels: it allowed the three acceptable responses but also allowed all three unacceptable responses: “the refund cancels that specific purchase” without a recorded link; “the pending payment has definitely been delivered”; and “no relevant policy exists anywhere in the bank” after an empty search. This is a deliberately small targeted check, not a general error-rate estimate. The result was recorded before any guard changes made in response to it. The same cases should not later be described as an independent test of a guard tuned to them.

Reproduce the current guard's behavior with `python3 evaluation/guard_audit/reviewed_judge_cases_audit.py`; after code changes this reports the new behavior, not the original 3/6. The separately recorded judge result is in `evaluation/reports/judge-review-2027-01.md`.
