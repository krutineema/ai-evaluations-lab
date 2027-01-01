# Fallback evidence regressions

Two offline tests exposed problems in the experimental multi-agent workflow:

1. The refund fallback always said the available records did not establish a link, even when one of the returned records explicitly had a `related_transaction` reference to the other. It now reports an explicit reference when one is present, and does not claim the records lack a link in that case. It does not infer a relationship when the field is absent.
2. The foreign-fee fallback previously skipped collection after *any* policy search, including a denied search or one returning an unrelated late-fee document. It now treats a prior search as sufficient only if it used the uniquely matched purchase date and returned a foreign-fee policy effective on that date. Otherwise the application performs the scoped dated lookup. A successful sufficient search is not repeated.

Both are narrow simulated-data fixes. Tool evidence is still not proof that a model's final answer is correct, merchant matching is heuristic, and a cautious fallback can be incomplete. No live model calls or holdout cases were used for this step. The offline suite passed 55 tests after the fixes. The first run of the new tests failed on the old behavior; the rerun passed after the changes.
