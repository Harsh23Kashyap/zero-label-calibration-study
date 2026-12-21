"""Independent validator for the AMENDMENT-5 run (the AMENDMENT-4 analyses P1 to P4 with GLIDE failures counted).

Written from AMENDMENT-4.md, AMENDMENT-5.md, PROTOCOL.md and the StratPPI paper (section 4). It imports nothing
from src/ or scripts/. ratings.csv loading comes from validate/validate_extension.py and this validator's StratPPI
from validate/validate_amendment3.py (both validator code).
Exact checks (deterministic, from raw outputs and ratings.csv):
- hashes: ratings.csv, the receipt's input hash and exit code, the six seals;
- every per-run tally: coverage = covered / scored, its Clopper-Pearson interval, pooled sums over seeds, systems
  and targets, and the pooled mean width;
- P1: pooled from the 20 runs, seed width ranges, the decision rule;
- P2: the replayed fallback equals the sealed per-seed check-then-act values (extension-run1), the fallback's first
  convention equals the replay, budgets from the sealed mean labels, paired-difference identities (sum = covered
  difference = discordant difference, sumsq = discordant total), per-target and aggregate numbers, the normal
  interval, width ratio, worst targets, GLIDE counts and the decision rule;
- P3: each system's truth from the 1,000 labels, pooled and per-system numbers, the three smallest-n rules;
- P4: transfer widths from the sealed zero-label file, both formula n_eq values, predicted over observed width,
  least-squares slopes, empirical n_eq by log-log interpolation, medians and the decision rule;
- summary.json equals the four detail files.
Fresh Monte Carlo (own RNG, compared by tolerance): P1 RTR-10 proportional and SRS widths and coverage; P2
budget-matched StratPPI at 76 and 126 labels on all 17 targets; P3 pooled coverage at n = 76, 126 and 500 on all
19 systems; P4 widths at n = 78 and 300 on all 17 targets.
Then plants corruptions and requires each to fail a check that passes on the clean outputs.

Version 2. Version 1 (validate/superseded/validate_amendment5.v1.py) bounded fresh widths by fixed amounts (P1 0.0008,
P2 1%, P4 1.5%); at n = 78 the per-draw width SD is about 12% of the mean, so a 200-draw fresh mean of Post-3 missed
the 1.5% bound by Monte Carlo error alone. Version 2 bounds each fresh width by 4.5 sigma of the combined Monte Carlo
error from its own per-draw width SD, and draws 1,000 trials for P4 instead of 200.

Usage: python3 validate/validate_amendment5.py <ratings.csv> <run_dir> <out.json> [--trials 1000] [--procs 6]
"""
import argparse
import copy
import gzip
import json
import math
import os
import sys
from multiprocessing import Pool

import numpy as np
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from validate_amendment3 import strat_ppi  # noqa: E402  (validator code, not the producer)
from validate_extension import RATINGS_SHA, load_ratings, sha  # noqa: E402

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.abspath(os.path.join(PKG, "..", "..", "toolkit")))
from prt import integrity  # noqa: E402

R = os.path.join(PKG, "results")
SEALED = os.path.join(R, "extension-run1")
NONRANDOM = ("RTR-1", "RTR-3", "RTR-5", "RTR-7")
DEV = ("RTR-10", "Post-6")
EVAL = ("LLM-as-retriever", "Post+auto_ais_reranking", "Post-1", "Post-2", "Post-3", "Post-4", "Post-5", "Post-7",
        "Post-8", "RTR+auto_ais_reranking", "RTR-2", "RTR-4", "RTR-6", "RTR-8", "RTR-9", "RTR-11", "RTR-12")
SEALS = ("results/freeze.json", "results/amendment-1-freeze.json", "results/amendment-2-freeze.json",
         "results/amendment-3-freeze.json", "results/amendment-4-freeze.json", "results/amendment-5-freeze.json")
ESTS = ("first", "paper", "glide")
CONV = {"first": dict(edges="pool", weights="pool", clip=True, merge="misc"),
        "paper": dict(edges="population", weights="population", clip=False, merge="nearest")}
P3_GRID = [25, 50, 76, 100, 126, 150, 200, 300, 400, 500]
P4_GRID = [25, 50, 78, 100, 150, 200, 300, 400, 500]
TOL = 1e-9
Z975 = 1.959963984540054
_D = {}


def cp(k, n):
    lo = 0.0 if k == 0 else float(stats.beta.ppf(0.025, k, n - k + 1))
    hi = 1.0 if k == n else float(stats.beta.ppf(0.975, k + 1, n - k))
    return [lo, hi]


def close(a, b, tol=TOL):
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(close(x, y, tol) for x, y in zip(a, b))
    a, b = float(a), float(b)
    if math.isnan(a) or math.isnan(b):
        return math.isnan(a) and math.isnan(b)
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def tally_ok(t, bad, where):
    """coverage = covered / scored and its Clopper-Pearson interval."""
    if t["scored"] == 0:
        return
    if not close(t["coverage"], t["covered"] / t["scored"]):
        bad.append(f"{where}: coverage != covered / scored")
    if not close(t["coverage_cp"], cp(t["covered"], t["scored"]), 1e-7):
        bad.append(f"{where}: Clopper-Pearson interval")


def pool_tallies(ts):
    """Pooled tally over runs; mean width weighted by each run's finite intervals."""
    scored = sum(t["scored"] for t in ts)
    covered = sum(t["covered"] for t in ts)
    fin = [t["scored"] - t["nan_intervals"] for t in ts]
    wsum = sum(f for f, t in zip(fin, ts) if f > 0)
    mw = sum(f * t["mean_width"] for f, t in zip(fin, ts) if f > 0) / wsum if wsum else float("nan")
    return {"scored": scored, "covered": covered, "mean_width": mw,
            "nan_intervals": sum(t["nan_intervals"] for t in ts),
            "glide_skipped_sparse": sum(t["glide_skipped_sparse"] for t in ts),
            "glide_failed": sum(t["glide_failed"] for t in ts)}


