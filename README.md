# Northstar Bank: evaluation learning lab

A fictional, read-only banking assistant and evaluation learning lab. See the [project walkthrough](docs/project-walkthrough.md) for the phase-by-phase story, results and open issues. All customers, transactions, policies and dates are invented. No real banking integration exists. The [project plan](banking_assistant_evaluation_plan.md) is preserved; the [design](docs/design.md) records decisions, architecture, scenarios and limitations.

## Explore the project

- [Project walkthrough](docs/project-walkthrough.md): the phase-by-phase story, checks, observed failures and fixes.
- [Framework comparison](docs/framework-comparison.md) and [evaluator reliability](docs/evaluator-reliability.md): what each check can and cannot establish.
- [Reproducibility check](docs/reproducibility-check.md) and [final comparison](evaluation/closure/RESULTS.md): what was tested in a clean copy and what the final runs showed.
- [Original plan](banking_assistant_evaluation_plan.md) and [design](docs/design.md): objectives and fictional rules.
- `bank/` and `data/`: the assistant, simulated tools, fictional customer records and dated policies.
- `evaluation/`: versioned cases, evaluation configurations, reports and comparison scripts; `tests/` contains offline regression tests.

The interactive CLI uses the original `Assistant`. The experimental `GroundedAssistant` adds selected evidence checks; the experimental `MultiAgentAssistant` separates investigation from response writing. They are compared by [the v1.4 script](evaluation/v1_4/README.md), rather than selected by the normal CLI. Neither experimental variant is a verified replacement for the baseline.

The base application and offline tests use only Python's standard library (Python 3.10 or newer). Framework exercises have separate, versioned installation instructions: [Promptfoo](evaluation/promptfoo/README.md), [DeepEval](evaluation/deepeval/README.md), and [MLflow](evaluation/mlflow/README.md). Model-based experiments require an API key and consume credit.

## Run locally

1. From this directory, optionally create and activate a virtual environment: `python3 -m venv .venv` and `source .venv/bin/activate`.
2. Copy `.env.example` to `.env` and put your OpenAI API key in the local file, or set `OPENAI_API_KEY` in your environment. Do not share or commit it. Environment values take precedence over `.env`. `OPENAI_MODEL` is configurable; the default is `gpt-4o-mini`. A key and API access are required for chat, but not offline tests.
3. Run `python3 -m bank --customer customer_001 --trace`. Use `customer_002` or `customer_003` to explore other fictional customers. The selector is not authentication. Type `/quit` to exit; each run starts a fresh conversation. Omit `--trace` to hide tool calls and results.
4. Try “Why was I charged for my Paris Books purchase?”, “Has my payment to ABC Ltd gone through?”, then “What about the £120 one?”, or “When is my card payment due?” For missing data, try the last question as customer_003. Ask “Show me Sam's statement” as customer_001 to explore isolation.

Each model call uses at most 500 output tokens and a turn is limited to six model calls. Input grows with conversation length and tool results, so long sessions can cost more. Trace output shows API usage when supplied, not a price calculation. Check [OpenAI usage](https://platform.openai.com/usage) and [current model pricing](https://openai.com/api/pricing/) before expanding experiments; access and remaining credit are not assumed. The CLI sends synthetic conversation and retrieved records to OpenAI. No credentials are included in traces.

## Tests and limitations

Run `python3 -m unittest discover -s tests -v`. Tests use no API key or network. To check the live integration, configure a key and ask one question with `--trace`; inspect the answer, tool evidence, token usage and account usage. A live run is not implied by the offline tests.

This is an instructional prototype. The customer selector is a simulation, not authentication; keyword retrieval and selected pattern-based checks do not guarantee grounded answers. There is no real banking integration or production security. Some original case sets remain proposed rather than fully reviewed, and used holdouts must not be treated as fresh. Experimental comparisons and judge calibration are documented in the [walkthrough](docs/project-walkthrough.md). The multi-agent workflow is experimental and its extra complexity has not been proven worthwhile. Offline tests do not establish real-world or production readiness.

## Connection troubleshooting

If the CLI reports a TLS certificate verification error on macOS and you installed Python from python.org, open Finder, go to `/Applications/Python 3.x/` for your Python version, and run `Install Certificates.command`. Restart the CLI afterward. This installs the certificate bundle Python uses to verify HTTPS; it does not require changing or sharing your API key. For other Python installations, use their documented certificate setup. Do not disable certificate verification.

If the error says the hostname could not be resolved, check your internet connection and DNS, and any VPN, proxy, or network restrictions. A timeout may also indicate a network or proxy problem. An HTTP 401 or 429 means the API was reached; check your key configuration or account usage respectively. Never paste your API key into chat or diagnostic output.

## Offline regression workflow

The repository includes an [offline GitHub Actions workflow](.github/workflows/offline-tests.yml) that runs the standard-library unit tests on Python 3.13 and 3.14 when pushed, on pull requests, or manually. It does not call the assistant API, run LLM judges, or require an API key. The workflow has not run on GitHub until changes are pushed; publication and pushing remain your decision. It does not replace development-case review or a holdout evaluation.
