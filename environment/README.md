# Environment

Fresh-machine setup, CPU only, no network after step 2:

1. Install uv (0.11 or later) and CPython 3.13.
2. From this directory, run `uv sync --frozen -p 3.13`. This builds `.venv` from `uv.lock`.
3. Put the AttributedQA `ratings.csv` somewhere local:
   - Download `ratings.zip` from https://github.com/google-research-datasets/Attributed-QA at commit 01f114b203ac98e9374471d26dba5e5e07f93409 (Apache-2.0).
   - Unzip it and check sha256 fc534f1c812ed11b689550714cf5f1481d2a5f4179e6960882a7aee02e9f6d56.
4. Tests: `.venv/bin/python -m pytest -q ../tests`
5. Baseline: `.venv/bin/python ../scripts/baseline.py <ratings.csv> ../results/<new-run-dir>`
6. Extension (only after the protocol seal): `.venv/bin/python ../scripts/run_extension.py <ratings.csv> <run-name>`

Every runner refuses to write into an existing results directory.
