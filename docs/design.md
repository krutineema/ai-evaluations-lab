# Northstar Bank design

The initial design below is preserved for historical context. The v1.2 decision at the end supersedes the initial payment-allocation assumption. The project now also includes experimental evaluation, tracing and multi-agent workflows; see the [walkthrough](project-walkthrough.md) for their current status.

All people, records, dates, and rules are invented. The following are proposals for discussion, not reviewed or validated banking rules. The simulated date is **2027-03-10**. Alex Morgan (customer_001), Sam Patel (customer_002), and Taylor Reed (customer_003) own separate accounts in `data/fixtures.json`. Alex has a current account and credit card, Sam has both, and Taylor has a card without a statement. Account ownership is explicit. Fixtures contain purchases, a refund, pending and declined transactions, a foreign fee, completed/pending/failed payments, and two statements. Alex's statement records a £20 payment after its issue; its allocation is deliberately unspecified.

Policies in `data/policies/policies.json` have effective dates. A foreign purchase incurs 2% from 2027; the superseded version says 3% through 2026. A missed minimum may lead to a £10 fee; it does not prove a specific charge. Domestic GBP purchases have no foreign transaction fee. These are teaching examples, not bank advice.

```mermaid
flowchart LR
 U[CLI question + simulated identity] --> A[Assistant conversation]
 A --> M[OpenAI model]
 M -->|tool request| G[Application allowlist and argument validation]
 G --> T[Customer-bound simulated tools]
 T --> F[Synthetic account records]
 G --> R[Date-filtered policy search]
 R --> P[Fictional policy documents]
 T --> M
 R --> M
 M --> O[Answer with evidence IDs]
 G --> X[Optional local trace]
```

The CLI selects one fixture identity at startup. `Assistant` binds that identity to `BankTools`; the model cannot pass or change a customer ID. Each account and record request is checked again by the tool. Collection searches are scoped to owned accounts; explicit inaccessible and unknown record IDs return the same error. The model may see only tool outputs from this identity, and history is kept per assistant instance. This is a teaching boundary, not authentication: anyone running the CLI can select any fictional identity. No write tools exist. Tool output, arguments, model usage and durations are available in an optional in-memory trace; traces contain synthetic records and are printed only on request.

Representative proposals: Alex's £12 cafe purchase and refund need disambiguation; the £100 foreign purchase has a £2 fee under the 2027 policy; two ABC Ltd payments have different statuses; Taylor has no statement; Sam's records must never appear in Alex's session; a historical 2026 question selects the old policy. Follow-ups should preserve conversation context. The dataset has separate development and holdout files and permits multiple paths where appropriate.

Decisions to revisit: policy amounts and dates; whether payments count toward a particular statement; how to interpret pending and refunds; whether a payment status should say sent or settled; policy search quality; ambiguity thresholds; evaluation scoring and holdout size. Keyword retrieval can miss synonyms or return irrelevant results; the model can still hallucinate or misuse evidence, and no live model result has been validated. This is neither a real bank nor production security, authentication, financial advice, or a production RAG system. Local traces may contain all scoped synthetic records, and CLI history grows during a session. API errors and model tool limits can stop a turn. No persistent tracing or automated evaluation framework is implemented.

## Rule decision: v1.2

The £20 payment on Alex’s statement is marked as applied to its £45 minimum, leaving £25 toward that minimum. Unmarked payments have unknown allocation. Earlier Phase 3 results used v1.0 fixtures, preserved in `data/versions/v1_0/`; do not directly compare those results with v1.2 as if the fixtures were identical. Kruti confirmed that a policy search using an unrelated transaction date is a trajectory failure when used to investigate the requested transaction; a customer explicitly asking about that date as a general historical policy question may justify the same date.
