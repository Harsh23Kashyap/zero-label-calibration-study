"""Cross-check of validate/validate_amendment1.py's StratPPI against GLIDE's StratifiedPPIMeanEstimator (the
paper authors' library, glide-py 0.13.0 from the lockfile), on the same fresh n = 50 draws.

Usage: <venv python> validate/glide_crosscheck_a1.py <ratings.csv> <out.json> [--draws 300]
Draws with a sparse bin are skipped (GLIDE has no merge rule). GLIDE does not clip lambda, so the comparison uses
clip=False (validate_amendment1.py version 1 behaviour; the record was written by that version). Imports nothing from src/ or scripts/.
"""
import argparse
import json
import os
import sys

import numpy as np
from glide.estimators import StratifiedPPIMeanEstimator

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from validate_amendment1 import DEV, K, N_LAB, NONRANDOM, stratppi_nearest  # noqa: E402
from validate_extension import load_ratings, sha  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ratings")
    ap.add_argument("dest")
    ap.add_argument("--draws", type=int, default=300)
    a = ap.parse_args()
    if os.path.exists(a.dest):
        raise SystemExit(f"{a.dest} exists")
    raw = open(a.ratings, "rb").read()
    data = load_ratings(raw)
    targets = [s for s in sorted(s for s in data if s not in NONRANDOM) if s not in DEV]
    rng = np.random.default_rng(22)
    est = StratifiedPPIMeanEstimator()
    per, maxdiff, n_all, cov_mine, cov_glide = {}, 0.0, 0, 0, 0
    for t in targets:
        f, y = data[t]["f"], data[t]["y"]
        lab = np.flatnonzero(~np.isnan(y))
        theta = float(y[lab].mean())
        b = np.searchsorted(np.quantile(f, np.linspace(0, 1, K + 1)[1:-1]), f, side="right")
        d_t = c_m = c_g = used = 0
        for _ in range(a.draws):
            pick = lab[rng.choice(len(lab), N_LAB, replace=False)]
            rest = np.ones(len(f), bool)
            rest[pick] = False
            lo, hi, sparse = stratppi_nearest(y[pick], f[pick], f[rest], b[pick], b[rest], clip=False)
            if sparse:
                continue
            yy = np.full(len(f), np.nan)
            yy[pick] = y[pick]
            ci = est.estimate(yy, f, b).confidence_interval
            d_t = max(d_t, abs(ci.lower_bound - lo), abs(ci.upper_bound - hi))
            c_m += int(lo <= theta <= hi)
            c_g += int(ci.lower_bound <= theta <= ci.upper_bound)
            used += 1
        per[t] = {"draws_used": used, "max_abs_bound_diff": float(d_t), "coverage_validator": c_m / used, "coverage_glide": c_g / used}
        maxdiff, n_all, cov_mine, cov_glide = max(maxdiff, d_t), n_all + used, cov_mine + c_m, cov_glide + c_g
    rec = {"script": "validate/glide_crosscheck_a1.py", "ratings_sha256": sha(raw), "seed": 22, "draws_per_target": a.draws,
           "draws_used": n_all, "max_abs_bound_diff": float(maxdiff), "coverage_validator": cov_mine / n_all,
           "coverage_glide": cov_glide / n_all, "same_intervals": bool(maxdiff <= 1e-9), "per_target": per}
    with open(a.dest, "x") as fh:
        json.dump(rec, fh, indent=1)
    print(json.dumps({k: v for k, v in rec.items() if k != "per_target"}, indent=1))


if __name__ == "__main__":
    main()
