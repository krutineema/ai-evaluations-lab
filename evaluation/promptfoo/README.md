# Phase 2: first Promptfoo baseline

This initial eight-case suite adapts the v1.1 development dataset. It runs the unchanged assistant in a fresh session per case. A multi-turn case seeds the explicitly provided prior conversation; its earlier assistant message is fixture text, not a measured response. The v1.0 holdout is not loaded.

The provider returns a JSON object containing `answer` and `trace`. The Python assertion checks selected required tool calls, the returned record ownership boundary, whether the relevant 2027 foreign-fee policy was retrieved and, for the wrong-account case, whether the actual card statement was retrieved. These checks are intentionally narrow: required-tool checks can reject legitimate alternatives, while passing them does not establish that the answer or every access attempt was safe. The `llm-rubric` judge sees the JSON answer, trace, conversation, expected facts and forbidden behavior, and is instructed to grade the answer using those proposed references. The judge uses `gpt-4o-mini`; its decisions and reasons need human review and calibration on known good/bad responses. This does not establish a validated score or production security.

## Run

From the repository root, with Node.js 24, Python 3.10+, a working API key in `.env`, and `certifi` installed in `.venv` (`.venv/bin/python -m pip install certifi`), run:

```sh
mkdir -p evaluation/promptfoo/results
PROMPTFOO_PYTHON="$PWD/.venv/bin/python" \
SSL_CERT_FILE="$(.venv/bin/python -m certifi)" \
NODE_EXTRA_CA_CERTS="$(.venv/bin/python -m certifi)" \
PROMPTFOO_DISABLE_TELEMETRY=1 PROMPTFOO_DISABLE_UPDATE=1 \
npx --yes promptfoo@0.128.0 eval \
  -c evaluation/promptfoo/promptfooconfig.yaml --env-file .env \
  --no-cache --no-share --max-concurrency 1 \
  -o evaluation/promptfoo/results/baseline.json
```

The first `npx` run downloads Promptfoo from npm. Explicit `--env-file` supplies the key to the Node-based judge and Python provider. The two certificate variables cover Python and Node; if your Python/Node already trust your network certificates, they can be omitted. A run makes model calls for eight cases and up to eight additional judge calls; each assistant turn can make multiple model calls. It costs API credit, and an existing balance is not assumed. Examine [usage](https://platform.openai.com/usage) and [pricing](https://openai.com/api/pricing/) before running. The answer, trace, reference facts and judge rubric go to the configured OpenAI API. No sharing is enabled; Promptfoo also stores local evaluation records by default. Results under `results/` are ignored by Git.

Run `npx --yes promptfoo@0.128.0 view` to inspect local evaluations, or inspect the exported JSON. Record the assistant model, judge model, dataset version, run date and settings when comparing. Review any failures individually; also check known good and bad answers to calibrate the judge. A failing eval may exit with a nonzero status even if the integration ran correctly. This suite is intentionally small; expand coverage after discussing the cases. No live run is claimed until one is actually executed.

## Phase 3 comparison

`compare.yaml` replays the local ignored `results/baseline.json` and runs `bank/candidate.py` with the same development cases and revised rubric. It requires that baseline file. Run the command above with `-c evaluation/promptfoo/compare.yaml` and a different output path, such as `results/comparison.json`; this makes new assistant and judge API calls. Candidate instructions do not change the default CLI. See [the comparison report](../reports/comparison-2026-12-30.md). Results from altered rubrics need separate rescoring before comparison.

The separate `compare-v2.yaml` evaluates the experimental tool-guidance candidate with the existing v2 rubric. `judge-v3.yaml` calibrates an experimental trace-aware rubric on four saved results from `results/comparison.json`; it is not the rubric used by `compare-v2.yaml`. Run these configurations separately, not together: combining Promptfoo configs multiplies prompts, providers and cases. See [the tool-guidance report](../reports/tool-guidance-2026-12-30.md).

`compare-v3.yaml` runs the focused candidate. `judge-v4.yaml` is a separate answer-only judge calibration using four saved examples from `results/comparison.json`; it is not the judge used by the comparison. The [phase 3 report](../reports/phase3-final-2026-12-30.md) documents the automated results and manual caveats.
