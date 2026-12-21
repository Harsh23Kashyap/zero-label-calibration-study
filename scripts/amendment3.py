"""AMENDMENT-3 worker: paired nested-population audit, factor ladder on the replayed n = 300 draws,
question-level cluster bootstrap for K = 10 and labels-equivalent, Monte Carlo interval for check-then-act.

Usage: python scripts/amendment3.py <ratings.csv> <out_dir> [--subsets 200] [--draws 50] [--boot 10000] [--procs 6]
Refuses to start unless the protocol, amendment-2 and amendment-3 seals pass; never writes into an existing directory.
"""
import argparse
import json
import math
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, os.path.abspath(os.path.join(PKG, "..", "..", "toolkit")))
import amend2_fast as af  # noqa: E402
import ppi_core as pc  # noqa: E402
import stratppi_indep as si  # noqa: E402
import stratppi_ladder as sl  # noqa: E402
import transfer_study as ts  # noqa: E402

SEALS = ("results/freeze.json", "results/amendment-2-freeze.json", "results/amendment-3-freeze.json")
SEALED_RUN = os.path.join(PKG, "results", "extension-run1")
POST3 = "Post-3"
PAPER_SYSTEMS = ("RTR-10", "Post-6")
NESTED_CONFIGS = {"matched_fractions": (277, 83), "n300": (700, 300)}
IMPLS = ("first", "second", "reference_glide")
Z_BINS = (-np.inf, -1.96, -1.0, 1.0, 1.96, np.inf)
_G = {}


def require_seals():
    from prt import integrity
    for s in SEALS:
        if not os.path.exists(os.path.join(PKG, s)):
            raise SystemExit(f"no seal: {s}")
        problems = integrity.check_seal(PKG, s)
        if problems:
            raise SystemExit(f"seal {s} broken: " + "; ".join(problems))


def _init(ratings):
    _G["data"] = pc.load(ratings)
    pool, evaluation = ts.cohorts(_G["data"])
    _G["pool"], _G["evaluation"] = pool, evaluation
    _G["frame"] = af.Frame(_G["data"], pool)


def _score3(y, fl, fu):
    out = [pc.stratppi(y, fl, fu, K=5), si.stratppi_mean(y, fl, fu, K=5)[:3]]
    g = sl.glide_interval(y, fl, fu, K=5, edges="population")
    out.append(g if g is not None else (math.nan, math.nan, math.nan))
    return np.array(out, float)


# A. paired nested-population audit inside the 1,000 labeled rows

def nested_system(args):
    t, cfg, S, D = args
    d = _G["data"][t]
    L = np.flatnonzero(pc.labeled_mask(d))
    y, f = d["y"], d["f"]
    a_size, n = NESTED_CONFIGS[cfg]
    theta_p = float(y[L].mean())
    se_f = f[L].std(ddof=1) * math.sqrt(1 / a_size - 1 / len(L))
    per_subset = []
    glide_none = 0
    maxdiff_second_glide = 0.0
    for s in range(S):
        rng = np.random.default_rng([2026, 12, 11, a_size, s])   # shared by every system: same questions
        A = rng.choice(L, a_size, replace=False)
        theta_a = float(y[A].mean())
        z = float((f[L].mean() - f[A].mean()) / se_f)
        cov_a, cov_p, widths = np.zeros(3), np.zeros(3), np.zeros(3)
        for _ in range(D):
            pick = rng.choice(A, n, replace=False)
            rest = np.setdiff1d(L, pick, assume_unique=True)
            r = _score3(y[pick], f[pick], f[rest])
            if np.isnan(r[2, 1]):
                glide_none += 1
            else:
                maxdiff_second_glide = max(maxdiff_second_glide, float(np.abs(r[1] - r[2]).max()))
            cov_a += (r[:, 1] <= theta_a) & (theta_a <= r[:, 2])
            cov_p += (r[:, 1] <= theta_p) & (theta_p <= r[:, 2])
            widths += r[:, 2] - r[:, 1]
        per_subset.append({"theta_subset": theta_a, "gap_z": z, "cov_subset": (cov_a / D).tolist(),
                           "cov_population": (cov_p / D).tolist(), "mean_width": (widths / D).tolist()})
    return t, cfg, {"theta_population": theta_p, "subsets": per_subset, "glide_skipped_sparse": glide_none,
                    "max_abs_diff_second_vs_glide": maxdiff_second_glide}