def same_pool(rep, mine, bad, where):
    for k in ("scored", "covered", "nan_intervals", "glide_skipped_sparse", "glide_failed"):
        if rep.get(k) != mine[k]:
            bad.append(f"{where}: {k} {rep.get(k)} != {mine[k]}")
    if not close(rep["mean_width"], mine["mean_width"], 1e-9):
        bad.append(f"{where}: pooled mean width")
    tally_ok(rep, bad, where)


def check(checks, name, ok, detail=""):
    checks.append({"name": name, "ok": bool(ok), "detail": detail if not ok else (detail or "")})


# ---- fresh Monte Carlo workers (own generator stream, seed 515)

def _init(ratings):
    with open(ratings, "rb") as fh:
        _D["data"] = load_ratings(fh.read())


def _width_cov(lo, hi, truth):
    if not (math.isfinite(lo) and math.isfinite(hi)):
        return None, False
    return hi - lo, lo <= truth <= hi


def mc_p1(args):
    alloc, trials = args
    d = _D["data"]["RTR-10"]
    f, y = d["f"], d["y"]
    lab = np.flatnonzero(~np.isnan(y))
    truth = float(y[lab].mean())
    e = np.quantile(f, np.linspace(0, 1, 11)[1:-1])
    s_all, s_lab = np.searchsorted(e, f, side="right"), np.searchsorted(e, f[lab], side="right")
    w = np.bincount(s_all, minlength=10) / len(f)
    raw = w * 300
    nk = np.floor(raw).astype(int)
    nk[np.argsort(-(raw - nk), kind="stable")[:300 - nk.sum()]] += 1
    rng = np.random.default_rng([515, 1, 0 if alloc == "prop" else 1])
    out = {k: {"w": [], "c": 0, "n": 0} for k in CONV}
    for _ in range(trials):
        if alloc == "prop":
            pick = np.concatenate([rng.choice(lab[s_lab == k], nk[k], replace=False) for k in range(10)])
        else:
            pick = rng.choice(lab, 300, replace=False)
        m = np.ones(len(f), bool)
        m[pick] = False
        for k, c in CONV.items():
            lo, hi, _ = strat_ppi(y[pick], f[pick], f[m], K=10, **c)
            wd, cv = _width_cov(lo, hi, truth)
            out[k]["n"] += 1
            out[k]["c"] += int(cv)
            if wd is not None:
                out[k]["w"].append(wd)
    return alloc, {k: {"coverage": v["c"] / v["n"], "mean_width": float(np.mean(v["w"])), "sd_width": float(np.std(v["w"], ddof=1)),
                       "finite": len(v["w"]), "n": v["n"]} for k, v in out.items()}


def mc_labels_pool(args):
    """P2 and P4 design: n of the target's 1,000 labeled rows, pool = every other row of the 3,610."""
    tag, t, n, trials = args
    d = _D["data"][t]
    f, y = d["f"], d["y"]
    lab = np.flatnonzero(~np.isnan(y))
    truth = float(y[lab].mean())
    rng = np.random.default_rng([515, 2 if tag == "p2" else 4, n, sum(map(ord, t))])
    out = {k: {"w": [], "c": 0, "n": 0} for k in CONV}
    for _ in range(trials):
        pick = rng.choice(lab, n, replace=False)
        m = np.ones(len(f), bool)
        m[pick] = False
        for k, c in CONV.items():
            lo, hi, _ = strat_ppi(y[pick], f[pick], f[m], K=5, **c)
            wd, cv = _width_cov(lo, hi, truth)
            out[k]["n"] += 1
            out[k]["c"] += int(cv)
            if wd is not None:
                out[k]["w"].append(wd)
    return tag, t, n, {k: {"coverage": v["c"] / v["n"], "mean_width": float(np.mean(v["w"])) if v["w"] else None,
                           "sd_width": float(np.std(v["w"], ddof=1)) if len(v["w"]) > 1 else None,
                           "finite": len(v["w"]), "n": v["n"]} for k, v in out.items()}


def mc_p3(args):
    """P3 design: population = the 1,000 labeled rows; n labels, pool = the other 1,000 - n."""
    t, n, trials = args
    d = _D["data"][t]
    lab = np.flatnonzero(~np.isnan(d["y"]))
    f, y = d["f"][lab], d["y"][lab]
    truth = float(y.mean())
    rng = np.random.default_rng([515, 3, n, sum(map(ord, t))])
    out = {k: {"c": 0, "n": 0} for k in CONV}
    for _ in range(trials):
        p = rng.permutation(len(lab))
        a, b = p[:n], p[n:]
        for k, c in CONV.items():
            lo, hi, _ = strat_ppi(y[a], f[a], f[b], K=5, **c)
            out[k]["n"] += 1
            out[k]["c"] += int(_width_cov(lo, hi, truth)[1])
    return t, n, out


