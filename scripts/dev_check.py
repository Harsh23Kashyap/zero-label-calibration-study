"""Discriminating-power check on the development systems only (RTR-10 and Post-6), run before the seal.

For each development target: zero-label transfer estimates from the other 18 randomly labeled systems,
their error against the target's 1,000-label mean, and the sampling-only (naive) half-width.
No per-system transfer error of any evaluation system is computed here.
Also prints the Wilson resolution of a k / 17 coverage count.
Usage: python scripts/dev_check.py <ratings.csv> <out_dir>
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
import ppi_core as pc  # noqa: E402


def main():
    ratings, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=False)
    data = pc.load(ratings)
    pool = pc.random_label_systems(data)
    rec = {"dev_targets": {}, "wilson_17": {}}
    for t in pc.DEV_SYSTEMS:
        sources = [s for s in pool if s != t]
        theta = pc.truth(data, t)
        row = {"truth": theta, "n_sources": len(sources)}
        for name, strat in (("stratified_K5", True), ("unstratified", False)):
            est, info = pc.transfer_point(data, t, sources, K=5, stratified=strat)
            lo, hi = pc.naive_interval(est, info)
            row[name] = {"estimate": est, "error": est - theta, "naive_half_width": (hi - lo) / 2,
                         "naive_covers": bool(lo <= theta <= hi)}
        row["autoais_minus_human"] = float(data[t]["auto"][pc.labeled_mask(data[t])].mean() - theta)
        rec["dev_targets"][t] = row
    for k in range(10, 18):
        rec["wilson_17"][k] = pc.wilson(k, 17)
    with open(os.path.join(out, "dev_check.json"), "x") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps(rec, indent=1))


if __name__ == "__main__":
    main()