def _mean_ci(x):
    x = np.asarray(x, float)
    m, h = float(x.mean()), 1.959963984540054 * float(x.std(ddof=1)) / math.sqrt(len(x))
    return {"mean": m, "lo": m - h, "hi": m + h, "clusters": len(x)}


def nested_summary(res, systems, S):
    out = {}
    for cfg in NESTED_CONFIGS:
        block = {"population_rows": 1000, "subset_rows": NESTED_CONFIGS[cfg][0], "n_labels": NESTED_CONFIGS[cfg][1],
                 "subsets": S, "implementations": {}}
        for i, impl in enumerate(IMPLS):
            cs = np.array([[res[(t, cfg)]["subsets"][s]["cov_subset"][i] for t in systems] for s in range(S)])
            cp = np.array([[res[(t, cfg)]["subsets"][s]["cov_population"][i] for t in systems] for s in range(S)])
            w = np.array([[res[(t, cfg)]["subsets"][s]["mean_width"][i] for t in systems] for s in range(S)])
            k3 = systems.index(POST3)
            z3 = np.array([res[(POST3, cfg)]["subsets"][s]["gap_z"] for s in range(S)])
            pooled = {"cov_subset_truth": _mean_ci(cs.mean(1)), "cov_population_truth": _mean_ci(cp.mean(1)),
                      "paired_diff_subset_minus_population": _mean_ci((cs - cp).mean(1)), "mean_width": float(w.mean())}
            per_system = {t: {"cov_subset_truth": _mean_ci(cs[:, j]), "cov_population_truth": _mean_ci(cp[:, j]),
                              "paired_diff": _mean_ci(cs[:, j] - cp[:, j])} for j, t in enumerate(systems)}
            zall = np.array([[res[(t, cfg)]["subsets"][s]["gap_z"] for t in systems] for s in range(S)])
            zb = {}
            for lo, hi in zip(Z_BINS[:-1], Z_BINS[1:]):
                m = (zall > lo) & (zall <= hi)
                zb[f"({lo}, {hi}]"] = {"system_subset_pairs": int(m.sum()),
                                       "cov_subset_truth": float(cs[m].mean()) if m.any() else None,
                                       "cov_population_truth": float(cp[m].mean()) if m.any() else None}
            le = z3 <= -1.38
            post3_z = {"subsets_with_z_le_-1.38": int(le.sum()),
                       "cov_subset_truth_z_le_-1.38": float(cs[le, k3].mean()) if le.any() else None,
                       "cov_subset_truth_z_gt_-1.38": float(cs[~le, k3].mean()) if (~le).any() else None}
            block["implementations"][impl] = {"pooled_19": pooled, "per_system": per_system, "by_gap_z_all_systems": zb,
                                             "post3_by_gap_z": post3_z, "verdict": nested_verdict(pooled)}
        block["glide_skipped_sparse"] = int(sum(res[(t, cfg)]["glide_skipped_sparse"] for t in systems))
        block["max_abs_diff_second_vs_glide"] = float(max(res[(t, cfg)]["max_abs_diff_second_vs_glide"] for t in systems))
        out[cfg] = block
    return out


def nested_verdict(pooled):
    """Decision rule written in AMENDMENT-3.md before the run."""
    d, p = pooled["paired_diff_subset_minus_population"], pooled["cov_population_truth"]
    if p["hi"] < 0.95:
        return "shortfall_with_matched_truth"
    if d["hi"] < 0:
        return "truth_mismatch_lowers_coverage"
    if d["lo"] <= 0 <= d["hi"]:
        return "no_resolvable_truth_effect"
    return "other"


# B. factor ladder on the replayed sealed n = 300 draws (V1 and V2, identical picks)

