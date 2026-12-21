"""AMENDMENT-5 worker (the AMENDMENT-4 worker with one fix: a GLIDE call that raises is counted, not fatal): Figure 2 Prop. rerun, budget-matched check-then-act, matched-truth coverage sweep, 1/n test.

Usage: python scripts/amendment5.py <ratings.csv> <out_dir> [--smoke]
Writes summary.json, prop_rerun.json, budget_matched.json, coverage_sweep.json, width_scaling.json and
progress.jsonl into out_dir, which must not exist. --smoke runs a tiny grid for code checks only.
Estimators: "first" = ppi_core.stratppi (control of record); "paper" = the paper-faithful corner of
stratppi_ladder (population edges, population weights, lambda unclipped, nearest merge); "glide" = GLIDE
StratifiedPPIMeanEstimator with population edges (a draw with a stratum under 2 rows is skipped and counted).
"""
import argparse
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(PKG, "src"))
import ppi_core as pc  # noqa: E402
import stratppi_indep as si  # noqa: E402
import stratppi_ladder as sl  # noqa: E402
import transfer_study as ts  # noqa: E402

PAPER = dict(edges="population", weights="population", clip=False, merge="nearest")
ESTIMATORS = ("first", "paper", "glide")
FIG2_TARGET, FIG2_TOL = 0.078, 0.006
SWEEP_N = (25, 50, 76, 100, 126, 150, 200, 300, 400, 500)
SCALING_N = (25, 50, 78, 100, 150, 200, 300, 400, 500)
BUDGETS = {50: 76, 100: 126}
DATA = None


def _init(ratings):
    global DATA
    DATA = pc.load(ratings)


def interval(name, y, fl, fu, K):
    """(lo, hi) or None when GLIDE skips a sparse draw; NaN bounds are kept and count as not covering."""
    if name == "first":
        _, lo, hi = pc.stratppi(y, fl, fu, K=K)
    elif name == "paper":
        _, lo, hi, _ = sl.stratppi(y, fl, fu, K=K, **PAPER)
    else:
        try:
            r = sl.glide_interval(y, fl, fu, K=K, edges="population")
        except ValueError:
            return "failed"
        if r is None:
            return None
        _, lo, hi = r
    return float(lo), float(hi)


class Tally:
    def __init__(self):
        self.n = self.cover = self.skipped = self.nan = self.failed = 0
        self.widths = []

    def add(self, iv, theta):
        if iv == "failed":
            self.failed += 1
            return None
        if iv is None:
            self.skipped += 1
            return None
        lo, hi = iv
        self.n += 1
        if not (math.isfinite(lo) and math.isfinite(hi)):
            self.nan += 1
            return 0
        c = int(lo <= theta <= hi)
        self.cover += c
        self.widths.append(hi - lo)
        return c

    def out(self):
        return {"scored": self.n, "covered": self.cover, "coverage": self.cover / self.n if self.n else None,
                "coverage_cp": cp(self.cover, self.n), "mean_width": float(np.mean(self.widths)) if self.widths else None,
                "glide_skipped_sparse": self.skipped, "nan_intervals": self.nan,
                "glide_failed": self.failed}


def cp(k, n, alpha=0.05):
    if n == 0:
        return None
    lo = 0.0 if k == 0 else float(stats.beta.ppf(alpha / 2, k, n - k + 1))
    hi = 1.0 if k == n else float(stats.beta.ppf(1 - alpha / 2, k + 1, n - k))
    return [lo, hi]


# P1: Figure 2 Prop. rerun

def p1_job(args):
    system, seed, trials, allocation = args
    t = DATA[system]
    theta = pc.truth(DATA, system)
    L = np.flatnonzero(pc.labeled_mask(t))
    edges = sl._edges(t["f"], 10)
    w = np.bincount(np.searchsorted(edges, t["f"], side="right"), minlength=len(edges) + 1) / len(t["f"])
    strata_L = np.searchsorted(edges, t["f"][L], side="right")
    rng = np.random.default_rng([2026, 12, 12, 1, seed, 0 if allocation == "prop" else 1, sum(map(ord, system))])
    tallies = {e: Tally() for e in ESTIMATORS}
    for _ in range(trials):
        if allocation == "prop":
            pick = si.proportional_draw(rng, L, strata_L, w, 300)
        else:
            pick = rng.choice(L, 300, replace=False)
        unl = np.ones(len(t["f"]), bool)
        unl[pick] = False
        y, fl, fu = t["y"][pick], t["f"][pick], t["f"][unl]
        for e in ESTIMATORS:
            tallies[e].add(interval(e, y, fl, fu, 10), theta)
    return {"system": system, "seed": seed, "allocation": allocation, "trials": trials,
            **{e: tallies[e].out() for e in ESTIMATORS}}


