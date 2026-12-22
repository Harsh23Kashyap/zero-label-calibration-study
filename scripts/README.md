# scripts

The run wrappers take the path to the AttributedQA `ratings.csv` and refuse an existing run directory. The summary helper is an exception: `summarize_paper_corner.py` writes `results/paper-corner-headline.json` in overwrite mode. Preserve the saved result before running that helper again.

The six `run_extension.py` and `run_amendment1.py` through `run_amendment5.py` wrappers print the worker's status but do not propagate a failed worker's exit code. Their shell exit status alone does not establish a successful run. Check `exit_code` in the printed JSON or run record, and `returncode` in the gzip receipt; both must be zero. Then check that the worker produced every expected output and that the relevant validator reports `passed: true`.

The preserved `results/extension-run-amendment-4-run1.json` is a failed attempt: `exit_code: 1`, `failure_kept: true`, and only two partial output files. `ran: true` records that execution was attempted. It does not mark the analysis complete. Keep that failure and its partial files when running the later amendment under a new name.

- `baseline.py <ratings.csv> <out_dir>`: BayesPPI Table 2 and 3 and StratPPI Figure 2 settings on RTR-10 and Post-6.
- `baseline_diag.py <ratings.csv> <out_dir>`: authored diagnostic for the baseline misses (binarized autorater, unlabeled-only pool).
- `dev_check.py <ratings.csv> <out_dir>`: discriminating-power check on the two development systems, run before the seal.
- `extension.py <ratings.csv> <out_dir>`: the sealed extension; stops if the seal is broken.
- `run_extension.py <ratings.csv> <run_name>`: runs `extension.py` once into `results/<run_name>` with a gzip receipt.
- `diag_control50.py <ratings.csv> <out_dir>`: authored diagnostic that replays the n = 50 control draws and counts NaN intervals.
- `amendment1.py <ratings.csv> <out_dir>`: AMENDMENT-1 worker; replays the n = 50 control draws and scores each with the sealed and the nearest-stratum StratPPI.
- `run_amendment1.py <ratings.csv>`: checks the protocol seal and `results/amendment-1-freeze.json`, then runs `amendment1.py` once into `results/amendment-1-run1` with a gzip receipt.
- `amendment2.py <ratings.csv> <out_dir>`: AMENDMENT-2 worker: the StratPPI audit, family-blocked transfer, question split and question-level cluster bootstrap. It refuses to start unless the protocol seal and `results/amendment-2-freeze.json` both pass.
- `run_amendment2.py <ratings.csv> [run_name]`: runs `amendment2.py` once into `results/<run_name>` (default `amendment-2-run1`) with a gzip receipt and writes `results/extension-run-<run_name>.json`.
- `amendment3.py <ratings.csv> <out_dir>`: AMENDMENT-3 worker: the paired nested-population audit (N1), the factor ladder on the replayed n = 300 draws (N2), question-level intervals for K = 10 and labels-equivalent (N3) and the check-then-act Monte Carlo interval (N4). `nested_verdict` holds the sealed decision rule. Sealed; two trailing comments are excused from the prose gate in `deployment/SEALED_PROSE_EXCEPTIONS.txt` while the seal holds.
- `run_amendment3.py <ratings.csv> [run_name]`: checks the protocol, AMENDMENT-2 and AMENDMENT-3 seals, refuses an existing run directory, runs `amendment3.py` once into `results/<run_name>` (default `amendment-3-run1`) with a gzip receipt and writes `results/extension-run-<run_name>.json`.
- `amendment4.py <ratings.csv> <out_dir>` and `run_amendment4.py`: the AMENDMENT-4 worker and runner (P1 Figure 2 Prop. rerun, P2 budget-matched fallback at 76 and 126 labels, P3 matched-truth coverage sweep, P4 1/n width test). Sealed (`results/amendment-4-freeze.json`). Its one run, `results/amendment-4-run1`, exited 1 when GLIDE raised a ValueError on one P2 draw and is kept.
- `amendment5.py <ratings.csv> <out_dir>`: `amendment4.py` plus a counted `glide_failed` tally and two empty-point guards. Sealed (`results/amendment-5-freeze.json`).
- `run_amendment5.py <ratings.csv> [run_name]`: checks the seals, refuses an existing run directory, runs `amendment5.py` once into `results/<run_name>` (default `amendment-5-run1`) with a gzip receipt and writes `results/extension-run-<run_name>.json`. 179.1 s on this laptop.
- `summarize_paper_corner.py`: light, reads only `results/amendment-3-run1/factor_ladder.json` and writes `results/paper-corner-headline.json` (the paper-convention control at 300 labels over the 17 targets).