def ladder_target(t):
    d = _G["data"][t]
    theta = pc.truth(_G["data"], t)
    Lmask = pc.labeled_mask(d)
    L = np.flatnonzero(Lmask)
    settings = sl.ladder_settings()
    names = list(settings) + ["first_impl", "second_impl", "glide_population_edges", "glide_pool_edges"]
    res = {v: {k: [] for k in names} for v in ("V1", "V2")}
    merges = {"V1": 0, "V2": 0}
    for seed in range(5):
        rng = np.random.default_rng([seed, 300, sum(map(ord, t))])   # the sealed run's generator calls
        for _ in range(1000):
            pick = rng.choice(L, 300, replace=False)
            unl = np.ones(len(d["f"]), bool)
            unl[pick] = False
            for v, pool_mask in (("V1", unl), ("V2", unl & Lmask)):
                y, fl, fu = d["y"][pick], d["f"][pick], d["f"][pool_mask]
                for k, cfg in settings.items():
                    r = sl.stratppi(y, fl, fu, K=5, **cfg)
                    merges[v] += int(r[3] > 0)
                    res[v][k].append(r[:3])
                res[v]["first_impl"].append(pc.stratppi(y, fl, fu, K=5))
                res[v]["second_impl"].append(si.stratppi_mean(y, fl, fu, K=5)[:3])
                for name, e in (("glide_population_edges", "population"), ("glide_pool_edges", "pool")):
                    g = sl.glide_interval(y, fl, fu, K=5, edges=e)
                    res[v][name].append(g if g is not None else (math.nan,) * 3)
    out = {"theta": theta, "trials": 5000, "draws_with_a_merge": merges}
    for v in res:
        A = {k: np.array(x, float) for k, x in res[v].items()}
        cov = {k: ((a[:, 1] <= theta) & (theta <= a[:, 2])) for k, a in A.items()}
        first, second = "edges=pool,weights=pool,clip=on", "edges=population,weights=population,clip=off"
        exact = {"first_corner_vs_first_impl": float(np.abs(A[first] - A["first_impl"]).max()),
                 "second_corner_vs_second_impl": float(np.abs(A[second] - A["second_impl"]).max()),
                 "glide_population_vs_second_corner": float(np.nanmax(np.abs(A["glide_population_edges"] - A[second]))),
                 "glide_pool_vs_pool_population_off": float(np.nanmax(np.abs(A["glide_pool_edges"] - A["edges=pool,weights=population,clip=off"])))}
        block = {"coverage": {k: float(c.mean()) for k, c in cov.items()},
                 "mean_width": {k: float((a[:, 2] - a[:, 1]).mean()) for k, a in A.items()},
                 "bias": {k: float(a[:, 0].mean() - theta) for k, a in A.items()},
                 "exactness": exact,
                 "gap_second_minus_first": float(cov[second].mean() - cov[first].mean()),
                 "single_toggles_from_first": {}, "main_effects": {},
                 "discordant_first_vs_second": int((cov[first] != cov[second]).sum())}
        gap = block["gap_second_minus_first"]
        for factor, alt in (("edges", "edges=population,weights=pool,clip=on"), ("weights", "edges=pool,weights=population,clip=on"),
                            ("clip", "edges=pool,weights=pool,clip=off")):
            dlt = float(cov[alt].mean() - cov[first].mean())
            block["single_toggles_from_first"][factor] = {"setting": alt, "delta": dlt,
                                                          "share_of_gap": dlt / gap if gap != 0 else None,
                                                          "discordant_draws": int((cov[alt] != cov[first]).sum())}
            key = {"edges": 0, "weights": 1, "clip": 2}[factor]
            on, off = [], []
            for k in settings:
                parts = [p.split("=")[1] for p in k.split(",")]
                (off if parts[key] in ("pool", "on") else on).append(cov[k].mean())
            block["main_effects"][factor] = float(np.mean(on) - np.mean(off))
        tog = block["single_toggles_from_first"]
        best = max(tog, key=lambda f: abs(tog[f]["delta"]))
        share = tog[best]["share_of_gap"]
        block["gap_attribution"] = {"largest_single_toggle": best, "share": share,
                                    "isolated": bool(share is not None and share >= 0.75)}
        out[v] = block
    return t, out


# C. question-level cluster bootstrap: K = 10 primary and labels-equivalent (K = 5 primary)

def boot_chunk(args):
    lo, hi, w300 = args
    frame, pool, evaluation = _G["frame"], _G["pool"], _G["evaluation"]
    n_rows = frame.F_all.shape[1]
    non_rr = set(t for t in evaluation if t not in af.JUDGE_RERANKED)
    rule = af.source_rule("primary", pool)
    rows_out = []
    for b in range(lo, hi):
        rng = np.random.default_rng([b, 2026, 12, 4])   # the AMENDMENT-2 resamples
        nL, nU = len(frame.L), len(frame.U)
        wl = np.bincount(rng.integers(0, nL, nL), minlength=nL)
        wu = np.bincount(rng.integers(0, nU, nU), minlength=nU)
        mult = np.zeros(n_rows, int)
        mult[frame.L], mult[frame.U] = wl, wu
        wl = wl.astype(float)
        r10 = frame.evaluate(frame.tables(10, mult_all=mult, w_src=wl, w_tgt=wl), evaluation, rule)
        r5 = frame.evaluate(frame.tables(5, mult_all=mult, w_src=wl, w_tgt=wl), evaluation, rule)
        s17, s15 = af.summarize(r10), af.summarize(r10, non_rr)
        neq = [300 * (w300[r["target"]] / r["strat"]["between_t"]["width"]) ** 2 for r in r5]
        rows_out.append((s17["strat_covered"], s15["strat_covered"], s17["rms_ratio"], s15["rms_ratio"],
                         s17["strat_mean_width"], float(np.median(neq)), float(np.mean(neq))))
    return rows_out


