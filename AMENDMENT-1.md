# Amendment 1: NaN intervals in the n = 50 within-system control

Status: defect found after the sealed run extension-run1. No sealed file was edited. The corrected n = 50 control ran on 2026-12-09 under its own seal (see Run, below).

## What happened

- `src/ppi_core.py` `stratppi` merges strata with fewer than 2 labeled or 2 unlabeled rows into one miscellaneous stratum. When every merged stratum has 0 labeled rows, the miscellaneous stratum has no labels, `(yk - lam * flk).mean()` is the mean of an empty array, and the interval is NaN.
- This only happens at n = 50. The receipt's stderr shows the "Mean of empty slice" warning.
- A NaN interval fails `lo <= theta <= hi`, so the sealed run counts that trial as a miss. The seed's mean width also becomes NaN, so `summary.json` reports `control["50"]["mean_width"]` as NaN.

## Size, from an authored diagnostic

`scripts/diag_control50.py` replays the same seeds and draws. Its per-target coverage, counting NaN as a miss, equals the sealed `labeled_per_target.json` value on all 17 of 17 targets.

- NaN trials: 98 of 85,000 (17 targets x 5 seeds x 1,000 trials). Per target, 1 to 10 of 5,000.
- Mean control coverage at n = 50: 0.9227 counting NaN as a miss, 0.9238 over finite trials only.
- Mean control width at n = 50 over finite trials: 0.1843.
- Output: `results/diag-control50-run1/control50_nan.json`. Log: `results/diag-control50-run1.log`.

## What this affects

- Affected: only the secondary "control coverage and width at n = 50".
- Not affected:
  - the primary endpoint and every zero-label number, which use no target labels
  - the control at n = 300 (no NaN width in any of the 85 seed blocks)
  - the check-then-act fallback, which runs StratPPI at n = 300
  - the labels-saved figure, which uses the n = 300 control width

## Proposed fix (written before the run)

- In `stratppi`, drop strata with 0 labeled rows into the nearest stratum that has labels, instead of into a miscellaneous stratum that may have none.
- Then re-seal and rerun only the n = 50 control into a new directory, results/amendment-1-run1/.
- The command does not exist yet. It needs a new seal over the changed `src/ppi_core.py` and a small runner for the n = 50 control.
- Until that runs, report the n = 50 control as 0.9227 (NaN counted as a miss) with this amendment cited, and give the finite-only figures beside it.

## Run (2026-12-09)

- Code, all new files: `src/ppi_amend1.py` (`stratppi_nearest`: each bin with fewer than 2 labeled or 2 unlabeled rows joins the nearest kept bin by index, the lower one on a tie), `scripts/amendment1.py` (worker), `scripts/run_amendment1.py` (checks both seals, writes a receipt) and `tests/test_amendment1.py`. `src/ppi_core.py` is unchanged, so the protocol seal still passes.
- Seal: `python3 -m prt seal <pkg> src/ppi_amend1.py scripts/amendment1.py scripts/run_amendment1.py tests/test_amendment1.py src/ppi_core.py src/transfer_study.py environment/uv.lock --out results/amendment-1-freeze.json --label amendment-1`.
- Tests: `rerun-env-3/.venv/bin/python -m pytest -q tests/test_amendment1.py`: 2 passed. One test shows the sealed estimator returns NaN on a draw with two empty bins while the fixed one is finite; the other shows both give identical intervals when no bin is sparse.
- Command, from the package root: `rerun-env-3/.venv/bin/python scripts/run_amendment1.py <cache>/datasets/attributed-qa/ratings.csv`. Exit 0 in 237.4 s. Outputs: `results/amendment-1-run1/control50_fixed.json`, `progress.jsonl`, `results/amendment-1-run1.receipt.json.gz`, log `results/amendment-1-run1.log`.
- The worker replays the same draws as the sealed run and scores each one with both estimators.

Results over 85,000 trials (17 targets x 5 seeds x 1,000):
- NaN intervals: 98 with the sealed merge, 0 with the fixed merge. Only those 98 trials changed; every other interval is identical.
- Of the 98 repaired trials, 85 cover the true rate.
- Mean control coverage at n = 50: 0.9237 with the fix (per target 0.9026 to 0.9334), against 0.9227 for the sealed run counting NaN as a miss.
- Mean control width at n = 50: 0.1843, the same as the diagnostic's finite-only figure to four places.
- Not validated by the separate validator; the sealed-run figure 0.9227 stays in the sealed outputs, and this run is reported beside it.
