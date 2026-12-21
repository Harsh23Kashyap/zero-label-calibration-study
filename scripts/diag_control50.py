"""Authored diagnostic, not sealed: replay the sealed n = 50 control draws and count trials whose StratPPI interval is NaN.

Usage: python scripts/diag_control50.py <ratings.csv> <out_dir>
Uses the same RNG seeds and call order as transfer_study.within_control, so the draws match extension-run1.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(PKG, "src"))
import ppi_core as pc  # noqa: E402
import transfer_study as ts  # noqa: E402


def main():
    ratings, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=False)
    data = pc.load(ratings)
    _, evaluation = ts.cohorts(data)
    n, trials, seeds = 50, 1000, [0, 1, 2, 3, 4]
    rows = {}
    for t in evaluation:
        d = data[t]
        theta = pc.truth(data, t)
        L = np.flatnonzero(pc.labeled_mask(d))
        nan = cov_all = cov_finite = 0
        widths = []
        for seed in seeds:
            rng = np.random.default_rng([seed, n, sum(map(ord, t))])
            for _ in range(trials):
                pick = rng.choice(L, n, replace=False)
                unl = np.ones(len(d["f"]), bool)
                unl[pick] = False
                with np.errstate(all="ignore"):
                    _, lo, hi = pc.stratppi(d["y"][pick], d["f"][pick], d["f"][unl], K=5)
                hit = bool(lo <= theta <= hi)
                cov_all += hit
                if math.isnan(lo) or math.isnan(hi):
                    nan += 1
                else:
                    cov_finite += hit
                    widths.append(hi - lo)
        total = trials * len(seeds)
        rows[t] = {"trials": total, "nan_trials": nan, "coverage_nan_as_miss": cov_all / total,
                   "coverage_finite_only": cov_finite / (total - nan), "mean_width_finite": float(np.mean(widths))}
    agg = {"nan_trials": sum(r["nan_trials"] for r in rows.values()),
           "trials": sum(r["trials"] for r in rows.values()),
           "mean_coverage_finite_only": float(np.mean([r["coverage_finite_only"] for r in rows.values()])),
           "mean_width_finite": float(np.mean([r["mean_width_finite"] for r in rows.values()]))}
    with open(os.path.join(out, "control50_nan.json"), "x") as f:
        json.dump({"per_target": rows, "aggregate": agg}, f, indent=1)
    print(json.dumps(agg))


if __name__ == "__main__":
    main()
