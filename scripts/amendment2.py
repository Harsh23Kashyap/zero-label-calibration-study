"""AMENDMENT-2 worker: StratPPI audit, family-blocked transfer, question split, question-level cluster bootstrap.

Usage: python scripts/amendment2.py <ratings.csv> <out_dir> [--boot 10000] [--splits 500] [--audit-trials 10000]
Refuses to start unless both the protocol seal and the amendment-2 seal pass, and never writes into an
existing directory. Reads the sealed first-run outputs in results/extension-run1/ only for comparison.
"""
import argparse
import json
import math
import os
import sys
import time

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, os.path.abspath(os.path.join(PKG, "..", "..", "toolkit")))
import amend2_fast as af  # noqa: E402
import ppi_core as pc  # noqa: E402
import stratppi_indep as si  # noqa: E402
import transfer_study as ts  # noqa: E402

SEALS = ("results/freeze.json", "results/amendment-2-freeze.json")
SEALED_RUN = os.path.join(PKG, "results", "extension-run1")
CONFIGS = ("primary", "no_reranked", "family_blocked", "family_blocked_no_reranked")
BOOT_CONFIGS = ("primary", "no_reranked", "family_blocked")
POST3 = "Post-3"
PAPER_SYSTEMS = ("RTR-10", "Post-6")


def require_seals():
    from prt import integrity
    for s in SEALS:
        if not os.path.exists(os.path.join(PKG, s)):
            raise SystemExit(f"no seal: {s}")
        problems = integrity.check_seal(PKG, s)
        if problems:
            raise SystemExit(f"seal {s} broken: " + "; ".join(problems))


def clopper_pearson(k, n, alpha):
    lo = 0.0 if k == 0 else float(stats.beta.ppf(alpha / 2, k, n - k + 1))
    hi = 1.0 if k == n else float(stats.beta.ppf(1 - alpha / 2, k + 1, n - k))
    return lo, hi


def pct(x, q=(2.5, 97.5)):
    lo, hi = np.percentile(np.asarray(x, float), q)
    return {"lo": float(lo), "hi": float(hi)}


def bootstrap_weights(rng, frame, n_rows):
    nL, nU = len(frame.L), len(frame.U)
    wl = np.bincount(rng.integers(0, nL, nL), minlength=nL)
    wu = np.bincount(rng.integers(0, nU, nU), minlength=nU)
    mult = np.zeros(n_rows, int)
    mult[frame.L], mult[frame.U] = wl, wu
    return mult, wl.astype(float)


def exactness(data, pool, frame, log):
    """The table path must equal the sealed slow path: on the sealed outputs, and on resampled data."""
    with open(os.path.join(SEALED_RUN, "zero_label_per_target.json")) as f:
        sealed = json.load(f)
    out = {}
    for cfg, key, K in (("primary", "primary_all_sources_K5", 5), ("no_reranked", "no_judge_reranked_sources_K5", 5),
                        ("primary", "all_sources_K10", 10)):
        rows = frame.evaluate(frame.tables(K), pool, af.source_rule(cfg, pool))
        ref = {r["target"]: r for r in sealed[key]}
        diffs, flips = [abs(r["truth"] - ref[r["target"]]["truth"]) for r in rows], 0
        for r in rows:
            s = ref[r["target"]]
            for m in ("strat", "unstrat"):
                diffs.append(abs(r[m]["estimate"] - s[m]["estimate"]))
                for iv in ("between_t", "rank_max"):
                    diffs += [abs(r[m][iv]["lo"] - s[m]["intervals"][iv]["lo"]), abs(r[m][iv]["hi"] - s[m]["intervals"][iv]["hi"])]
                    flips += int(r[m][iv]["covers"] != s[m]["intervals"][iv]["covers"])
        out[key] = {"values": len(diffs), "max_abs_diff": float(max(diffs)), "cover_flips": flips}
    rng = np.random.default_rng([2026, 12, 10, 0])
    n_rows = frame.F_all.shape[1]
    checks = []
    for b in range(3):
        mult, wl = bootstrap_weights(rng, frame, n_rows)
        T = frame.tables(5, mult_all=mult, w_src=wl, w_tgt=wl)
        idx = np.repeat(np.arange(n_rows), mult)
        data_b = {s: {k: v[idx] for k, v in data[s].items()} for s in pool}
        for t in (POST3, "Post+auto_ais_reranking", "RTR-4", "LLM-as-retriever"):
            slow = ts.zero_label_target(data_b, t, [s for s in pool if s != t], K=5)
            fast = frame.evaluate(T, [t], af.source_rule("primary", pool))[0]
            d = [abs(slow["truth"] - fast["truth"])]
            for m in ("strat", "unstrat"):
                d += [abs(slow[m]["estimate"] - fast[m]["estimate"]),
                      abs(slow[m]["intervals"]["between_t"]["lo"] - fast[m]["between_t"]["lo"]),
                      abs(slow[m]["intervals"]["between_t"]["hi"] - fast[m]["between_t"]["hi"])]
            checks.append({"replicate": b, "target": t, "max_abs_diff": float(max(d))})
        log(stage="exactness", replicate=b)
    out["bootstrap_replicates_vs_slow_path"] = {"checks": checks, "max_abs_diff": max(c["max_abs_diff"] for c in checks)}
    out["passed"] = bool(all(v["max_abs_diff"] < 1e-9 and v["cover_flips"] == 0 for k, v in out.items() if k.startswith(("primary", "no_", "all_")))
                         and out["bootstrap_replicates_vs_slow_path"]["max_abs_diff"] < 1e-9)
    return out