# P2: budget-matched comparison on the sealed check-then-act draws

def p2_job(args):
    target, seed, m, trials, transfer, per_target_budget = args
    t = DATA[target]
    theta = pc.truth(DATA, target)
    pool, _ = ts.cohorts(DATA)
    sources = [s for s in pool if s != target]
    g = ts.calibrated_scores(DATA, target, sources, K=5)
    L = np.flatnonzero(pc.labeled_mask(t))
    rng = np.random.default_rng([seed, m, 11, sum(map(ord, target))])
    lo_t, hi_t = transfer
    budgets = {"budget_mean": BUDGETS[m], "budget_target": per_target_budget}
    fb = {e: Tally() for e in ESTIMATORS}
    bm = {(b, e): Tally() for b in budgets for e in ESTIMATORS}
    replay = {"accept": 0, "cover": 0, "widths": [], "labels": []}
    pair = {e: [] for e in ESTIMATORS}  # fallback covered minus budget_mean covered, per trial
    for _ in range(trials):
        order = rng.permutation(L)
        first = order[:m]
        r = t["y"][first] - g[first]
        se = r.std(ddof=1) / math.sqrt(m)
        z = r.mean() / se if se > 0 else (0.0 if abs(r.mean()) == 0 else math.inf)
        accept = abs(z) <= 1.96
        if not accept:
            pick = order[:300]
            unl = np.ones(len(t["f"]), bool)
            unl[pick] = False
            args300 = (t["y"][pick], t["f"][pick], t["f"][unl])
        fb_cov = {}
        for e in ESTIMATORS:
            iv = (lo_t, hi_t) if accept else interval(e, *args300, 5)
            fb_cov[e] = fb[e].add(iv, theta)
        lo_r, hi_r = (lo_t, hi_t) if accept else interval("first", *args300, 5)
        replay["accept"] += int(accept)
        replay["cover"] += int(lo_r <= theta <= hi_r)
        replay["widths"].append(hi_r - lo_r)
        replay["labels"].append(m if accept else 300)
        for b, nb in budgets.items():
            pick = order[:nb]
            unl = np.ones(len(t["f"]), bool)
            unl[pick] = False
            for e in ESTIMATORS:
                c = bm[(b, e)].add(interval(e, t["y"][pick], t["f"][pick], t["f"][unl], 5), theta)
                if b == "budget_mean" and fb_cov[e] is not None and c is not None:
                    pair[e].append(fb_cov[e] - c)
    return {"target": target, "seed": seed, "m": m, "trials": trials, "budgets": budgets,
            "replay_first": {"accept_rate": replay["accept"] / trials, "coverage": replay["cover"] / trials,
                             "mean_width": float(np.mean(replay["widths"])), "mean_labels": float(np.mean(replay["labels"]))},
            "fallback": {e: fb[e].out() for e in ESTIMATORS},
            "budget_matched": {b: {e: bm[(b, e)].out() for e in ESTIMATORS} for b in budgets},
            "paired_diff_budget_mean": {e: {"n": len(v), "sum": int(np.sum(v)), "sumsq": int(np.sum(np.square(v))),
                                            "discordant_fb_only": int(np.sum(np.array(v) == 1)),
                                            "discordant_strat_only": int(np.sum(np.array(v) == -1))}
                                        for e, v in pair.items()}}


# P3: matched-truth coverage sweep inside the 1,000 labeled rows

