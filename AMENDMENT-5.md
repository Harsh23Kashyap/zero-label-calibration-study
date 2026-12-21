# Amendment 5: rerun of AMENDMENT-4 after a GLIDE exception

Status: written on 2026-12-12 before the run and sealed with it (results/amendment-5-freeze.json, label amendment-5). This file is not edited after the seal. Results go to results/amendment-5-run1/. No earlier file, seal or output is changed.

## What happened

The sealed AMENDMENT-4 run (results/amendment-4-run1/, log results/amendment-4-run1.log, receipt results/amendment-4-run1.receipt.json.gz, record results/extension-run-amendment-4-run1.json) exited 1 after 79.5 s. P1 finished and wrote prop_rerun.json. During P2, GLIDE's StratifiedPPIMeanEstimator raised `ValueError: cannot convert float NaN to integer` in its effective-sample-size line (glide/estimators/stratified_ppi.py line 140) on a budget-matched draw. The worker had no handler for it, so the process stopped. The failed run is kept as it is.

## What was seen before this seal

- Everything listed in AMENDMENT-4.md.
- From the failed run: the traceback in the receipt's stderr, and the one progress line `{"stage": "p1_done", "jobs": 20}`. prop_rerun.json was not opened, so no AMENDMENT-4 number was seen before this seal.
- New code ran on synthetic data only (tests/test_amendment5.py, 3 passed).

## Change

scripts/amendment5.py is scripts/amendment4.py with three changes and nothing else:
1. A GLIDE call that raises ValueError is counted as `glide_failed`. It is not scored, as a sparse skip is not, and it is reported beside `glide_skipped_sparse` in every tally.
2. In P4, a grid point where an estimator produced no finite interval is dropped from that target's fit. The run reports which grid points remain per target.
3. P1's per-seed width range ignores a seed with no GLIDE interval.

The analyses, grids, seeds, generators, estimators, decision rules and errata of AMENDMENT-4.md apply unchanged. The first-implementation and paper-corner numbers do not depend on the change. GLIDE numbers now carry the count of draws GLIDE could not score.

## Failure handling

A crash keeps the partial directory, its log and its receipt. The next attempt uses a new run name (amendment-5-run2). Any further code change goes in AMENDMENT-6.md with a new seal.

## Command

From the toolkit directory:
`PRT_HEAVY_GB=2 python3 -m prt heavy -- <pkg>/environment/.venv/bin/python <pkg>/scripts/run_amendment5.py <cache>/datasets/attributed-qa/ratings.csv amendment-5-run1`
The runner checks the protocol and amendment-2 to amendment-5 seals, refuses an existing run directory, writes one gzip receipt, and writes results/extension-run-amendment-5-run1.json.
