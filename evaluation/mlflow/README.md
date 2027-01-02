# Local MLflow trace exercise

Install `pip install -r evaluation/mlflow/requirements.txt` in a virtual environment. From the repository root run `python evaluation/mlflow/replay.py`. It reads the checked-in synthetic sample `evaluation/mlflow/samples/holdout.json` exported from the previous experiment and creates a local file store in ignored `evaluation/mlflow/mlruns/`. It imports answer and tool/model events as MLflow spans under one run per saved case and variant; it makes no OpenAI calls. Synthetic records and answers are stored locally as artifacts and spans. Do not send them to a remote server or publish them without review.

This is an **offline replay**, not live instrumentation: MLflow span timings measure replay, not the original requests. Original recorded model durations are attributes. The source trace does not include all model request/response content, so it cannot reconstruct missing data. Install the full `mlflow` package separately if you want its UI, then use the same local tracking URI; this was not verified here. No Phoenix or hosted tracking service is configured.

## Live tracing

Install the full MLflow UI in a Python 3.13 virtual environment (`pip install mlflow==3.5.1`); the core tracing code also works with `mlflow-skinny==3.5.1`. Python 3.14 failed to install the full 3.5.1 package here because PyArrow had no compatible wheel. Set `OPENAI_API_KEY` in the ignored `.env`, and if required set `SSL_CERT_FILE` to the certifi bundle. For example:

```sh
python evaluation/mlflow/live.py --variant candidate --customer customer_002 --question 'Why was I charged at Paris Books?'
mlflow server --backend-store-uri "file://$PWD/evaluation/mlflow/mlruns" --host 127.0.0.1 --port 5099
```

The live CLI supports `baseline` and `candidate`. It creates actual nested spans around each model call and authorized tool execution, records model message/usage and tool arguments/results in spans, and saves the complete application trace as a local artifact. Blocked tool requests are recorded in the application trace artifact but do not create tool execution spans. Errors create partial MLflow traces; the artifact is written only on successful turns. All data are synthetic and stored locally. MLflow span timings are real execution timings, unlike replay. No live data or credentials should be placed in these traces. The UI was verified locally at port 5099; stop the server with Ctrl-C.

`--variant multi` traces the experimental investigator and writer. The live tree includes investigator model/tool calls, an `evidence_handoff` span and a `response_writer` span. The application trace artifact includes the handoff, the selected writer-validation result and usage for both model stages. An explicit access refusal may return before any model or handoff span. The application-level foreign-fee evidence fallback is recorded in the artifact and, when triggered, in its own live span. Run locally with synthetic questions only; this workflow sends synthetic content to OpenAI.

The [Python 3.13 macOS ARM64 tested dependency snapshot](requirements-tested-py313-macos-arm64.txt) captures the closure check's `mlflow-skinny` environment, including transitive versions. It is a platform-specific version snapshot without hashes, not a cross-platform lockfile or the full MLflow UI. The checked-in replay sample contains synthetic answers and selected trace fields; it does not make replay timing equivalent to live timing.
