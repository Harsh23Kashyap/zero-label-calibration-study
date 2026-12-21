"""Post-hoc diagnostic for baseline misses (authored diagnostic, written after the first baseline run).

Variants: autorater binarized at 0.5 (AutoAIS) for the difference estimate and PPI++,
and an unlabeled pool limited to the 2,610 rows that never had a human label.
Usage: python scripts/baseline_diag.py <ratings.csv> <out_dir> [--seeds 0 1] [--trials 1000]
"""
import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
import ppi_core as pc  # noqa: E402


def trial(sd, rng, pool):
    L = np.flatnonzero(pc.labeled_mask(sd))
    pick = rng.choice(L, 300, replace=False)
    if pool == "remaining":
        unl = np.ones(len(sd["f"]), bool)
        unl[pick] = False
    else:
        unl = ~pc.labeled_mask(sd)
    y = sd["y"][pick]
    f, a = sd["f"], sd["auto"]
    return {
        "difference_auto": pc.ppi_mean(y, a[pick], a[unl], lam=1.0),
        "ppi_pp_auto": pc.ppi_mean(y, a[pick], a[unl], lam=None),
        "difference_nli": pc.ppi_mean(y, f[pick], f[unl], lam=1.0),
        "bayes_strat5_nli": pc.bayes_strat(y, f[pick], f[unl], K=5, rng=rng),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ratings")
    ap.add_argument("out")
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1])
    ap.add_argument("--trials", type=int, default=1000)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=False)
    data = pc.load(a.ratings)
    out = {}
    for s in pc.DEV_SYSTEMS:
        theta = pc.truth(data, s)
        for pool in ("remaining", "never_labeled"):
            w, c = {}, {}
            for seed in a.seeds:
                rng = np.random.default_rng([seed, sum(map(ord, s)), 7])
                for _ in range(a.trials):
                    for m, (_, lo, hi) in trial(data[s], rng, pool).items():
                        w.setdefault(m, []).append(hi - lo)
                        c.setdefault(m, []).append(lo <= theta <= hi)
            out[f"{s}|{pool}"] = {m: {"width": float(np.mean(w[m])), "coverage": float(np.mean(c[m]))} for m in w}
    with open(os.path.join(a.out, "diag.json"), "x") as f:
        json.dump(out, f, indent=1)
    for k, v in out.items():
        print(k)
        for m, r in v.items():
            print(f"  {m:18s} width {r['width']:.4f} coverage {100 * r['coverage']:.1f}")


if __name__ == "__main__":
    main()
