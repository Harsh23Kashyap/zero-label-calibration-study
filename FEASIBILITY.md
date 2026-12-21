# Feasibility

Checked 2026-12-09 on an Apple M4 Pro (14 cores, 48 GB). Every step is CPU only.

## Tools

- uv 0.11.31 (Homebrew), CPython 3.13.14
- Python packages locked in `environment/uv.lock` (sha256 c4a76ca4...). Key pins:
  - numpy 2.5.5
  - scipy 1.18.1
  - pytest 8.4.2
  - ppi-python 0.2.3 (MIT)
  - glide-py 0.13.0 (Apache-2.0)
- glide-py 0.13.0 from PyPI requires scipy >= 1.18.1. The clone at commit 36db64f in the shared cache lists scipy >= 1.16.0, so the PyPI wheel and that commit differ slightly. GLIDE is installed for reference only, and no result depends on it.

## Install commands actually used

```
cd environment
uv lock -p 3.13
uv sync --frozen -p 3.13
```

The first attempt pinned scipy 1.16.3. uv refused it because glide-py 0.13.0 needs scipy >= 1.18.1, so the scipy and numpy pins were dropped and the lock fixed the resolved versions.

## Pinned inputs

| input | source | sha256 |
|---|---|---|
| ratings.csv (83,030 rows, 23 systems) | github.com/google-research-datasets/Attributed-QA @ 01f114b, ratings.zip | fc534f1c812ed11b689550714cf5f1481d2a5f4179e6960882a7aee02e9f6d56 |
| ratings.zip | same | ab6556f0919204f9cb6d6411fbb592be86fdd8b1c0eb2895230661bf0bf5a3f4 |

`src/ppi_core.load` refuses a ratings.csv whose sha256 differs.

## Preflight results

- `pytest -q tests`: 15 passed in 12.7 s (actual local execution).
- Data load: 2.3 s. One baseline trial with all 7 estimators, including 10,000 Monte Carlo draws: 6 ms.
- Baseline, 2 systems x 5 seeds x 1,000 trials: 111.9 s.
- All 3,610 questions are distinct and in the same order for every system after sorting. The 19 systems with 1,000 labels share one labeled question set.
- Extension estimate (not run): 3 zero-label configurations x 19 targets x 18 inner leave-one-out fits, plus 17 targets x 4 labeled settings x 5,000 trials. Expected under 15 minutes on one core.
- Disk: 44 GB free. Package working data under 5 MB. The dataset lives in the shared cache.

## Risks

- Unexplained baseline misses, recorded in BASELINE_FIDELITY.md.
- 17 evaluation systems give coarse coverage resolution: an observed 15 of 17 has a Wilson interval of 0.66 to 0.97.
