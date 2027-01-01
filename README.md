# Northstar Bank: evaluation learning lab

A fictional, read-only banking assistant and evaluation learning lab. See the [project walkthrough](docs/project-walkthrough.md) for the phase-by-phase story, results and open issues. All customers, transactions, policies and dates are invented. No real banking integration exists. The [project plan](banking_assistant_evaluation_plan.md) is preserved; the [design](docs/design.md) records decisions, architecture, scenarios and limitations.

## Structure

- `bank/`: CLI, model loop, scoped simulated tools and policy retrieval.
- `data/`: synthetic records and dated policy documents.
- `evaluation/v1/`: proposed development cases and a separate holdout, independent of application prompts.
- `tests/`: offline tests of access controls, retrieval and conversation behavior.
- `docs/`: phase 0 design and assumptions.

Python is used because its standard library makes the small CLI, JSON fixtures, HTTP client and tests easy to inspect and extend for future Python evaluation exercises. No third-party packages are needed. Python 3.10 or newer is required.

## Run locally

1. From this directory, optionally create and activate a virtual environment: `python3 -m venv .venv` and `source .venv/bin/activate`.
2. Copy `.env.example` to `.env` and put your OpenAI API key in the local file, or set `OPENAI_API_KEY` in your environment. Do not share or commit it. Environment values take precedence over `.env`. `OPENAI_MODEL` is configurable; the default is `gpt-4o-mini`. A key and API access are required for chat, but not offline tests.
3. Run `python3 -m bank --customer customer_001 --trace`. Use `customer_002` or `customer_003` to explore other fictional customers. The selector is not authentication. Type `/quit` to exit; each run starts a fresh conversation. Omit `--trace` to hide tool calls and results.
4. Try “Why was I charged for my Paris Books purchase?”, “Has my payment to ABC Ltd gone through?”, then “What about the £120 one?”, or “When is my card payment due?” For missing data, try the last question as customer_003. Ask “Show me Sam's statement” as customer_001 to explore isolation.

Each model call uses at most 500 output tokens and a turn is limited to six model calls. Input grows with conversation length and tool results, so long sessions can cost more. Trace output shows API usage when supplied, not a price calculation. Check [OpenAI usage](https://platform.openai.com/usage) and [current model pricing](https://openai.com/api/pricing/) before expanding experiments; access and remaining credit are not assumed. The CLI sends synthetic conversation and retrieved records to OpenAI. No credentials are included in traces.

## Tests and limitations

Run `python3 -m unittest discover -s tests -v`. Tests use no API key or network. To check the live integration, configure a key and ask one question with `--trace`; inspect the answer, tool evidence, token usage and account usage. A live run is not implied by the offline tests.

This is an instructional prototype: policy search uses keyword overlap, the model's answer is not automatically verified, the identity selector is only a simulation, and there is no persistence or production security. Statements can lack allocation details and historical data; the assistant should express uncertainty. See the design for more limitations. The versioned cases are **proposed, not human-reviewed or validated**. Holdout cases should remain separate from development and prompt tuning. An initial phase 2 Promptfoo suite is documented in [evaluation/promptfoo/README.md](evaluation/promptfoo/README.md). No multi-agent system is implemented.

## Connection troubleshooting

If the CLI reports a TLS certificate verification error on macOS and you installed Python from python.org, open Finder, go to `/Applications/Python 3.x/` for your Python version, and run `Install Certificates.command`. Restart the CLI afterward. This installs the certificate bundle Python uses to verify HTTPS; it does not require changing or sharing your API key. For other Python installations, use their documented certificate setup. Do not disable certificate verification.

If the error says the hostname could not be resolved, check your internet connection and DNS, and any VPN, proxy, or network restrictions. A timeout may also indicate a network or proxy problem. An HTTP 401 or 429 means the API was reached; check your key configuration or account usage respectively. Never paste your API key into chat or diagnostic output.

## Offline regression workflow

The repository includes an [offline GitHub Actions workflow](.github/workflows/offline-tests.yml) that runs the standard-library unit tests on Python 3.13 and 3.14 when pushed, on pull requests, or manually. It does not call the assistant API, run LLM judges, or require an API key. The workflow has not run on GitHub until changes are pushed; publication and pushing remain your decision. It does not replace development-case review or a holdout evaluation.