def pct(x):
    lo, hi = np.percentile(np.asarray(x, float), [2.5, 97.5])
    return {"lo": float(lo), "hi": float(hi)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ratings")
    ap.add_argument("out")
    ap.add_argument("--subsets", type=int, default=200)
    ap.add_argument("--draws", type=int, default=50)
    ap.add_argument("--boot", type=int, default=10_000)
    ap.add_argument("--procs", type=int, default=6)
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

    _init(a.ratings)
    pool, evaluation = _G["pool"], _G["evaluation"]
    with open(os.path.join(SEALED_RUN, "zero_label_per_target.json")) as f:
        sealed_zero = json.load(f)
    with open(os.path.join(SEALED_RUN, "labeled_per_target.json")) as f:
        sealed_lab = json.load(f)
    with open(os.path.join(SEALED_RUN, "summary.json")) as f:
        sealed_sum = json.load(f)

    # exactness of the unresampled bootstrap statistics against the sealed outputs
    frame = _G["frame"]
    w300 = {t: sealed_lab["control"][t]["300"]["mean_width"] for t in evaluation}
    r10 = frame.evaluate(frame.tables(10), evaluation, af.source_rule("primary", pool))
    r5 = frame.evaluate(frame.tables(5), evaluation, af.source_rule("primary", pool))
    ref10 = {r["target"]: r for r in sealed_zero["all_sources_K10"]}
    neq0 = {r["target"]: 300 * (w300[r["target"]] / r["strat"]["between_t"]["width"]) ** 2 for r in r5}
    ex = {"k10_max_abs_diff": max(abs(r["strat"]["estimate"] - ref10[r["target"]]["strat"]["estimate"]) +
                                  abs(r["strat"]["between_t"]["width"] - ref10[r["target"]]["strat"]["intervals"]["between_t"]["width"])
                                  for r in r10),
          "labels_equivalent_max_abs_diff": max(abs(neq0[t] - sealed_sum["labels_equivalent_stratppi"]["per_target"][t]) for t in evaluation)}
    ex["passed"] = bool(ex["k10_max_abs_diff"] < 1e-9 and ex["labels_equivalent_max_abs_diff"] < 1e-6)
    log(stage="exactness", **ex)
    if not ex["passed"]:
        dump("exactness.json", ex)
        prog.close()
        raise SystemExit("table path does not match the sealed outputs; stopping before any new analysis")

    with Pool(a.procs, initializer=_init, initargs=(a.ratings,)) as P:
        # B. ladder on the 17 replayed targets
        ladder = {}
        for t, out in P.imap_unordered(ladder_target, evaluation):
            ladder[t] = out
            log(stage="ladder", target=t)
        ok = all(max(v[d]["exactness"]["first_corner_vs_first_impl"], v[d]["exactness"]["second_corner_vs_second_impl"]) < 1e-12
                 for v in ladder.values() for d in ("V1", "V2"))
        sealed_ok = all(abs(ladder[t]["V1"]["coverage"]["first_impl"] - sealed_lab["control"][t]["300"]["coverage"]) < 1e-12
                        for t in evaluation)
        ladder_out = {"corners_exact": ok, "replay_matches_sealed_coverage": sealed_ok,
                      "targets": {t: ladder[t] for t in evaluation}}
        dump("factor_ladder.json", ladder_out)
        if not (ok and sealed_ok):
            prog.close()
            raise SystemExit("ladder corners or replay do not match; stopping before the nested audit")

        # A. nested audit on all 19 systems
        jobs = [(t, cfg, a.subsets, a.draws) for cfg in NESTED_CONFIGS for t in pool]
        res = {}
        for t, cfg, out in P.imap_unordered(nested_system, jobs):
            res[(t, cfg)] = out
            log(stage="nested", target=t, config=cfg)
        nested = nested_summary(res, pool, a.subsets)
        nested["raw"] = {f"{cfg}/{t}": res[(t, cfg)] for (t, cfg) in sorted(res)}
        dump("nested_audit.json", nested)

        # C. cluster bootstrap
        step = max(1, a.boot // (a.procs * 4))
        chunks = [(i, min(i + step, a.boot), w300) for i in range(0, a.boot, step)]
        rows = []
        for i, part in enumerate(P.imap(boot_chunk, chunks)):
            rows += part
            log(stage="bootstrap", chunk=i, of=len(chunks))
    R = np.array(rows, float)
    neq_sealed = np.array([sealed_sum["labels_equivalent_stratppi"]["per_target"][t] for t in evaluation])
    boot = {"B": a.boot, "resampling": "the AMENDMENT-2 question-level resamples (seeds [b, 2026, 12, 4]); bins rebuilt",
            "k10_primary": {"count17_percentile95": pct(R[:, 0]), "count15_percentile95": pct(R[:, 1]),
                            "ratio17_percentile95": pct(R[:, 2]), "ratio15_percentile95": pct(R[:, 3]),
                            "share_ratio17_lt1": float(np.mean(R[:, 2] < 1)), "width17_percentile95": pct(R[:, 4]),
                            "sealed_point": {"count17": sealed_sum["all_sources_K10"]["strat_between_t"]["covered"]}},
            "labels_equivalent": {"control_width": "held at the sealed n = 300 Monte Carlo mean width per target",
                                  "median_point": float(np.median(neq_sealed)), "mean_point": float(neq_sealed.mean()),
                                  "median_percentile95": pct(R[:, 5]), "mean_percentile95": pct(R[:, 6])}}
    # D. check-then-act: Monte Carlo interval for the cohort mean coverage, conditional on the data
    cta = {}
    for m in ("50", "100"):
        p = np.array([sealed_lab["check_then_act"][t][m]["coverage"] for t in evaluation])
        se = math.sqrt(float((p * (1 - p) / 5000).sum())) / len(p)
        cta[m] = {"mean_coverage": float(p.mean()), "monte_carlo_lo": float(p.mean() - 1.959963984540054 * se),
                  "monte_carlo_hi": float(p.mean() + 1.959963984540054 * se),
                  "note": "trial randomness only, for these 17 systems and their labeled rows; not an interval over systems or questions"}
    dump("bootstrap_recompute.json", {"exactness": ex, "cluster_bootstrap": boot, "check_then_act_monte_carlo": cta})

    ref = nested["matched_fractions"]["implementations"]["reference_glide"]
    summary = {"pool": pool, "evaluation_cohort": evaluation, "subsets": a.subsets, "draws": a.draws, "boot": a.boot,
               "exactness": ex,
               "nested_verdict": {cfg: {i: nested[cfg]["implementations"][i]["verdict"] for i in IMPLS} for cfg in NESTED_CONFIGS},
               "nested_pooled": {cfg: {i: nested[cfg]["implementations"][i]["pooled_19"] for i in IMPLS} for cfg in NESTED_CONFIGS},
               "nested_post3": {cfg: {i: nested[cfg]["implementations"][i]["per_system"][POST3] for i in IMPLS} for cfg in NESTED_CONFIGS},
               "nested_paper_systems": {cfg: {s: nested[cfg]["implementations"]["reference_glide"]["per_system"][s] for s in PAPER_SYSTEMS}
                                        for cfg in NESTED_CONFIGS},
               "ladder_post3": ladder[POST3],
               "bootstrap": boot, "check_then_act_monte_carlo": cta, "elapsed_s": round(time.time() - t0, 1)}
    dump("summary.json", summary)
    prog.close()
    print(f"nested (matched fractions, reference): {ref['verdict']}; subset truth {ref['pooled_19']['cov_subset_truth']['mean']:.4f}, "
          f"population truth {ref['pooled_19']['cov_population_truth']['mean']:.4f}, "
          f"diff {ref['pooled_19']['paired_diff_subset_minus_population']}")
    lp = ladder[POST3]["V1"]
    print(f"Post-3 V1 ladder: first {lp['coverage']['first_impl']:.4f}, second {lp['coverage']['second_impl']:.4f}, "
          f"attribution {lp['gap_attribution']}")
    print(f"K=10 ratio17 {boot['k10_primary']['ratio17_percentile95']}; labels-equivalent median {boot['labels_equivalent']['median_point']:.1f} "
          f"{boot['labels_equivalent']['median_percentile95']}")


if __name__ == "__main__":
    main()