def fresh_mc(ratings, trials, procs):
    jobs_p1 = [("prop", trials), ("srs", trials)]
    jobs_lp = [("p2", t, n, trials) for t in EVAL for n in (76, 126)] + [("p4", t, n, trials) for t in EVAL for n in (78, 300)]
    systems = EVAL + DEV
    jobs_p3 = [(t, n, trials) for t in systems for n in (76, 126, 500)]
    with Pool(procs, initializer=_init, initargs=(ratings,)) as pool:
        p1 = dict(pool.map(mc_p1, jobs_p1))
        lp = pool.map(mc_labels_pool, jobs_lp, chunksize=2)
        p3 = pool.map(mc_p3, jobs_p3, chunksize=2)
    out = {"trials": trials, "p1": p1, "p2": {}, "p4": {}, "p3": {}}
    for tag, t, n, r in lp:
        out[tag].setdefault(str(n), {})[t] = r
    for t, n, r in p3:
        out["p3"].setdefault(str(n), {})[t] = r
    return out


# ---- exact checks

def ols_slope(n, w):
    x, yv = np.log(np.asarray(n, float)), np.log(np.asarray(w, float))
    return float(np.polyfit(x, yv, 1)[0])


def emp_neq(n, w, target):
    """n at which the width curve crosses target, by log-log interpolation; None outside the grid."""
    for i in range(len(n) - 1):
        a, b = w[i], w[i + 1]
        if (a - target) * (b - target) <= 0 and a != b:
            fr = (math.log(target) - math.log(a)) / (math.log(b) - math.log(a))
            return math.exp(math.log(n[i]) + fr * (math.log(n[i + 1]) - math.log(n[i])))
    return None


def median_inf(vals):
    return float(np.median([math.inf if v is None else v for v in vals]))


