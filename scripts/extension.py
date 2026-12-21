"""Sealed extension runner: leave-one-system-out transfer of the AutoAIS bias correction on AttributedQA.

Usage: python scripts/extension.py <ratings.csv> <out_dir> [--trials 1000] [--seeds 0 1 2 3 4] [--boot 10000]
Refuses to start if the protocol seal is broken, and refuses to write into an existing directory.
"""
import argparse
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, os.path.abspath(os.path.join(PKG, "..", "..", "toolkit")))
import ppi_core as pc  # noqa: E402
import transfer_study as ts  # noqa: E402


def require_seal(pkg):
    from prt import integrity
    if not os.path.exists(os.path.join(pkg, "results", "freeze.json")):
        raise SystemExit("no seal: results/freeze.json is missing")
    problems = integrity.check_seal(pkg)
    if problems:
        raise SystemExit("seal broken: " + "; ".join(problems))


def coverage_summary(rows, method, interval):
    k = sum(r[method]["intervals"][interval]["covers"] for r in rows)
    n = len(rows)
    lo, hi = pc.wilson(k, n)
    widths = [r[method]["intervals"][interval]["width"] for r in rows]
    return {"covered": k, "of": n, "rate": k / n, "wilson_lo": lo, "wilson_hi": hi,
            "mean_width": float(np.mean(widths)), "max_width": float(np.max(widths))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ratings")
    ap.add_argument("out")
    ap.add_argument("--trials", type=int, default=1000)
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4])
    ap.add_argument("--boot", type=int, default=10_000)
    ap.add_argument("--pkg", default=PKG)
    a = ap.parse_args()
    require_seal(a.pkg)
    os.makedirs(a.out, exist_ok=False)
    t0 = time.time()
    data = pc.load(a.ratings)
    pool, evaluation = ts.cohorts(data)
    prog = open(os.path.join(a.out, "progress.jsonl"), "x")

    def log(**kw):
        prog.write(json.dumps({**kw, "elapsed_s": round(time.time() - t0, 1)}) + "\n")
        prog.flush()

    # primary and the zero-label secondaries
    configs = {
        "primary_all_sources_K5": lambda t: ([s for s in pool if s != t], 5),
        "no_judge_reranked_sources_K5": lambda t: ([s for s in pool if s != t and s not in ts.JUDGE_RERANKED], 5),
        "all_sources_K10": lambda t: ([s for s in pool if s != t], 10),
    }
    zero = {}
    for name, cfg in configs.items():
        rows = []
        for t in pool:
            sources, K = cfg(t)
            r = ts.zero_label_target(data, t, sources, K=K)
            r["in_evaluation_cohort"] = t in evaluation
            rows.append(r)
            log(stage="zero_label", config=name, target=t, strat_error=r["strat"]["error"])
        zero[name] = rows
    with open(os.path.join(a.out, "zero_label_per_target.json"), "x") as f:
        json.dump(zero, f, indent=1)

    # control and check-then-act on the evaluation cohort
    primary_rows = {r["target"]: r for r in zero["primary_all_sources_K5"]}
    control, check = {}, {}
    for t in evaluation:
        sources = [s for s in pool if s != t]
        iv = primary_rows[t]["strat"]["intervals"]["between_t"]
        control[t], check[t] = {}, {}
        for n in (50, 300):
            runs = [ts.within_control(data, t, n, a.trials, np.random.default_rng([seed, n, sum(map(ord, t))]))
                    for seed in a.seeds]
            control[t][n] = {"per_seed": runs,
                             "coverage": float(np.mean([x["coverage"] for x in runs])),
                             "mean_width": float(np.mean([x["mean_width"] for x in runs]))}
        for m in (50, 100):
            runs = [ts.check_then_act(data, t, sources, (iv["lo"], iv["hi"]), m, 300, a.trials,
                                      np.random.default_rng([seed, m, 11, sum(map(ord, t))]))
                    for seed in a.seeds]
            total = a.trials * len(a.seeds)
            covered = int(round(sum(x["coverage"] * x["trials"] for x in runs)))
            check[t][m] = {"per_seed": runs,
                           "coverage": covered / total,
                           "coverage_wilson": pc.wilson(covered, total),
                           "accept_rate": float(np.mean([x["accept_rate"] for x in runs])),
                           "mean_width": float(np.mean([x["mean_width"] for x in runs])),
                           "mean_labels": float(np.mean([x["mean_labels"] for x in runs]))}
        log(stage="labels", target=t, control300=control[t][300]["coverage"], check50=check[t][50]["coverage"])
    with open(os.path.join(a.out, "labeled_per_target.json"), "x") as f:
        json.dump({"control": control, "check_then_act": check}, f, indent=1)

    # aggregates over the evaluation cohort
    summary = {"pool": pool, "evaluation_cohort": evaluation, "trials": a.trials, "seeds": a.seeds, "boot": a.boot}
    for name, rows in zero.items():
        ev = [r for r in rows if r["in_evaluation_cohort"]]
        block = {f"{m}_{iv}": coverage_summary(ev, m, iv)
                 for m in ("strat", "unstrat") for iv in ("naive", "between_t", "rank_max")}
        block["rms_error"] = {m: math.sqrt(float(np.mean([r[m]["error"] ** 2 for r in ev]))) for m in ("strat", "unstrat")}
        block["rms_ratio_strat_over_unstrat"] = {
            f"seed{seed}": ts.paired_bootstrap_ratio([r["strat"]["error"] for r in ev], [r["unstrat"]["error"] for r in ev],
                                                     a.boot, np.random.default_rng([seed, 5]))
            for seed in a.seeds}
        block["signed_error_all19"] = {r["target"]: {"strat": r["strat"]["error"], "unstrat": r["unstrat"]["error"]} for r in rows}
        summary[name] = block

    ev_primary = [primary_rows[t] for t in evaluation]
    w300 = {t: control[t][300]["mean_width"] for t in evaluation}
    n_eq = [300 * (w300[t] / r["strat"]["intervals"]["between_t"]["width"]) ** 2 for t, r in zip(evaluation, ev_primary)]
    summary["labels_equivalent_stratppi"] = {"per_target": dict(zip(evaluation, n_eq)),
                                             "mean": float(np.mean(n_eq)),
                                             "bootstrap": ts.bootstrap_mean(n_eq, a.boot, np.random.default_rng([0, 9]))}
    summary["control"] = {str(n): {"mean_coverage": float(np.mean([control[t][n]["coverage"] for t in evaluation])),
                                   "min_coverage": float(min(control[t][n]["coverage"] for t in evaluation)),
                                   "mean_width": float(np.mean([control[t][n]["mean_width"] for t in evaluation]))}
                          for n in (50, 300)}
    summary["check_then_act"] = {}
    for m in (50, 100):
        cov = [check[t][m]["coverage"] for t in evaluation]
        summary["check_then_act"][str(m)] = {
            "mean_coverage": ts.bootstrap_mean(cov, a.boot, np.random.default_rng([0, m])),
            "min_coverage": {"target": evaluation[int(np.argmin(cov))], "coverage": float(min(cov)),
                             "wilson": check[evaluation[int(np.argmin(cov))]][m]["coverage_wilson"]},
            "mean_labels": float(np.mean([check[t][m]["mean_labels"] for t in evaluation])),
            "mean_width": float(np.mean([check[t][m]["mean_width"] for t in evaluation])),
            "accept_rate": {t: check[t][m]["accept_rate"] for t in evaluation},
        }
    summary["elapsed_s"] = round(time.time() - t0, 1)
    with open(os.path.join(a.out, "summary.json"), "x") as f:
        json.dump(summary, f, indent=1)
    prog.close()
    p = summary["primary_all_sources_K5"]["strat_between_t"]
    print(f"primary: covered {p['covered']}/{p['of']} (Wilson {p['wilson_lo']:.2f} to {p['wilson_hi']:.2f}), mean width {p['mean_width']:.4f}")


if __name__ == "__main__":
    main()
