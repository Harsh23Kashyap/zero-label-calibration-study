"""AMENDMENT-1 worker: the n = 50 within-system control with the nearest-stratum merge.

Usage: python scripts/amendment1.py <ratings.csv> <out_dir>
Replays the sealed run's draws (seeds 0 to 4, 1,000 trials each, rng = default_rng([seed, n, sum(map(ord, target))]),
the scheme scripts/diag_control50.py checked against labeled_per_target.json) and scores each draw with both
ppi_core.stratppi and ppi_amend1.stratppi_nearest.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(PKG, "src"))
import ppi_amend1 as pa  # noqa: E402
import ppi_core as pc  # noqa: E402
import transfer_study as ts  # noqa: E402


def main():
    ratings, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=False)
    data = pc.load(ratings)
    _, evaluation = ts.cohorts(data)
    n, trials, seeds = 50, 1000, [0, 1, 2, 3, 4]
    rows = {}
    prog = open(os.path.join(out, "progress.jsonl"), "x")
    for t in evaluation:
        d = data[t]
        theta = pc.truth(data, t)
        L = np.flatnonzero(pc.labeled_mask(d))
        old_nan = old_cov = new_nan = new_cov = changed = moved_trials = 0
        widths = []
        for seed in seeds:
            rng = np.random.default_rng([seed, n, sum(map(ord, t))])
            for _ in range(trials):
                pick = rng.choice(L, n, replace=False)
                unl = np.ones(len(d["f"]), bool)
                unl[pick] = False
                y, fl, fu = d["y"][pick], d["f"][pick], d["f"][unl]
                with np.errstate(all="ignore"):
                    _, lo0, hi0 = pc.stratppi(y, fl, fu, K=5)
                    _, lo, hi, moved = pa.stratppi_nearest(y, fl, fu, K=5)
                old_nan += math.isnan(lo0) or math.isnan(hi0)
                old_cov += bool(lo0 <= theta <= hi0)
                new_nan += math.isnan(lo) or math.isnan(hi)
                new_cov += bool(lo <= theta <= hi)
                moved_trials += moved > 0
                changed += not (lo0 == lo and hi0 == hi)
                widths.append(hi - lo)
        total = trials * len(seeds)
        rows[t] = {"trials": total, "sealed_nan_trials": old_nan, "sealed_coverage_nan_as_miss": old_cov / total,
                   "fixed_nan_trials": new_nan, "fixed_coverage": new_cov / total,
                   "fixed_mean_width": float(np.mean(widths)), "trials_with_a_sparse_bin": moved_trials,
                   "trials_whose_interval_changed": changed}
        prog.write(json.dumps({"target": t, **rows[t]}) + "\n")
        prog.flush()
    prog.close()
    agg = {"targets": len(rows), "trials": sum(r["trials"] for r in rows.values()),
           "sealed_nan_trials": sum(r["sealed_nan_trials"] for r in rows.values()),
           "fixed_nan_trials": sum(r["fixed_nan_trials"] for r in rows.values()),
           "sealed_mean_coverage_nan_as_miss": float(np.mean([r["sealed_coverage_nan_as_miss"] for r in rows.values()])),
           "fixed_mean_coverage": float(np.mean([r["fixed_coverage"] for r in rows.values()])),
           "fixed_mean_width": float(np.mean([r["fixed_mean_width"] for r in rows.values()])),
           "trials_whose_interval_changed": sum(r["trials_whose_interval_changed"] for r in rows.values())}
    with open(os.path.join(out, "control50_fixed.json"), "x") as f:
        json.dump({"per_target": rows, "aggregate": agg}, f, indent=1)
    print(json.dumps(agg))


if __name__ == "__main__":
    main()