def validate(ctx, out, data, mc):
    checks = []
    ck = lambda name, ok, detail="": check(checks, name, ok, detail)  # noqa: E731
    p1, p2, p3, p4, summ = out["prop_rerun.json"], out["budget_matched.json"], out["coverage_sweep.json"], out["width_scaling.json"], out["summary.json"]
    sealed_lab, sealed_zero = ctx["sealed_lab"], ctx["sealed_zero"]

    # hashes and seals
    ck("ratings.csv sha256 equals the environment/README value", ctx["ratings_sha"] == RATINGS_SHA, ctx["ratings_sha"])
    rc = ctx["receipt"]
    ok = rc.get("returncode") == 0 and RATINGS_SHA in json.dumps(rc.get("input_sha256", {}))
    ck("receipt: exit 0 and the input hash is ratings.csv", ok, f"rc={rc.get('returncode')}")
    ck("seals: protocol and amendment-1 to amendment-5 intact", not any(ctx["seals"].values()), json.dumps(ctx["seals"]))
    lab_ok = all(int((~np.isnan(data[t]["y"])).sum()) == 1000 and len(data[t]["y"]) == 3610 for t in EVAL + DEV)
    ck("19 randomly labeled systems: 3,610 rows and 1,000 labels each", lab_ok)

    # P1
    bad = []
    runs = p1["runs"]
    keys = sorted((r["system"], r["allocation"], r["seed"]) for r in runs)
    if keys != sorted((s, a, k) for s in DEV for a in ("prop", "srs") for k in range(5)):
        bad.append("run set is not {RTR-10, Post-6} x {prop, srs} x seeds 0 to 4")
    for r in runs:
        for e in ESTS:
            tally_ok(r[e], bad, f"P1 {r['system']} {r['allocation']} s{r['seed']} {e}")
            if e != "glide" and r[e]["scored"] != r["trials"]:
                bad.append(f"P1 {r['system']} {r['allocation']} s{r['seed']} {e}: scored != trials")
    for s in DEV:
        for a in ("prop", "srs"):
            rs = [r for r in runs if r["system"] == s and r["allocation"] == a]
            for e in ESTS:
                rep = p1["pooled"][s][a][e]
                same_pool(rep, pool_tallies([r[e] for r in rs]), bad, f"P1 pooled {s} {a} {e}")
                ws = [r[e]["mean_width"] for r in rs if r[e]["scored"] > 0]
                if not close(rep["seed_width_range"], [min(ws), max(ws)]):
                    bad.append(f"P1 {s} {a} {e}: seed width range")
    w = p1["pooled"]["RTR-10"]["prop"]["paper"]["mean_width"]
    v = "prop_within_tolerance" if abs(w - 0.078) <= 0.006 else "prop_outside_tolerance"
    if p1["verdict"] != v or p1["figure2_target"] != 0.078 or p1["tolerance"] != 0.006:
        bad.append(f"P1 verdict {p1['verdict']} != {v}")
    ck("P1: 20 runs, every tally, pooled numbers, seed ranges and the decision rule recomputed exactly", not bad, "; ".join(bad[:6]))

    # P2
    bad = []
    runs = p2["runs"]
    keys = sorted((r["target"], r["m"], r["seed"]) for r in runs)
    if keys != sorted((t, m, s) for t in EVAL for m in (50, 100) for s in range(5)):
        bad.append("run set is not 17 targets x m in {50, 100} x seeds 0 to 4")
    maxdiff = 0.0
    budget_mean = {}
    for m in (50, 100):
        ml = [sealed_lab["check_then_act"][t][str(m)]["mean_labels"] for t in EVAL]
        budget_mean[m] = int(math.floor(float(np.mean(ml))))
        if p2["by_m"][str(m)]["budget_mean_labels"] != budget_mean[m]:
            bad.append(f"P2 m={m}: budget_mean_labels {p2['by_m'][str(m)]['budget_mean_labels']} != {budget_mean[m]}")
    for r in runs:
        t, m, s = r["target"], r["m"], r["seed"]
        if t not in EVAL:
            bad.append(f"P2 run for {t}, not an evaluation target")
            continue
        sealed = sealed_lab["check_then_act"][t][str(m)]["per_seed"][s]
        for k in ("accept_rate", "coverage", "mean_width", "mean_labels"):
            maxdiff = max(maxdiff, abs(r["replay_first"][k] - sealed[k]))
        bt = int(round(sealed_lab["check_then_act"][t][str(m)]["mean_labels"]))
        if r["budgets"] != {"budget_mean": budget_mean[m], "budget_target": bt}:
            bad.append(f"P2 {t} m={m} s{s}: budgets {r['budgets']}")
        fb = r["fallback"]["first"]
        if not (close(fb["coverage"], r["replay_first"]["coverage"]) and close(fb["mean_width"], r["replay_first"]["mean_width"])):
            bad.append(f"P2 {t} m={m} s{s}: fallback first != replay")
        for e in ESTS:
            tally_ok(r["fallback"][e], bad, f"P2 {t} m={m} s{s} fallback {e}")
            for b in ("budget_mean", "budget_target"):
                tally_ok(r["budget_matched"][b][e], bad, f"P2 {t} m={m} s{s} {b} {e}")
            pd = r["paired_diff_budget_mean"][e]
            fbt, bmt = r["fallback"][e], r["budget_matched"]["budget_mean"][e]
            if pd["sum"] != pd["discordant_fb_only"] - pd["discordant_strat_only"] or pd["sumsq"] != pd["discordant_fb_only"] + pd["discordant_strat_only"]:
                bad.append(f"P2 {t} m={m} s{s} {e}: paired sum/sumsq vs discordant")
            if e != "glide" and (pd["n"] != r["trials"] or pd["sum"] != fbt["covered"] - bmt["covered"]):
                bad.append(f"P2 {t} m={m} s{s} {e}: paired sum != covered difference")
            if e == "glide" and pd["n"] > min(fbt["scored"], bmt["scored"]):
                bad.append(f"P2 {t} m={m} s{s} glide: paired n above scored")
    if maxdiff > 1e-12 or not close(p2["replay_max_abs_diff"], maxdiff, 1e-15):
        bad.append(f"P2 replay max diff {maxdiff} (reported {p2['replay_max_abs_diff']})")
    for m in (50, 100):
        bm = p2["by_m"][str(m)]
        rs = {t: [r for r in runs if r["target"] == t and r["m"] == m] for t in EVAL}
        for t in EVAL:
            pt = bm["per_target"][t]
            for e in ESTS:
                same_pool(pt["fallback"][e], pool_tallies([r["fallback"][e] for r in rs[t]]), bad, f"P2 {t} m={m} fallback {e}")
                for b in ("budget_mean", "budget_target"):
                    same_pool(pt["budget_matched"][b][e], pool_tallies([r["budget_matched"][b][e] for r in rs[t]]), bad, f"P2 {t} m={m} {b} {e}")
                pdp = pt["paired_diff_budget_mean"][e]
                tot = {k: sum(r["paired_diff_budget_mean"][e][k] for r in rs[t])
                       for k in ("n", "sum", "sumsq", "discordant_fb_only", "discordant_strat_only")}
                for k in ("n", "discordant_fb_only", "discordant_strat_only"):
                    if pdp[k] != tot[k]:
                        bad.append(f"P2 {t} m={m} {e}: paired {k}")
                if not (close(pdp["mean"], tot["sum"] / tot["n"]) and close(
                        pdp["var_of_mean"], (tot["sumsq"] - tot["sum"] ** 2 / tot["n"]) / (tot["n"] - 1) / tot["n"])):
                    bad.append(f"P2 {t} m={m} {e}: paired mean or variance of the mean")
            if pt["budget_target_labels"] != int(round(sealed_lab["check_then_act"][t][str(m)]["mean_labels"])):
                bad.append(f"P2 {t} m={m}: budget_target_labels")
            if not close(pt["fallback_mean_labels"], sealed_lab["check_then_act"][t][str(m)]["mean_labels"]):
                bad.append(f"P2 {t} m={m}: fallback_mean_labels")
        for e in ESTS:
            ag = bm["aggregate"][e]
            cf = [bm["per_target"][t]["fallback"][e]["coverage"] for t in EVAL]
            cb = [bm["per_target"][t]["budget_matched"]["budget_mean"][e]["coverage"] for t in EVAL]
            ct = [bm["per_target"][t]["budget_matched"]["budget_target"][e]["coverage"] for t in EVAL]
            wf = [bm["per_target"][t]["fallback"][e]["mean_width"] for t in EVAL]
            wb = [bm["per_target"][t]["budget_matched"]["budget_mean"][e]["mean_width"] for t in EVAL]
            pds = [bm["per_target"][t]["paired_diff_budget_mean"][e] for t in EVAL]
            dm = [p["mean"] for p in pds]
            dv = [p["var_of_mean"] for p in pds]
            d_mean = float(np.mean(dm))
            half = Z975 * math.sqrt(sum(dv)) / len(EVAL)
            ratio = float(np.mean(wf)) / float(np.mean(wb))
            exp = {"mean_coverage_fallback": float(np.mean(cf)), "mean_coverage_budget_mean": float(np.mean(cb)),
                   "mean_coverage_budget_target": float(np.mean(ct)), "paired_diff_mean": d_mean,
                   "paired_diff_interval_trial_randomness": [d_mean - half, d_mean + half],
                   "mean_width_fallback": float(np.mean(wf)), "mean_width_budget_mean": float(np.mean(wb)),
                   "width_ratio_fallback_over_budget": ratio}
            for k, val in exp.items():
                if not close(ag[k], val, 1e-9):
                    bad.append(f"P2 m={m} {e}: {k} {ag[k]} != {val}")
            iw = int(np.argmin(cf))
            ib = int(np.argmin(cb))
            if ag["worst_fallback"]["target"] != EVAL[iw] or not close(ag["worst_fallback"]["coverage"], cf[iw]):
                bad.append(f"P2 m={m} {e}: worst fallback target")
            if ag["worst_budget_mean"]["target"] != EVAL[ib] or not close(ag["worst_budget_mean"]["coverage"], cb[ib]):
                bad.append(f"P2 m={m} {e}: worst budget-matched target")
            sk = {"fallback": sum(bm["per_target"][t]["fallback"][e]["glide_skipped_sparse"] for t in EVAL),
                  "budget_mean": sum(bm["per_target"][t]["budget_matched"]["budget_mean"][e]["glide_skipped_sparse"] for t in EVAL)}
            fl = {"fallback": sum(bm["per_target"][t]["fallback"][e]["glide_failed"] for t in EVAL),
                  "budget_mean": sum(bm["per_target"][t]["budget_matched"]["budget_mean"][e]["glide_failed"] for t in EVAL)}
            if ag["glide_skipped_sparse"] != sk or ag["glide_failed"] != fl:
                bad.append(f"P2 m={m} {e}: GLIDE counts {ag['glide_skipped_sparse']} {ag['glide_failed']} != {sk} {fl}")
            lo, hi = exp["paired_diff_interval_trial_randomness"]
            vd = ("fallback_better" if lo > 0 and ratio <= 1 else
                  "budget_matched_stratppi_better" if hi < 0 and ratio >= 1 else "trade_off")
            if ag["verdict"] != vd:
                bad.append(f"P2 m={m} {e}: verdict {ag['verdict']} != {vd}")
    ck("P2: replay equals the sealed per-seed check-then-act values (max abs diff 0), budgets, paired identities, "
       "per-target and aggregate numbers, interval, worst targets, GLIDE counts and verdicts recomputed exactly",
       not bad, "; ".join(bad[:6]))

    # P3
    bad = []
    runs = p3["runs"]
    systems = EVAL + DEV
    if p3["grid"] != P3_GRID or p3["trials_per_system"] != 2000:
        bad.append("grid or trials per system")
    keys = sorted((r["system"], r["n"]) for r in runs)
    if keys != sorted((s, n) for s in systems for n in P3_GRID):
        bad.append("run set is not 19 systems x 10 grid points")
    for r in runs:
        d = data[r["system"]]
        if not close(r["truth"], float(np.nanmean(d["y"])), 1e-12):
            bad.append(f"P3 {r['system']} n={r['n']}: truth {r['truth']}")
        for e in ESTS:
            tally_ok(r[e], bad, f"P3 {r['system']} n={r['n']} {e}")
            if e != "glide" and r[e]["scored"] != r["trials"]:
                bad.append(f"P3 {r['system']} n={r['n']} {e}: scored != trials")
            if e == "glide" and r[e]["scored"] + r[e]["glide_skipped_sparse"] + r[e]["glide_failed"] != r["trials"]:
                bad.append(f"P3 {r['system']} n={r['n']} glide: scored + skipped + failed != trials")
    for e in ESTS:
        be = p3["by_estimator"][e]
        for n in P3_GRID:
            bn = be["by_n"][str(n)]
            rs = [r for r in runs if r["n"] == n]
            same_pool(bn["pooled"], pool_tallies([r[e] for r in rs]), bad, f"P3 {e} n={n} pooled")
            below = []
            for r in rs:
                ps = bn["per_system"][r["system"]]
                if not (close(ps["coverage"], r[e]["coverage"]) and close(ps["coverage_cp"], r[e]["coverage_cp"])
                        and close(ps["mean_width"], r[e]["mean_width"])):
                    bad.append(f"P3 {e} n={n} {r['system']}: per-system copy")
                if r[e]["coverage_cp"][1] < 0.95:
                    below.append(r["system"])
            if sorted(bn["systems_upper_below_095"]) != sorted(below):
                bad.append(f"P3 {e} n={n}: systems below 0.95")

        def smallest(pred):
            ok = [pred(n) for n in P3_GRID]
            for i, n in enumerate(P3_GRID):
                if all(ok[i:]):
                    return n
            return None
        bn = be["by_n"]
        exp = {"smallest_n_pooled_upper_ge_095": smallest(lambda n: bn[str(n)]["pooled"]["coverage_cp"][1] >= 0.95),
               "smallest_n_pooled_point_ge_095": smallest(lambda n: bn[str(n)]["pooled"]["coverage"] >= 0.95),
               "smallest_n_every_system_upper_ge_095": smallest(lambda n: not bn[str(n)]["systems_upper_below_095"])}
        for k, val in exp.items():
            if be[k] != val:
                bad.append(f"P3 {e}: {k} {be[k]} != {val}")
    ck("P3: 190 runs, truths from the 1,000 labels, every tally, pooled and per-system numbers and the three "
       "smallest-n rules recomputed exactly", not bad, "; ".join(bad[:6]))

    # P4
    bad = []
    runs = p4["runs"]
    if p4["grid"] != P4_GRID or p4["trials"] != 1000:
        bad.append("grid or trials")
    if sorted((r["target"], r["n"]) for r in runs) != sorted((t, n) for t in EVAL for n in P4_GRID):
        bad.append("run set is not 17 targets x 9 grid points")
    zl = {z["target"]: z for z in sealed_zero["primary_all_sources_K5"]}
    for e in ("first", "paper"):
        be = p4["by_estimator"][e]
        slopes, emp, form = [], [], []
        for t in EVAL:
            pt = be["per_target"][t]
            rs = sorted((r for r in runs if r["target"] == t), key=lambda r: r["n"])
            for r in rs:
                tally_ok(r[e], bad, f"P4 {t} n={r['n']} {e}")
            pts = [(r["n"], r[e]["mean_width"]) for r in rs if r[e]["scored"] - r[e]["nan_intervals"] > 0
                   and math.isfinite(r[e]["mean_width"])]
            nn, ww = [p[0] for p in pts], [p[1] for p in pts]
            if pt["n"] != nn or not close(pt["mean_width"], ww):
                bad.append(f"P4 {t} {e}: per-target width curve != runs")
            tw = zl[t]["strat"]["intervals"]["between_t"]["width"]
            w300s = sealed_lab["control"][t]["300"]["mean_width"]
            w300 = dict(pts)[300]
            sl = ols_slope(pt["n"], pt["mean_width"])
            en = emp_neq(pt["n"], pt["mean_width"], tw)
            exp = {"transfer_width": tw, "formula_n_eq_sealed": 300 * (w300s / tw) ** 2,
                   "formula_n_eq_this_run": 300 * (w300 / tw) ** 2, "loglog_slope": sl}
            for k, val in exp.items():
                if not close(pt[k], val, 1e-9):
                    bad.append(f"P4 {t} {e}: {k} {pt[k]} != {val}")
            if not close(pt["empirical_n_eq"], en, 1e-9):
                bad.append(f"P4 {t} {e}: empirical n_eq {pt['empirical_n_eq']} != {en}")
            for n, wv in zip(pt["n"], pt["mean_width"]):
                if not close(pt["predicted_over_observed_width"][str(n)], w300 * math.sqrt(300 / n) / wv, 1e-9):
                    bad.append(f"P4 {t} {e} n={n}: predicted over observed")
            slopes.append(sl)
            emp.append(en)
            form.append(exp["formula_n_eq_this_run"])
        med_s, med_e, med_f = float(np.median(slopes)), median_inf(emp), float(np.median(form))
        outside = sum(v is None for v in emp)
        exp = {"median_slope": med_s, "slope_range": [min(slopes), max(slopes)], "median_empirical_n_eq": med_e,
               "median_formula_n_eq_this_run": med_f}
        for k, val in exp.items():
            if not close(be[k], val, 1e-9):
                bad.append(f"P4 {e}: {k} {be[k]} != {val}")
        vd = "scaling_holds" if -0.55 <= med_s <= -0.45 and abs(med_e - med_f) <= 0.15 * med_f else "scaling_departs"
        if be["targets_outside_grid"] != outside or be["verdict"] != vd:
            bad.append(f"P4 {e}: verdict {be['verdict']} != {vd} or outside {be['targets_outside_grid']} != {outside}")
    ck("P4: transfer widths from the sealed zero-label file, formula n_eq (sealed and this run), predicted over "
       "observed, slopes, empirical n_eq, medians and verdicts recomputed exactly", not bad, "; ".join(bad[:6]))

    # summary equals the detail files
    bad = []
    if summ["p1_prop_rerun"] != {"verdict": p1["verdict"], **p1["pooled"]}:
        bad.append("p1")
    if summ["p2_budget_matched"] != {m: p2["by_m"][m]["aggregate"] for m in ("50", "100")}:
        bad.append("p2")
    if summ["p2_replay_max_abs_diff"] != p2["replay_max_abs_diff"]:
        bad.append("p2 replay")
    s3 = summ["p3_coverage_sweep"]
    for e in ESTS:
        for k in ("smallest_n_pooled_upper_ge_095", "smallest_n_pooled_point_ge_095", "smallest_n_every_system_upper_ge_095"):
            if s3[e][k] != p3["by_estimator"][e][k]:
                bad.append(f"p3 {e} {k}")
    s4 = summ["p4_width_scaling"]
    for e in ("first", "paper"):
        for k in ("median_slope", "median_empirical_n_eq", "verdict"):
            if s4[e][k] != p4["by_estimator"][e][k]:
                bad.append(f"p4 {e} {k}")
    if summ["smoke"] is not False:
        bad.append("smoke run")
    stages = [x["stage"] for x in out["progress"]]
    if stages != ["p1_done", "p2_done", "p3_done", "p4_done", "done"]:
        bad.append(f"progress stages {stages}")
    ck("summary.json equals the detail files; not a smoke run; all four stages done", not bad, "; ".join(bad[:6]))

    # fresh Monte Carlo against the run (tolerance)
    def ztol(p_run, n_run, p_mc, n_mc, k=4.5):
        # The run's rate sets both variances: a small fresh draw that covers every time would otherwise have variance 0.
        v = p_run * (1 - p_run) * (1 / n_run + 1 / n_mc)
        return abs(p_run - p_mc) <= k * math.sqrt(max(v, 1e-12)) + 1e-12
    bad = []
    for a in ("prop", "srs"):
        for e in ("first", "paper"):
            rep, mine = p1["pooled"]["RTR-10"][a][e], mc["p1"][a][e]
            wt = 4.5 * mine["sd_width"] * math.sqrt(1 / (rep["scored"] - rep["nan_intervals"]) + 1 / mine["finite"])
            if abs(rep["mean_width"] - mine["mean_width"]) > wt:
                bad.append(f"P1 RTR-10 {a} {e}: width {rep['mean_width']:.5f} vs fresh {mine['mean_width']:.5f} (tol {wt:.5f})")
            if not ztol(rep["coverage"], rep["scored"], mine["coverage"], mine["n"]):
                bad.append(f"P1 RTR-10 {a} {e}: coverage {rep['coverage']:.4f} vs fresh {mine['coverage']:.4f}")
    ck("P1 fresh draws: RTR-10 proportional and SRS mean width and coverage within 4.5 sigma (first and paper)",
       not bad, "; ".join(bad[:4]))
    bad = []
    for m, nb in (("50", 76), ("100", 126)):
        for e in ("first", "paper"):
            run_c = p2["by_m"][m]["aggregate"][e]["mean_coverage_budget_mean"]
            run_w = p2["by_m"][m]["aggregate"][e]["mean_width_budget_mean"]
            mine = [mc["p2"][str(nb)][t][e] for t in EVAL]
            mc_c = float(np.mean([x["coverage"] for x in mine]))
            mc_w = float(np.mean([x["mean_width"] for x in mine]))
            wt = 4.5 * math.sqrt(sum(x["sd_width"] ** 2 * (1 / 5000 + 1 / x["finite"]) for x in mine)) / len(EVAL)
            if not ztol(run_c, 5000 * 17, mc_c, mine[0]["n"] * 17):
                bad.append(f"P2 n={nb} {e}: coverage {run_c:.4f} vs fresh {mc_c:.4f}")
            if abs(run_w - mc_w) > wt:
                bad.append(f"P2 n={nb} {e}: width {run_w:.4f} vs fresh {mc_w:.4f} (tol {wt:.4f})")
    ck("P2 fresh draws: budget-matched StratPPI at 76 and 126 labels, mean coverage over 17 targets within 4.5 sigma "
       "and mean width within 4.5 sigma (first and paper)", not bad, "; ".join(bad[:4]))
    bad = []
    for n in ("76", "126", "500"):
        for e in ("first", "paper"):
            rep = p3["by_estimator"][e]["by_n"][n]["pooled"]
            mine = mc["p3"][n]
            mc_c = sum(mine[t][e]["c"] for t in mine) / sum(mine[t][e]["n"] for t in mine)
            if not ztol(rep["coverage"], rep["scored"], mc_c, sum(mine[t][e]["n"] for t in mine), k=5.0):
                bad.append(f"P3 n={n} {e}: pooled {rep['coverage']:.4f} vs fresh {mc_c:.4f}")
    ck("P3 fresh draws: pooled matched-truth coverage at n = 76, 126 and 500 on all 19 systems within 5 sigma "
       "(first and paper)", not bad, "; ".join(bad[:6]))
    bad = []
    for n in ("78", "300"):
        for e in ("first", "paper"):
            for t in EVAL:
                rr = next(r for r in p4["runs"] if r["target"] == t and str(r["n"]) == n)[e]
                rep, mm = rr["mean_width"], mc["p4"][n][t][e]
                mine = mm["mean_width"]
                wt = 4.5 * mm["sd_width"] * math.sqrt(1 / (rr["scored"] - rr["nan_intervals"]) + 1 / mm["finite"])
                if abs(rep - mine) > wt:
                    bad.append(f"P4 {t} n={n} {e}: {rep:.4f} vs fresh {mine:.4f} (tol {wt:.4f})")
    ck("P4 fresh draws: mean width at n = 78 and 300 on all 17 targets within 4.5 sigma (first and paper)", not bad, "; ".join(bad[:6]))
    return checks


