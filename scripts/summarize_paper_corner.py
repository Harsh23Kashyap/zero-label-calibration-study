"""Summarize the paper corner (edges, weights population; lambda unclipped) over the 17 targets from the sealed
AMENDMENT-3 factor ladder (results/amendment-3-run1/factor_ladder.json). Reads only; writes results/paper-corner-headline.json."""
import json
import os
import sys

from scipy.stats import beta

pkg = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
lad = json.load(open(os.path.join(pkg, "results", "amendment-3-run1", "factor_ladder.json")))
targets = lad["targets"]
alpha = 0.05 / len(targets)


def cp(k, n, a):
    lo = 0.0 if k == 0 else beta.ppf(a / 2, k, n - k + 1)
    hi = 1.0 if k == n else beta.ppf(1 - a / 2, k + 1, n - k)
    return [float(lo), float(hi)]


out = {"source": "results/amendment-3-run1/factor_ladder.json", "targets": len(targets), "design": {}}
for design in ("V1", "V2"):
    rows = {}
    for name, t in targets.items():
        n = t["trials"]
        res = {}
        for impl in ("first_impl", "second_impl"):
            c = t[design]["coverage"][impl]
            k = round(c * n)
            res[impl] = {"coverage": c, "covered": k, "trials": n, "mean_width": t[design]["mean_width"][impl],
                         "simultaneous_cp": cp(k, n, alpha)}
        rows[name] = res
    summ = {}
    for impl in ("first_impl", "second_impl"):
        covs = [rows[n][impl]["coverage"] for n in rows]
        widths = [rows[n][impl]["mean_width"] for n in rows]
        below = sorted(n for n in rows if rows[n][impl]["simultaneous_cp"][1] < 0.95)
        summ[impl] = {"mean_coverage": sum(covs) / len(covs), "mean_width": sum(widths) / len(widths),
                      "below_nominal_simultaneous": below}
    out["design"][design] = {"summary": summ, "per_target": rows}
json.dump(out, open(os.path.join(pkg, "results", "paper-corner-headline.json"), "w"), indent=1)
for d in out["design"]:
    print(d, json.dumps(out["design"][d]["summary"]))
