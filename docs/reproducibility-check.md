# Closure reproducibility check

A clean copy was created from committed Git content in a temporary directory without copying the local `.env`, existing virtual environments, ignored results or MLflow store. The offline core was tested in newly created virtual environments:

| Check | Result |
| --- | --- |
| Python 3.14.5 offline unit tests | 85 passed; `python -m bank --help` ran. |
| Python 3.13.15 offline unit tests | 85 passed. |
| Python 3.13 clean MLflow environment | Installed `mlflow-skinny==3.5.1`, imported it, passed `pip check`, then replayed 10 checked-in synthetic rows into a new local store. This did not test the full UI or a live model call. |
| Python 3.13 clean DeepEval environment | Installed the two pinned direct requirements, imported DeepEval and G-Eval, passed `pip check`, and replayed four synthetic examples with deterministic retrieval checks and no judge calls. |
| Promptfoo | The locally cached `promptfoo@0.128.0` started with Node 24.16.0 and npm 11.13.0. In this restricted environment its default database directory was not writable, so the check set `PROMPTFOO_CONFIG_DIR` to a temporary writable directory. This was a version/startup check, not a fresh registry download or a paid evaluation. |
| Local documentation links | Links in the README, evaluator guide and closure comparison documents resolved in the working tree. |

The first replay setup exposed a real gap: the DeepEval and MLflow scripts depended on ignored results from earlier experiments, so a clean clone could not run them. The repository now includes minimal synthetic [DeepEval](../evaluation/deepeval/samples/phase3.json) and [MLflow](../evaluation/mlflow/samples/holdout.json) samples and uses them as replay defaults. The examples omit credentials and contain only fictional answers, cases and selected model/tool trace fields. The original raw results remain local and ignored. Replay does not reproduce original model generation or live trace timing.

Direct framework versions are pinned in the original requirement files. Separate `requirements-tested-py313-macos-arm64.txt` snapshots record the transitive versions actually installed in each clean test environment. They are platform-specific version snapshots without hashes, not cross-platform lockfiles, and a future install may fail if packages are unavailable. Promptfoo's top-level version is pinned in the documented command; the whole npm dependency graph is not locked. No new paid judge or model calls were made during this clean setup check; the preceding [closure comparison](../evaluation/closure/RESULTS.md) separately exercised the live API from the workspace.

The [GitHub Actions workflow](../.github/workflows/offline-tests.yml) was inspected and its equivalent test command passed locally on both versions. It has not been run on GitHub, because the user has not asked to push or publish. Earlier saved-output comparisons that reference ignored artifacts may still require generating those artifacts; consult each exercise's README. Installation and tests cannot establish production security or numerical evaluation reliability.