def load_outputs(run_dir):
    out = {}
    for n in ("summary.json", "prop_rerun.json", "budget_matched.json", "coverage_sweep.json", "width_scaling.json"):
        with open(os.path.join(run_dir, n)) as fh:
            out[n] = json.load(fh)
    with open(os.path.join(run_dir, "progress.jsonl")) as fh:
        out["progress"] = [json.loads(x) for x in fh if x.strip()]
    return out


def corrupt_tests(ctx, out, data, mc):
    tests = []
    base = {c["name"]: c["ok"] for c in validate(ctx, out, data, mc)}

    def run(name, out2=None, data2=None, ctx2=None):
        try:
            res = validate(ctx2 or ctx, out2 or out, data2 or data, mc)
            failed = [c["name"] for c in res if not c["ok"] and base.get(c["name"])]
        except (KeyError, IndexError, StopIteration, ZeroDivisionError, ValueError, TypeError) as ex:
            failed = [f"validator stopped on the corrupted record: {type(ex).__name__} {ex}"]
        tests.append({"corruption": name, "rejected": bool(failed), "failed_checks": failed[:4]})

    o = copy.deepcopy(out)
    pt = o["width_scaling.json"]["by_estimator"]["first"]["per_target"]["Post-3"]
    pt["mean_width"][2], pt["mean_width"][3] = pt["mean_width"][3], pt["mean_width"][2]
    run("reorder: swap the n = 78 and n = 100 widths of Post-3 in the P4 curve", out2=o)
    o = copy.deepcopy(out)
    r = o["budget_matched.json"]["runs"]
    a, b = r[0]["budget_matched"], r[1]["budget_matched"]
    r[0]["budget_matched"], r[1]["budget_matched"] = b, a
    run("reorder: swap the budget-matched blocks of two P2 runs", out2=o)
    o = copy.deepcopy(out)
    t = o["prop_rerun.json"]["runs"][0]["paper"]
    t["covered"] -= 3
    t["coverage"] = t["covered"] / t["scored"]
    t["coverage_cp"] = cp(t["covered"], t["scored"])
    run("score change: one P1 run's paper-corner covered count -3 (tally kept consistent)", out2=o)
    o = copy.deepcopy(out)
    o["budget_matched.json"]["by_m"]["50"]["aggregate"]["first"]["paired_diff_mean"] += 0.002
    run("score change: P2 m = 50 paired difference +0.002", out2=o)
    o = copy.deepcopy(out)
    o["coverage_sweep.json"]["by_estimator"]["paper"]["by_n"]["126"]["pooled"]["coverage"] -= 0.002
    run("score change: P3 paper n = 126 pooled coverage -0.002", out2=o)
    o = copy.deepcopy(out)
    o["width_scaling.json"]["by_estimator"]["first"]["median_empirical_n_eq"] = 78.0
    run("score change: P4 empirical labels-equivalent median 78.93 to 78.0", out2=o)
    o = copy.deepcopy(out)
    o["coverage_sweep.json"]["runs"] = [x for x in o["coverage_sweep.json"]["runs"] if not (x["system"] == "Post-3" and x["n"] == 126)]
    run("membership change: Post-3 n = 126 removed from the P3 runs", out2=o)
    o = copy.deepcopy(out)
    for x in o["budget_matched.json"]["runs"]:
        if x["target"] == "Post-3":
            x["target"] = "RTR-1"
    run("membership change: Post-3 relabelled RTR-1 in the P2 runs", out2=o)
    d2 = copy.deepcopy(data)
    y = d2["Post-3"]["y"]
    i = int(np.flatnonzero(~np.isnan(y))[0])
    y[i] = 1.0 - y[i]
    run("label flip: one human label of Post-3", data2=d2)
    o = copy.deepcopy(out)
    o["budget_matched.json"]["runs"][3]["replay_first"]["coverage"] += 0.001
    run("score change: one replayed fallback coverage +0.001", out2=o)
    o = copy.deepcopy(out)
    o["coverage_sweep.json"]["by_estimator"]["glide"]["by_n"]["25"]["pooled"]["glide_failed"] = 0
    run("count change: P3 GLIDE failures at n = 25 set to 0", out2=o)
    o = copy.deepcopy(out)
    o["budget_matched.json"]["by_m"]["100"]["aggregate"]["first"]["verdict"] = "fallback_better"
    run("verdict change: P2 m = 100 first implementation", out2=o)
    o = copy.deepcopy(out)
    o["coverage_sweep.json"]["by_estimator"]["first"]["smallest_n_pooled_upper_ge_095"] = 126
    run("verdict change: first implementation said to reach nominal at n = 126", out2=o)
    run("hash change: ratings.csv bytes altered", ctx2={**ctx, "ratings_sha": sha(b"altered")})
    return tests


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ratings")
    ap.add_argument("run_dir")
    ap.add_argument("out")
    ap.add_argument("--trials", type=int, default=1000)
    ap.add_argument("--procs", type=int, default=6)
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists; records are never overwritten")
    run_dir = os.path.abspath(a.run_dir)
    name = os.path.basename(run_dir)
    with open(a.ratings, "rb") as fh:
        raw = fh.read()
    data = load_ratings(raw)
    with open(os.path.join(SEALED, "labeled_per_target.json")) as fh:
        sealed_lab = json.load(fh)
    with open(os.path.join(SEALED, "zero_label_per_target.json")) as fh:
        sealed_zero = json.load(fh)
    with gzip.open(os.path.join(R, f"{name}.receipt.json.gz")) as fh:
        receipt = json.load(fh)
    ctx = {"ratings_sha": sha(raw), "receipt": receipt, "sealed_lab": sealed_lab, "sealed_zero": sealed_zero,
           "seals": {s: integrity.check_seal(PKG, s) for s in SEALS}}
    out = load_outputs(run_dir)
    mc = fresh_mc(os.path.abspath(a.ratings), a.trials, a.procs)
    checks = validate(ctx, out, data, mc)
    tests = corrupt_tests(ctx, out, data, mc)
    with open(os.path.abspath(__file__), "rb") as fh:
        vsha = sha(fh.read())
    passed = all(c["ok"] for c in checks) and all(t["rejected"] for t in tests)
    rec = {"validator": "validate/validate_amendment5.py", "validator_sha256": vsha, "run_dir": os.path.relpath(run_dir, PKG),
           "ratings_sha256": ctx["ratings_sha"], "passed": passed,
           "checks_passed": sum(c["ok"] for c in checks), "checks_total": len(checks), "checks": checks,
           "corruption_tests": tests, "corruptions_rejected": sum(t["rejected"] for t in tests), "corruptions_total": len(tests),
           "own_monte_carlo": mc,
           "tolerances": {"exact": "relative 1e-9 (Clopper-Pearson 1e-7, replay 1e-12)",
                          "fresh": "coverage 4.5 sigma (P3 5 sigma) of the combined binomial error at the run's rate; width 4.5 sigma of the combined Monte Carlo error, from this validator's own per-draw width SD (version 2; version 1 used fixed 0.0008, 1% and 1.5% bounds)"},
           "independence_note": "Own StratPPI (validate_amendment3.strat_ppi, the first and paper conventions), own loader, own "
                                "generator stream (seed 515) for every fresh draw, own Clopper-Pearson, slope, interpolation "
                                "and decision rules written from AMENDMENT-4.md. Not independent: the conventions, grids and "
                                "pooling rules (finite-interval weighted mean width, normal interval from within-target "
                                "variances with ddof 1) come from AMENDMENT-4.md and the output field names. The sealed "
                                "check-then-act permutations are not re-drawn: the replay is checked against the sealed "
                                "per-seed values, and the GLIDE intervals themselves are checked only through their tallies."}
    with open(a.out, "x") as fh:
        json.dump(rec, fh, indent=1)
    for c in checks:
        print(("PASS " if c["ok"] else "FAIL ") + c["name"] + ("" if c["ok"] else f"  [{c['detail']}]"))
    for t in tests:
        print(("REJECTED " if t["rejected"] else "MISSED ") + t["corruption"])
    print(f"passed={passed} checks {rec['checks_passed']}/{rec['checks_total']} corruptions {rec['corruptions_rejected']}/{rec['corruptions_total']}")


if __name__ == "__main__":
    main()