def family_blocked(pool, evaluation, frame):
    T = frame.tables(5)
    non_rr = [t for t in evaluation if t not in af.JUDGE_RERANKED]
    out = {}
    for cfg in CONFIGS:
        rule = af.source_rule(cfg, pool)
        rows = frame.evaluate(T, pool, rule)
        for r in rows:
            r["in_evaluation_cohort"] = r["target"] in evaluation
            r["sources"] = rule[0](r["target"])
        out[cfg] = {"per_target": rows, "evaluation_17": af.summarize(rows, set(evaluation)),
                    "non_reranked_15": af.summarize(rows, set(non_rr)),
                    "reranked_2": af.summarize(rows, set(af.JUDGE_RERANKED))}
    return out


def question_split(pool, evaluation, frame, R, log):
    nL = len(frame.L)
    non_rr = set(t for t in evaluation if t not in af.JUDGE_RERANKED)
    rec = {cfg: {"count17": [], "count15": [], "unstrat_count17": [], "ratio17": [], "ratio15": [], "width17": [], "width15": [],
                 "per_target_covered": {t: 0 for t in evaluation}} for cfg in CONFIGS}
    for r in range(R):
        perm = np.random.default_rng([r, 2026, 12, 2]).permutation(nL)
        A = np.zeros(nL)
        A[perm[: nL // 2]] = 1.0
        for ws, wt in ((A, 1.0 - A), (1.0 - A, A)):
            T = frame.tables(5, w_src=ws, w_tgt=wt)
            for cfg in CONFIGS:
                rows = frame.evaluate(T, evaluation, af.source_rule(cfg, pool))
                s17, s15 = af.summarize(rows), af.summarize(rows, non_rr)
                d = rec[cfg]
                d["count17"].append(s17["strat_covered"])
                d["count15"].append(s15["strat_covered"])
                d["unstrat_count17"].append(s17["unstrat_covered"])
                d["ratio17"].append(s17["rms_ratio"])
                d["ratio15"].append(s15["rms_ratio"])
                d["width17"].append(s17["strat_mean_width"])
                d["width15"].append(s15["strat_mean_width"])
                for row in rows:
                    d["per_target_covered"][row["target"]] += int(row["strat"]["between_t"]["covers"])
        if r % 50 == 0:
            log(stage="question_split", split=r)
    evals = 2 * R
    out = {"splits": R, "evaluations": evals, "half_size": nL // 2}
    for cfg, d in rec.items():
        out[cfg] = {
            "mean_count17": float(np.mean(d["count17"])), "share_count17_ge15": float(np.mean(np.array(d["count17"]) >= 15)),
            "mean_count15": float(np.mean(d["count15"])), "mean_unstrat_count17": float(np.mean(d["unstrat_count17"])),
            "mean_coverage17": float(np.mean(d["count17"]) / 17), "mean_coverage15": float(np.mean(d["count15"]) / 15),
            "median_ratio17": float(np.median(d["ratio17"])), "ratio17_central95": pct(d["ratio17"]),
            "median_ratio15": float(np.median(d["ratio15"])), "ratio15_central95": pct(d["ratio15"]),
            "mean_width17": float(np.mean(d["width17"])), "mean_width15": float(np.mean(d["width15"])),
            "per_target_coverage": {t: c / evals for t, c in d["per_target_covered"].items()},
            "count17_distribution": {str(k): int(v) for k, v in zip(*np.unique(d["count17"], return_counts=True))},
        }
    return out


def cluster_bootstrap(pool, evaluation, frame, B, log):
    n_rows = frame.F_all.shape[1]
    non_rr = set(t for t in evaluation if t not in af.JUDGE_RERANKED)
    keys = ("count17", "count15", "unstrat_count17", "ratio17", "ratio15", "width17", "width15")
    rec = {cfg: {k: [] for k in keys} for cfg in BOOT_CONFIGS}
    for b in range(B):
        mult, wl = bootstrap_weights(np.random.default_rng([b, 2026, 12, 4]), frame, n_rows)
        T = frame.tables(5, mult_all=mult, w_src=wl, w_tgt=wl)
        for cfg in BOOT_CONFIGS:
            rows = frame.evaluate(T, evaluation, af.source_rule(cfg, pool))
            s17, s15 = af.summarize(rows), af.summarize(rows, non_rr)
            for k, v in zip(keys, (s17["strat_covered"], s15["strat_covered"], s17["unstrat_covered"], s17["rms_ratio"],
                                   s15["rms_ratio"], s17["strat_mean_width"], s15["strat_mean_width"])):
                rec[cfg][k].append(v)
        if b % 500 == 0:
            log(stage="cluster_bootstrap", replicate=b)
    out = {"B": B, "resampling": "question IDs with replacement, jointly for all 19 systems, the 1,000 labeled and "
                                 "2,610 unlabeled questions resampled separately; bins rebuilt on each resample"}
    for cfg, d in rec.items():
        c17, c15 = np.array(d["count17"]), np.array(d["count15"])
        out[cfg] = {
            "coverage17_percentile95": {k: v / 17 for k, v in pct(c17).items()}, "count17_percentile95": pct(c17),
            "share_count17_ge15": float(np.mean(c17 >= 15)), "mean_count17": float(c17.mean()),
            "coverage15_percentile95": {k: v / 15 for k, v in pct(c15).items()}, "count15_percentile95": pct(c15),
            "share_count15_eq15": float(np.mean(c15 == 15)), "mean_count15": float(c15.mean()),
            "unstrat_count17_percentile95": pct(d["unstrat_count17"]),
            "ratio17_percentile95": pct(d["ratio17"]), "share_ratio17_lt1": float(np.mean(np.array(d["ratio17"]) < 1)),
            "ratio15_percentile95": pct(d["ratio15"]), "share_ratio15_lt1": float(np.mean(np.array(d["ratio15"]) < 1)),
            "width17_percentile95": pct(d["width17"]), "width15_percentile95": pct(d["width15"]),
            "count17_distribution": {str(k): int(v) for k, v in zip(*np.unique(c17, return_counts=True))},
        }
    return out


def _interval_stats(est, lo, hi, theta):
    est, lo, hi = map(np.asarray, (est, lo, hi))
    cov = int(((lo <= theta) & (theta <= hi)).sum())
    n = len(est)
    bias, sd, h = float(est.mean() - theta), float(est.std(ddof=1)), float(((hi - lo) / 2).mean())
    pred = float(stats.norm.cdf((h - bias) / sd) - stats.norm.cdf((-h - bias) / sd)) if sd > 0 else float("nan")
    return {"covered": cov, "trials": n, "coverage": cov / n, "mean_width": float((hi - lo).mean()), "bias": bias,
            "sd_estimate": sd, "mean_half_width": h, "normal_predicted_coverage": pred,
            "nan_intervals": int(np.isnan(lo).sum())}


def stratppi_audit(data, pool, evaluation, trials, log):
    with open(os.path.join(SEALED_RUN, "labeled_per_target.json")) as f:
        sealed = json.load(f)["control"]
    audit = {"replay_sealed_draws": {}, "new_draws": {}, "selection": {}}
    # 1. replay of the sealed n = 300 draws, both implementations on identical inputs
    for t in evaluation:
        d, theta = data[t], pc.truth(data, t)
        L = np.flatnonzero(pc.labeled_mask(d))
        rows, per_seed = {"prod": [], "indep": []}, []
        for seed in range(5):
            rng = np.random.default_rng([seed, 300, sum(map(ord, t))])
            c = 0
            for _ in range(1000):
                pick = rng.choice(L, 300, replace=False)
                unl = np.ones(len(d["f"]), bool)
                unl[pick] = False
                e1, l1, h1 = pc.stratppi(d["y"][pick], d["f"][pick], d["f"][unl], K=5)
                e2, l2, h2, _ = si.stratppi_mean(d["y"][pick], d["f"][pick], d["f"][unl], K=5)
                rows["prod"].append((e1, l1, h1))
                rows["indep"].append((e2, l2, h2))
                c += int(l1 <= theta <= h1)
            per_seed.append(c / 1000)
        P, I = np.array(rows["prod"]), np.array(rows["indep"])
        cov_p, cov_i = (P[:, 1] <= theta) & (theta <= P[:, 2]), (I[:, 1] <= theta) & (theta <= I[:, 2])
        sealed_seeds = [x["coverage"] for x in sealed[t]["300"]["per_seed"]]
        audit["replay_sealed_draws"][t] = {
            "trials": len(P), "theta": theta, "prod": _interval_stats(P[:, 0], P[:, 1], P[:, 2], theta),
            "indep": _interval_stats(I[:, 0], I[:, 1], I[:, 2], theta),
            "replay_matches_sealed_per_seed": bool(np.allclose(per_seed, sealed_seeds, atol=0, rtol=0)),
            "max_abs_diff_estimate": float(np.nanmax(np.abs(P[:, 0] - I[:, 0]))),
            "max_abs_diff_bounds": float(np.nanmax(np.abs(P[:, 1:] - I[:, 1:]))),
            "share_bounds_differ_gt_0.002": float(np.mean(np.abs(P[:, 1:] - I[:, 1:]).max(1) > 0.002)),
            "discordant_covers": int((cov_p != cov_i).sum()),
        }
        log(stage="audit_replay", target=t, prod=audit["replay_sealed_draws"][t]["prod"]["coverage"],
            indep=audit["replay_sealed_draws"][t]["indep"]["coverage"])
    # 2. new draws on all 19 systems: sealed design (V1), proportional allocation (V1-prop), population = labeled rows (V2)
    for t in pool:
        d, theta = data[t], pc.truth(data, t)
        Lmask = pc.labeled_mask(d)
        L = np.flatnonzero(Lmask)
        f_all = d["f"]
        edges_all = si.edges_equal_freq(f_all, 5)
        strat_all = si.stratum_index(f_all, edges_all)
        w_all = np.bincount(strat_all, minlength=len(edges_all) + 1) / len(f_all)
        rng = np.random.default_rng([2026, 12, 10, 300, sum(map(ord, t))])
        res = {k: [] for k in ("v1_prod", "v1_indep", "v1prop_indep", "v2_prod", "v2_indep")}
        for _ in range(trials):
            pick = rng.choice(L, 300, replace=False)
            unl = np.ones(len(f_all), bool)
            unl[pick] = False
            res["v1_prod"].append(pc.stratppi(d["y"][pick], f_all[pick], f_all[unl], K=5))
            res["v1_indep"].append(si.stratppi_mean(d["y"][pick], f_all[pick], f_all[unl], K=5)[:3])
            unl2 = Lmask & unl
            res["v2_prod"].append(pc.stratppi(d["y"][pick], f_all[pick], f_all[unl2], K=5))
            res["v2_indep"].append(si.stratppi_mean(d["y"][pick], f_all[pick], f_all[unl2], K=5)[:3])
            pp = si.proportional_draw(rng, L, strat_all[L], w_all, 300)
            unl3 = np.ones(len(f_all), bool)
            unl3[pp] = False
            res["v1prop_indep"].append(si.stratppi_mean(d["y"][pp], f_all[pp], f_all[unl3], K=5, edges=edges_all)[:3])
        block = {"theta": theta, "trials": trials}
        for k, v in res.items():
            a = np.array(v, float)
            block[k] = _interval_stats(a[:, 0], a[:, 1], a[:, 2], theta)
        audit["new_draws"][t] = block
        # how the 1,000 labeled questions sit inside the 3,610 for this system (no labels used)
        fl, fu = f_all[Lmask], f_all[~Lmask]
        se = f_all.std(ddof=1) * math.sqrt(1 / len(fl) - 1 / len(f_all))
        audit["selection"][t] = {"mean_f_labeled": float(fl.mean()), "mean_f_unlabeled": float(fu.mean()),
                                 "mean_f_all": float(f_all.mean()), "gap_all_minus_labeled": float(f_all.mean() - fl.mean()),
                                 "gap_z_under_random_labeling": float((f_all.mean() - fl.mean()) / se)}
        log(stage="audit_new_draws", target=t, v1=block["v1_indep"]["coverage"], v2=block["v2_indep"]["coverage"])
    # 3. simultaneous Monte Carlo intervals (Bonferroni Clopper-Pearson)
    sim = {"sealed_n300_17_targets": {}, "new_draws_19_systems": {}}
    a17, a19 = 0.05 / 17, 0.05 / 19
    for t in evaluation:
        k = int(round(sealed[t]["300"]["coverage"] * 5000))
        lo, hi = clopper_pearson(k, 5000, a17)
        sim["sealed_n300_17_targets"][t] = {"covered": k, "of": 5000, "lo": lo, "hi": hi, "below_nominal": hi < 0.95}
    for t in pool:
        sim["new_draws_19_systems"][t] = {}
        for k_ in ("v1_prod", "v1_indep", "v1prop_indep", "v2_prod", "v2_indep"):
            b = audit["new_draws"][t][k_]
            lo, hi = clopper_pearson(b["covered"], b["trials"], a19)
            sim["new_draws_19_systems"][t][k_] = {"lo": lo, "hi": hi, "below_nominal": hi < 0.95}
    audit["simultaneous_95"] = sim
    audit["verdict"] = verdict(audit)
    return audit


def verdict(audit):
    """Decision rule written in AMENDMENT-2.md before the run."""
    rep = audit["replay_sealed_draws"]
    agree = all(r["share_bounds_differ_gt_0.002"] <= 0.01 for r in rep.values())
    replay_ok = all(r["replay_matches_sealed_per_seed"] for r in rep.values())
    sim = audit["simultaneous_95"]["new_draws_19_systems"]
    p3 = sim[POST3]
    controls_ok = all(not sim[s]["v1_indep"]["below_nominal"] and not sim[s]["v1_prod"]["below_nominal"] for s in PAPER_SYSTEMS)
    if not replay_ok:
        code = "replay_failed"
    elif not agree and p3["v1_prod"]["below_nominal"] and not p3["v1_indep"]["below_nominal"]:
        code = "bug_in_first_implementation"
    elif p3["v1_prod"]["below_nominal"] and p3["v1_indep"]["below_nominal"]:
        code = ("design_mismatch" if not p3["v2_indep"]["below_nominal"] and not p3["v2_prod"]["below_nominal"]
                else "estimator_failure_on_this_system")
    elif not p3["v1_prod"]["below_nominal"] and not p3["v1_indep"]["below_nominal"]:
        code = "not_reproduced_on_new_draws"
    else:
        code = "implementations_disagree"
    below_v1 = sorted(t for t, v in sim.items() if v["v1_indep"]["below_nominal"])
    below_v2 = sorted(t for t, v in sim.items() if v["v2_indep"]["below_nominal"])
    return {"code": code, "implementations_agree": agree, "replay_matches_sealed": replay_ok,
            "paper_systems_cover": controls_ok, "systems_below_nominal_v1_indep": below_v1,
            "systems_below_nominal_v2_indep": below_v2}


def pool_dependence(evaluation):
    with open(os.path.join(SEALED_RUN, "zero_label_per_target.json")) as f:
        sealed = json.load(f)
    non_rr = [t for t in evaluation if t not in af.JUDGE_RERANKED]
    out = {}
    for key in ("primary_all_sources_K5", "no_judge_reranked_sources_K5"):
        rows = {r["target"]: r for r in sealed[key]}
        for name, ts_ in (("evaluation_17", evaluation), ("non_reranked_15", non_rr)):
            sub = [rows[t] for t in ts_]
            e_s = np.array([r["strat"]["error"] for r in sub])
            e_u = np.array([r["unstrat"]["error"] for r in sub])
            out[f"{key}/{name}"] = {
                "of": len(sub), "strat_covered": int(sum(r["strat"]["intervals"]["between_t"]["covers"] for r in sub)),
                "unstrat_covered": int(sum(r["unstrat"]["intervals"]["between_t"]["covers"] for r in sub)),
                "strat_mean_width": float(np.mean([r["strat"]["intervals"]["between_t"]["width"] for r in sub])),
                "unstrat_mean_width": float(np.mean([r["unstrat"]["intervals"]["between_t"]["width"] for r in sub])),
                "strat_rms": float(np.sqrt((e_s ** 2).mean())), "unstrat_rms": float(np.sqrt((e_u ** 2).mean())),
                "rms_ratio": float(np.sqrt((e_s ** 2).mean()) / np.sqrt((e_u ** 2).mean())),
                "unstrat_errors": {r["target"]: r["unstrat"]["error"] for r in sub},
                "strat_errors": {r["target"]: r["strat"]["error"] for r in sub}}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ratings")
    ap.add_argument("out")
    ap.add_argument("--boot", type=int, default=10_000)
    ap.add_argument("--splits", type=int, default=500)
    ap.add_argument("--audit-trials", type=int, default=10_000)
    a = ap.parse_args()
    require_seals()
    os.makedirs(a.out, exist_ok=False)
    t0 = time.time()
    prog = open(os.path.join(a.out, "progress.jsonl"), "x")

    def log(**kw):
        prog.write(json.dumps({**kw, "elapsed_s": round(time.time() - t0, 1)}) + "\n")
        prog.flush()

    def dump(name, obj):
        with open(os.path.join(a.out, name), "x") as f:
            json.dump(obj, f, indent=1)
        log(stage="wrote", file=name)

    data = pc.load(a.ratings)
    pool, evaluation = ts.cohorts(data)
    frame = af.Frame(data, pool)
    ex = exactness(data, pool, frame, log)
    dump("exactness.json", ex)
    if not ex["passed"]:
        prog.close()
        raise SystemExit("table path does not match the sealed slow path; stopping before any new analysis")
    fb = family_blocked(pool, evaluation, frame)
    dump("family_blocked.json", fb)
    qs = question_split(pool, evaluation, frame, a.splits, log)
    dump("question_split.json", qs)
    audit = stratppi_audit(data, pool, evaluation, a.audit_trials, log)
    dump("stratppi_audit.json", audit)
    cb = cluster_bootstrap(pool, evaluation, frame, a.boot, log)
    dump("cluster_bootstrap.json", cb)
    pd_ = pool_dependence(evaluation)
    summary = {
        "pool": pool, "evaluation_cohort": evaluation, "boot": a.boot, "splits": a.splits, "audit_trials": a.audit_trials,
        "exactness_passed": ex["passed"],
        "audit_verdict": audit["verdict"],
        "audit_post3": {"replay_prod": audit["replay_sealed_draws"][POST3]["prod"],
                        "replay_indep": audit["replay_sealed_draws"][POST3]["indep"],
                        "new_draws": audit["new_draws"][POST3], "selection": audit["selection"][POST3],
                        "simultaneous": audit["simultaneous_95"]["new_draws_19_systems"][POST3],
                        "sealed_simultaneous": audit["simultaneous_95"]["sealed_n300_17_targets"][POST3]},
        "audit_paper_systems": {s: {"new_draws": audit["new_draws"][s], "selection": audit["selection"][s]} for s in PAPER_SYSTEMS},
        "family_blocked": {cfg: {k: fb[cfg][k] for k in ("evaluation_17", "non_reranked_15", "reranked_2")} for cfg in CONFIGS},
        "question_split": {cfg: {k: v for k, v in qs[cfg].items() if k not in ("per_target_coverage", "count17_distribution")}
                           for cfg in CONFIGS},
        "cluster_bootstrap": cb,
        "pool_dependence": pd_,
        "elapsed_s": round(time.time() - t0, 1),
    }
    dump("summary.json", summary)
    prog.close()
    v = audit["verdict"]
    p = fb["family_blocked"]["evaluation_17"]
    print(f"audit verdict: {v['code']}; Post-3 V1 indep {audit['new_draws'][POST3]['v1_indep']['coverage']:.4f}, "
          f"V2 indep {audit['new_draws'][POST3]['v2_indep']['coverage']:.4f}")
    print(f"family-blocked: covered {p['strat_covered']}/17, mean width {p['strat_mean_width']:.4f}, RMS ratio {p['rms_ratio']:.3f}")
    c = cb["primary"]
    print(f"cluster bootstrap primary: count17 {c['count17_percentile95']}, ratio17 {c['ratio17_percentile95']}")


if __name__ == "__main__":
    main()
