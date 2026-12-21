# tests

`test_estimators.py` (16 tests): estimators against scipy and ppi_py, the single-stratum StratPPI and PPI++ identity, transfer on synthetic systems with a known score shift, the t interval's degrees of freedom, the Wilson interval, that inner errors never read the target's labels, the check-then-act rule, and the extension's refusal to run without a valid seal.

`test_amendment1.py` (2 tests, AMENDMENT-1): the nearest-stratum StratPPI gives the same interval as the sealed one when no stratum is sparse, and a finite interval on a draw where the sealed one returns NaN.

`test_amendment2.py` (3 tests, AMENDMENT-2): with one stratum the second StratPPI equals unclipped PPI++, the table path in `src/amend2_fast.py` matches the sealed slow path, and the family-blocked source rule never includes a sibling system.

Run from the package folder: `environment/.venv/bin/python -m pytest -q -p no:cacheprovider tests`. In the clean rerun of the amendments (fresh venv `rerun-env-a2-1/`), all 21 passed in 229.79 s (`results/rerun-logs-a2-1/tests.log`).

`test_amendment3.py` (3 tests, AMENDMENT-3, synthetic data): the ladder's corners equal the two implementations and GLIDE, turning clipping off changes the interval when some lambda_k fall below 0, the ladder has 8 settings, and the nested-audit decision rule returns each verdict on constructed inputs. In the clean rerun of AMENDMENT-3 (fresh venv `rerun-env-a3-1/`), all 24 tests passed in 88.59 s (`results/rerun-logs-a3-1/tests.log`).

`test_amendment4.py` (2 tests) and `test_amendment5.py` (3 tests, AMENDMENT-4 and AMENDMENT-5): the job grid, the Clopper-Pearson interval and the labels-equivalent interpolation, and that a GLIDE exception is counted as `glide_failed` instead of stopping the run. In the clean rerun of AMENDMENT-5 (fresh venv `rerun-env-a5-1/`), all 29 tests passed in 90.99 s (`results/rerun-logs-a5-1/tests.log`).