def p3_job(args):
    system, n, trials = args
    t = DATA[system]
    L = np.flatnonzero(pc.labeled_mask(t))
    yP, fP = t["y"][L], t["f"][L]
    theta = float(yP.mean())
    rng = np.random.default_rng([2026, 12, 12, 3, n])  # same positions for every system
    tallies = {e: Tally() for e in ESTIMATORS}
    for _ in range(trials):
        perm = rng.permutation(len(L))
        pick, rest = perm[:n], perm[n:]
        for e in ESTIMATORS:
            tallies[e].add(interval(e, yP[pick], fP[pick], fP[rest], 5), theta)
    return {"system": system, "n": n, "trials": trials, "truth": theta, **{e: tallies[e].out() for e in ESTIMATORS}}


# P4: 1/n width scaling on the sealed control design

def p4_job(args):
    target, n, trials = args
    t = DATA[target]
    theta = pc.truth(DATA, target)
    L = np.flatnonzero(pc.labeled_mask(t))
    rng = np.random.default_rng([2026, 12, 12, 4, n, sum(map(ord, target))])
    tallies = {e: Tally() for e in ("first", "paper")}
    for _ in range(trials):
        pick = rng.choice(L, n, replace=False)
        unl = np.ones(len(t["f"]), bool)
        unl[pick] = False
        for e in tallies:
            tallies[e].add(interval(e, t["y"][pick], t["f"][pick], t["f"][unl], 5), theta)
    return {"target": target, "n": n, "trials": trials, **{e: tallies[e].out() for e in tallies}}


def merge_tally(rows, e):
    k = sum(r[e]["covered"] for r in rows)
    n = sum(r[e]["scored"] for r in rows)
    wsum = sum((r[e]["mean_width"] or 0.0) * (r[e]["scored"] - r[e]["nan_intervals"]) for r in rows)
    wn = sum(r[e]["scored"] - r[e]["nan_intervals"] for r in rows)
    return {"scored": n, "covered": k, "coverage": k / n if n else None, "coverage_cp": cp(k, n),
            "mean_width": wsum / wn if wn else None,
            "glide_skipped_sparse": sum(r[e]["glide_skipped_sparse"] for r in rows),
            "nan_intervals": sum(r[e]["nan_intervals"] for r in rows),
            "glide_failed": sum(r[e]["glide_failed"] for r in rows)}


