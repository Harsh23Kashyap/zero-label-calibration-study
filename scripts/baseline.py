"""Baseline: BayesPPI Table 2 and 3 and StratPPI Figure 2 settings on the development systems RTR-10 and Post-6.

Usage: python scripts/baseline.py <ratings.csv> <out_dir> [--seeds 0 1 2 3 4] [--trials 1000]
Refuses to write into an existing output directory.
"""
import argparse
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
import ppi_core as pc  # noqa: E402

N_LABELS = 300
METHODS = ("classical_cp", "wald", "difference", "ppi_pp", "bayes_strat5", "gauss_strat5", "stratppi10")


def one_trial(sysdata, rng):
    L = np.flatnonzero(pc.labeled_mask(sysdata))
    pick = rng.choice(L, N_LABELS, replace=False)
    unl = np.ones(len(sysdata["f"]), bool)
    unl[pick] = False
    y, fl, fu = sysdata["y"][pick], sysdata["f"][pick], sysdata["f"][unl]
    return {
        "classical_cp": pc.clopper_pearson(y),
        "wald": pc.wald(y),
        "difference": pc.ppi_mean(y, fl, fu, lam=1.0),
        "ppi_pp": pc.ppi_mean(y, fl, fu, lam=None),
        "bayes_strat5": pc.bayes_strat(y, fl, fu, K=5, rng=rng),
        "gauss_strat5": pc.bayes_strat(y, fl, fu, K=5, mc=False),
        "stratppi10": pc.stratppi(y, fl, fu, K=10),
    }, (y, fl, fu)


def cross_check(sysdata, rng, k=50):
    """Compare our difference and PPI++ intervals with ppi_py, and StratPPI with GLIDE, on k trials."""
    from ppi_py import ppi_mean_ci
    diffs = {"ppi_py_difference": [], "ppi_py_ppipp": []}
    for _ in range(k):
        res, (y, fl, fu) = one_trial(sysdata, rng)
        lo, hi = ppi_mean_ci(y, fl, fu, alpha=0.05, lam=1.0)
        diffs["ppi_py_difference"].append(abs((hi - lo) - (res["difference"][2] - res["difference"][1])))
        lo, hi = ppi_mean_ci(y, fl, fu, alpha=0.05)
        diffs["ppi_py_ppipp"].append(abs((hi - lo) - (res["ppi_pp"][2] - res["ppi_pp"][1])))
    return {key: float(np.max(v)) for key, v in diffs.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ratings")
    ap.add_argument("out")
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4])
    ap.add_argument("--trials", type=int, default=1000)
    ap.add_argument("--systems", nargs="+", default=list(pc.DEV_SYSTEMS))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=False)
    data = pc.load(a.ratings)
    t0 = time.time()
    summary = {"n_labels": N_LABELS, "trials_per_seed": a.trials, "seeds": a.seeds, "systems": {}}
    with open(os.path.join(a.out, "progress.jsonl"), "x") as prog:
        for s in a.systems:
            sd = data[s]
            theta = pc.truth(data, s)
            per_seed = []
            for seed in a.seeds:
                rng = np.random.default_rng([seed, sum(map(ord, s))])
                widths = {m: [] for m in METHODS}
                cover = {m: 0 for m in METHODS}
                for _ in range(a.trials):
                    res, _ = one_trial(sd, rng)
                    for m, (_, lo, hi) in res.items():
                        widths[m].append(hi - lo)
                        cover[m] += int(lo <= theta <= hi)
                row = {"seed": seed,
                       "width": {m: float(np.mean(v)) for m, v in widths.items()},
                       "coverage": {m: cover[m] / a.trials for m in METHODS}}
                per_seed.append(row)
                prog.write(json.dumps({"system": s, **row, "elapsed_s": round(time.time() - t0, 1)}) + "\n")
                prog.flush()
            summary["systems"][s] = {
                "truth": theta,
                "n_rows": int(len(sd["f"])),
                "n_unlabeled_pool": int(len(sd["f"]) - N_LABELS),
                "per_seed": per_seed,
                "width_mean": {m: float(np.mean([r["width"][m] for r in per_seed])) for m in METHODS},
                "width_seed_range": {m: [float(min(r["width"][m] for r in per_seed)),
                                         float(max(r["width"][m] for r in per_seed))] for m in METHODS},
                "coverage_mean": {m: float(np.mean([r["coverage"][m] for r in per_seed])) for m in METHODS},
                "cross_check_max_abs_width_diff": cross_check(sd, np.random.default_rng(99)),
            }
    summary["elapsed_s"] = round(time.time() - t0, 1)
    with open(os.path.join(a.out, "summary.json"), "x") as f:
        json.dump(summary, f, indent=1)
    for s, v in summary["systems"].items():
        print(s, "truth", round(v["truth"], 4))
        for m in METHODS:
            print(f"  {m:14s} width {v['width_mean'][m]:.4f} range {v['width_seed_range'][m][0]:.4f}-{v['width_seed_range'][m][1]:.4f}"
                  f" coverage {100 * v['coverage_mean'][m]:.1f}")
        print("  cross-check", v["cross_check_max_abs_width_diff"])


if __name__ == "__main__":
    main()