def loglog_n_at_width(ns, widths, target_w):
    """n at which the mean width equals target_w, by log-log interpolation; None outside the grid."""
    x, yv = np.log(np.array(ns, float)), np.log(np.array(widths, float))
    tw = math.log(target_w)
    for i in range(len(x) - 1):
        a, b = yv[i], yv[i + 1]
        if (a - tw) * (b - tw) <= 0 and a != b:
            return float(math.exp(x[i] + (tw - a) * (x[i + 1] - x[i]) / (b - a)))
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ratings")
    ap.add_argument("out")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=False)
    t0 = time.time()
    prog = open(os.path.join(a.out, "progress.jsonl"), "x")

    def log(**kw):
        prog.write(json.dumps({**kw, "elapsed_s": round(time.time() - t0, 1)}) + "\n")
        prog.flush()

    data = pc.load(a.ratings)
    pool, evaluation = ts.cohorts(data)
    ext = os.path.join(PKG, "results", "extension-run1")
    zero = {r["target"]: r for r in json.load(open(os.path.join(ext, "zero_label_per_target.json")))["primary_all_sources_K5"]}
    lab = json.load(open(os.path.join(ext, "labeled_per_target.json")))
    sealed_summary = json.load(open(os.path.join(ext, "summary.json")))
    seeds = [0, 1, 2, 3, 4]
    p1_trials, p2_trials, p3_trials, p4_trials = (1000, 1000, 2000, 1000) if not a.smoke else (3, 3, 3, 3)
    targets = evaluation if not a.smoke else evaluation[:2]
    sweep_n = SWEEP_N if not a.smoke else (25, 300)
    scaling_n = SCALING_N if not a.smoke else (25, 300)
    p2_seeds = seeds if not a.smoke else [0]

    with ProcessPoolExecutor(a.workers, initializer=_init, initargs=(a.ratings,)) as ex:
        # P1
        jobs = [(s, seed, p1_trials, alloc) for s in pc.DEV_SYSTEMS for seed in seeds for alloc in ("prop", "srs")]
        p1 = list(ex.map(p1_job, jobs))
        log(stage="p1_done", jobs=len(p1))
        p1_out = {}
        for s in pc.DEV_SYSTEMS:
            p1_out[s] = {}
            for alloc in ("prop", "srs"):
                rows = [r for r in p1 if r["system"] == s and r["allocation"] == alloc]
                p1_out[s][alloc] = {e: {**merge_tally(rows, e),
                                        "seed_width_range": [min(r[e]["mean_width"] or math.inf for r in rows),
                                                             max(r[e]["mean_width"] or -math.inf for r in rows)]}
                                    for e in ESTIMATORS}
        prop_w = p1_out["RTR-10"]["prop"]["paper"]["mean_width"]
        p1_verdict = "prop_within_tolerance" if abs(prop_w - FIG2_TARGET) <= FIG2_TOL else "prop_outside_tolerance"
        with open(os.path.join(a.out, "prop_rerun.json"), "x") as f:
            json.dump({"runs": p1, "pooled": p1_out, "verdict": p1_verdict, "figure2_target": FIG2_TARGET, "tolerance": FIG2_TOL}, f, indent=1)

        # P2
        jobs = []
        for tg in targets:
            iv = zero[tg]["strat"]["intervals"]["between_t"]
            for m in (50, 100):
                nb_t = int(round(lab["check_then_act"][tg][str(m)]["mean_labels"]))
                jobs += [(tg, seed, m, p2_trials, (iv["lo"], iv["hi"]), nb_t) for seed in p2_seeds]
        p2 = list(ex.map(p2_job, jobs))
        log(stage="p2_done", jobs=len(p2))
        replay_max_diff = 0.0
        if not a.smoke:
            for r in p2:
                sealed = lab["check_then_act"][r["target"]][str(r["m"])]["per_seed"][r["seed"]]
                for k in ("accept_rate", "coverage", "mean_width", "mean_labels"):
                    replay_max_diff = max(replay_max_diff, abs(sealed[k] - r["replay_first"][k]))
            if replay_max_diff > 1e-12:
                raise SystemExit(f"check-then-act replay differs from the sealed run by {replay_max_diff}; stopping")
        p2_out = {}
        for m in (50, 100):
            per_target = {}
            for tg in targets:
                rows = [r for r in p2 if r["target"] == tg and r["m"] == m]
                blk = {"fallback": {e: merge_tally([{e: r["fallback"][e]} for r in rows], e) for e in ESTIMATORS},
                       "budget_matched": {b: {e: merge_tally([{e: r["budget_matched"][b][e]} for r in rows], e) for e in ESTIMATORS}
                                          for b in ("budget_mean", "budget_target")},
                       "budget_target_labels": rows[0]["budgets"]["budget_target"],
                       "fallback_mean_labels": float(np.mean([r["replay_first"]["mean_labels"] for r in rows]))}
                pd_ = {}
                for e in ESTIMATORS:
                    n = sum(r["paired_diff_budget_mean"][e]["n"] for r in rows)
                    s = sum(r["paired_diff_budget_mean"][e]["sum"] for r in rows)
                    ss = sum(r["paired_diff_budget_mean"][e]["sumsq"] for r in rows)
                    mean = s / n
                    var = (ss - n * mean * mean) / (n - 1) / n if n > 1 else float("nan")
                    pd_[e] = {"n": n, "mean": mean, "var_of_mean": var,
                              "discordant_fb_only": sum(r["paired_diff_budget_mean"][e]["discordant_fb_only"] for r in rows),
                              "discordant_strat_only": sum(r["paired_diff_budget_mean"][e]["discordant_strat_only"] for r in rows)}
                blk["paired_diff_budget_mean"] = pd_
                per_target[tg] = blk
            agg = {}
            for e in ESTIMATORS:
                d = [per_target[tg]["paired_diff_budget_mean"][e] for tg in targets]
                mean = float(np.mean([x["mean"] for x in d]))
                se = math.sqrt(sum(x["var_of_mean"] for x in d)) / len(d)
                fbc = [per_target[tg]["fallback"][e]["coverage"] for tg in targets]
                bmc = [per_target[tg]["budget_matched"]["budget_mean"][e]["coverage"] for tg in targets]
                btc = [per_target[tg]["budget_matched"]["budget_target"][e]["coverage"] for tg in targets]
                fbw = float(np.mean([per_target[tg]["fallback"][e]["mean_width"] for tg in targets]))
                bmw = float(np.mean([per_target[tg]["budget_matched"]["budget_mean"][e]["mean_width"] for tg in targets]))
                lo, hi = mean - 1.959963984540054 * se, mean + 1.959963984540054 * se
                ratio = fbw / bmw
                if lo > 0 and ratio <= 1.0:
                    verdict = "fallback_better"
                elif hi < 0 and ratio >= 1.0:
                    verdict = "budget_matched_stratppi_better"
                else:
                    verdict = "trade_off"
                worst_fb = targets[int(np.argmin(fbc))]
                worst_bm = targets[int(np.argmin(bmc))]
                agg[e] = {"mean_coverage_fallback": float(np.mean(fbc)), "mean_coverage_budget_mean": float(np.mean(bmc)),
                          "mean_coverage_budget_target": float(np.mean(btc)),
                          "paired_diff_mean": mean, "paired_diff_interval_trial_randomness": [lo, hi],
                          "mean_width_fallback": fbw, "mean_width_budget_mean": bmw, "width_ratio_fallback_over_budget": ratio,
                          "worst_fallback": {"target": worst_fb, **{k: per_target[worst_fb]["fallback"][e][k] for k in ("coverage", "coverage_cp")}},
                          "worst_budget_mean": {"target": worst_bm, **{k: per_target[worst_bm]["budget_matched"]["budget_mean"][e][k] for k in ("coverage", "coverage_cp")}},
                          "glide_skipped_sparse": {"fallback": sum(per_target[tg]["fallback"][e]["glide_skipped_sparse"] for tg in targets),
                                                   "budget_mean": sum(per_target[tg]["budget_matched"]["budget_mean"][e]["glide_skipped_sparse"] for tg in targets)},
                          "glide_failed": {"fallback": sum(per_target[tg]["fallback"][e]["glide_failed"] for tg in targets),
                                           "budget_mean": sum(per_target[tg]["budget_matched"]["budget_mean"][e]["glide_failed"] for tg in targets)},
                          "verdict": verdict}
            p2_out[str(m)] = {"budget_mean_labels": BUDGETS[m], "per_target": per_target, "aggregate": agg}
        with open(os.path.join(a.out, "budget_matched.json"), "x") as f:
            json.dump({"runs": p2, "by_m": p2_out, "replay_max_abs_diff": replay_max_diff}, f, indent=1)

        # P3
        systems = pool if not a.smoke else pool[:2]
        jobs = [(s, n, p3_trials) for s in systems for n in sweep_n]
        p3 = list(ex.map(p3_job, jobs))
        log(stage="p3_done", jobs=len(p3))
        p3_out = {}
        for e in ESTIMATORS:
            by_n = {}
            for n in sweep_n:
                rows = [r for r in p3 if r["n"] == n]
                per_sys = {r["system"]: {k: r[e][k] for k in ("coverage", "coverage_cp", "mean_width", "glide_skipped_sparse", "nan_intervals", "glide_failed")} for r in rows}
                by_n[str(n)] = {"pooled": merge_tally(rows, e), "per_system": per_sys,
                                "systems_upper_below_095": sorted(s for s, v in per_sys.items() if v["coverage_cp"] and v["coverage_cp"][1] < 0.95)}
            def smallest(cond):
                for i, n in enumerate(sweep_n):
                    if all(cond(by_n[str(n2)]) for n2 in sweep_n[i:]):
                        return n
                return None
            p3_out[e] = {"by_n": by_n,
                         "smallest_n_pooled_upper_ge_095": smallest(lambda b: b["pooled"]["coverage_cp"][1] >= 0.95),
                         "smallest_n_pooled_point_ge_095": smallest(lambda b: b["pooled"]["coverage"] >= 0.95),
                         "smallest_n_every_system_upper_ge_095": smallest(lambda b: not b["systems_upper_below_095"])}
        with open(os.path.join(a.out, "coverage_sweep.json"), "x") as f:
            json.dump({"runs": p3, "by_estimator": p3_out, "grid": list(sweep_n), "trials_per_system": p3_trials}, f, indent=1)

        # P4
        jobs = [(tg, n, p4_trials) for tg in targets for n in scaling_n]
        p4 = list(ex.map(p4_job, jobs))
        log(stage="p4_done", jobs=len(p4))
    sealed_neq = sealed_summary["labels_equivalent_stratppi"]["per_target"]
    p4_out = {}
    for e in ("first", "paper"):
        per = {}
        for tg in targets:
            rows = sorted((r for r in p4 if r["target"] == tg), key=lambda r: r["n"])
            rows = [r for r in rows if r[e]["mean_width"] is not None]  # a grid point with no finite interval is dropped
            ns = [r["n"] for r in rows]
            ws = [r[e]["mean_width"] for r in rows]
            slope = float(np.polyfit(np.log(ns), np.log(ws), 1)[0])
            tw = zero[tg]["strat"]["intervals"]["between_t"]["width"]
            w300 = ws[ns.index(300)]
            per[tg] = {"n": ns, "mean_width": ws, "loglog_slope": slope, "transfer_width": tw,
                       "empirical_n_eq": loglog_n_at_width(ns, ws, tw), "formula_n_eq_sealed": sealed_neq.get(tg),
                       "formula_n_eq_this_run": 300 * (w300 / tw) ** 2,
                       "predicted_over_observed_width": {str(n): w300 * math.sqrt(300 / n) / w for n, w in zip(ns, ws)}}
        emp = [v["empirical_n_eq"] for v in per.values()]
        emp_in = [x for x in emp if x is not None]
        med_slope = float(np.median([v["loglog_slope"] for v in per.values()]))
        med_emp = float(np.median([x if x is not None else math.inf for x in emp]))
        med_formula = float(np.median([v["formula_n_eq_this_run"] for v in per.values()]))
        holds = -0.55 <= med_slope <= -0.45 and abs(med_emp - med_formula) <= 0.15 * med_formula
        p4_out[e] = {"per_target": per, "median_slope": med_slope,
                     "slope_range": [min(v["loglog_slope"] for v in per.values()), max(v["loglog_slope"] for v in per.values())],
                     "median_empirical_n_eq": med_emp, "median_formula_n_eq_this_run": med_formula,
                     "targets_outside_grid": len(emp) - len(emp_in),
                     "verdict": "scaling_holds" if holds else "scaling_departs"}
    with open(os.path.join(a.out, "width_scaling.json"), "x") as f:
        json.dump({"runs": p4, "by_estimator": p4_out, "grid": list(scaling_n), "trials": p4_trials}, f, indent=1)

    summary = {
        "smoke": a.smoke,
        "p1_prop_rerun": {"verdict": p1_verdict, "RTR-10": p1_out["RTR-10"], "Post-6": p1_out["Post-6"]},
        "p2_budget_matched": {m: v["aggregate"] for m, v in p2_out.items()},
        "p2_replay_max_abs_diff": replay_max_diff,
        "p3_coverage_sweep": {e: {k: v for k, v in p3_out[e].items() if k != "by_n"} |
                              {"pooled_by_n": {n: p3_out[e]["by_n"][n]["pooled"] for n in p3_out[e]["by_n"]}} for e in ESTIMATORS},
        "p4_width_scaling": {e: {k: v for k, v in p4_out[e].items() if k != "per_target"} for e in p4_out},
        "elapsed_s": round(time.time() - t0, 1),
    }
    with open(os.path.join(a.out, "summary.json"), "x") as f:
        json.dump(summary, f, indent=1)
    log(stage="done")
    prog.close()
    print("P1", p1_verdict, "RTR-10 prop paper width", round(prop_w, 4))
    for m, v in p2_out.items():
        x = v["aggregate"]["first"]
        print(f"P2 m={m}", x["verdict"], round(x["mean_coverage_fallback"], 4), round(x["mean_coverage_budget_mean"], 4),
              round(x["mean_width_fallback"], 4), round(x["mean_width_budget_mean"], 4))
    for e in ESTIMATORS:
        print("P3", e, p3_out[e]["smallest_n_pooled_upper_ge_095"], p3_out[e]["smallest_n_every_system_upper_ge_095"])
    for e in p4_out:
        print("P4", e, p4_out[e]["verdict"], round(p4_out[e]["median_slope"], 3), p4_out[e]["median_empirical_n_eq"])


if __name__ == "__main__":
    main()
