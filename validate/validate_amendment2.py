"""Independent validator for the AMENDMENT-2 run (family-blocked transfer, question split, cluster bootstrap, StratPPI audit).

Written from AMENDMENT-2.md, PROTOCOL.md and the StratPPI paper (section 4), not from the producer code. It imports
nothing from src/ or scripts/; ratings.csv loading and the Wilson helper come from validate/validate_extension.py.
- family_blocked.json: every per-target number of the four source rules recomputed exactly (tolerance 1e-9).
- question_split.json: this validator's own random halves; summaries compared within Monte Carlo tolerances.
  Identity: the split code with both halves set to all 1,000 questions reproduces the full-data numbers exactly.
- cluster_bootstrap.json: this validator's own question-level resamples; percentile bounds compared with tolerances.
- stratppi_audit.json: selection gaps and z values exactly, Bonferroni Clopper-Pearson bounds exactly from the
  counts, the verdict rule from AMENDMENT-2.md, the replay against the sealed control, and a third StratPPI
  implementation on fresh draws for Post-3, Post-7 and the two paper systems under V1 and V2.
Then plants corruptions (reorder, score change, membership change, label flip, count change) and requires each to fail
a check that passes on the clean outputs. Version 2 fixes two defects of version 1 (see changes_from_version_1 in the record).

Usage: <venv python> validate/validate_amendment2.py <ratings.csv> <run_dir> <out.json> [--boot 2000] [--splits 250] [--draws 5000]
"""
import argparse
import copy
import gzip
import hashlib
import json
import math
import os
import sys

import numpy as np
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from validate_extension import RATINGS_SHA, load_ratings, sha  # noqa: E402

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
NONRANDOM = ("RTR-1", "RTR-3", "RTR-5", "RTR-7")
DEV = ("RTR-10", "Post-6")
RERANKED = ("Post+auto_ais_reranking", "RTR+auto_ais_reranking")
RULES = ("primary", "no_reranked", "family_blocked", "family_blocked_no_reranked")
BOOT_RULES = ("primary", "no_reranked", "family_blocked")
TOL = 1e-9
Z = stats.norm.ppf(0.975)
K = 5
AUDIT_SYSTEMS = ("Post-3", "Post-7", "RTR-10", "Post-6")


def family(s):
    return "Post" if s.startswith("Post") else ("RTR" if s.startswith("RTR") else s)


class Frame:
    """Aligned arrays for the 19 randomly labeled systems: rows in one common question order."""

    def __init__(self, data):
        self.pool = sorted(s for s in data if s not in NONRANDOM)
        self.evaluation = [s for s in self.pool if s not in DEV]
        order = sorted(data[self.pool[0]]["q"])
        self.f, self.y = [], []
        for s in self.pool:
            pos = {q: i for i, q in enumerate(data[s]["q"])}
            if len(pos) != len(order) or set(pos) != set(order):
                raise SystemExit(f"{s}: question set differs from {self.pool[0]}")
            idx = np.array([pos[q] for q in order])
            self.f.append(data[s]["f"][idx])
            self.y.append(data[s]["y"][idx])
        self.f, self.y = np.array(self.f), np.array(self.y)
        lab = ~np.isnan(self.y)
        self.same_labeled = bool((lab == lab[0]).all())
        self.L = np.flatnonzero(lab[0])
        self.U = np.flatnonzero(~lab[0])
        self.fl, self.yl = self.f[:, self.L], self.y[:, self.L]
        self.ix = {s: i for i, s in enumerate(self.pool)}

    def tables(self, f_all, fl, yl, wl=None):
        """Per bin-defining system x: edges on x's scores over all rows, then per source s the bin sums of Y - f."""
        S = len(self.pool)
        edges = np.array([np.quantile(f_all[x], np.linspace(0, 1, K + 1)[1:-1]) for x in range(S)])
        wl = np.ones(fl.shape[1]) if wl is None else wl
        num, den = np.zeros((S, S, K)), np.zeros((S, S, K))
        r = yl - fl
        for x in range(S):
            for s in range(S):
                b = np.searchsorted(edges[x], fl[s], side="right")
                num[x, s] = np.bincount(b, weights=r[s] * wl, minlength=K)
                den[x, s] = np.bincount(b, weights=wl, minlength=K)
        return edges, num, den

    def target_stats(self, edges, fl, yl, wl=None):
        S = len(self.pool)
        wl = np.ones(fl.shape[1]) if wl is None else wl
        tot = wl.sum()
        w = np.array([np.bincount(np.searchsorted(edges[x], fl[x], side="right"), weights=wl, minlength=K) / tot for x in range(S)])
        return w, (fl * wl).sum(1) / tot, (yl * wl).sum(1) / tot

    def plan(self, rule):
        """Per target: (sources, calibration list of (u, sources of u))."""
        out = {}
        for t in self.pool:
            excl = set(RERANKED) if "no_reranked" in rule else set()
            if rule.startswith("family"):
                src = [s for s in self.pool if family(s) != family(t) and s not in excl]
                calib = [u for u in self.pool if u != t and u not in excl]
                inner = [(u, [s for s in self.pool if s not in (t, u) and s not in excl and family(s) != family(u)]) for u in calib]
            else:
                src = [s for s in self.pool if s != t and s not in excl]
                inner = [(u, [s for s in src if s != u]) for u in src]
            out[t] = (src, inner)
        return out


def estimates(fr, tabs, tstat, x, srcs):
    _, num, den = tabs
    w, mf, _ = tstat
    m = np.zeros(len(fr.pool))
    m[[fr.ix[s] for s in srcs]] = 1
    n_k, d_k = m @ num[x], m @ den[x]
    delta = np.where(d_k > 0, n_k / np.where(d_k > 0, d_k, 1), 0.0)
    strat = mf[x] + float(w[x] @ delta)
    unstrat = mf[x] + n_k.sum() / d_k.sum()
    return strat, unstrat


def evaluate(fr, tabs_src, tstat_tgt, plans):
    """Zero-label rule results for every target; sources use tabs_src, targets and truths use tstat_tgt."""
    truth = tstat_tgt[2]
    res = {}
    for rule, plan in plans.items():
        rows = []
        for t in fr.pool:
            src, inner = plan[t]
            x = fr.ix[t]
            est = estimates(fr, tabs_src, tstat_tgt, x, src)
            errs = np.array([[e - truth[fr.ix[u]] for e in estimates(fr, tabs_src, tstat_tgt, fr.ix[u], su)] for u, su in inner])
            row = {"target": t, "truth": float(truth[x]), "sources": sorted(src), "in_evaluation_cohort": t in fr.evaluation}
            for j, kind in enumerate(("strat", "unstrat")):
                rms = float(np.sqrt(np.mean(errs[:, j] ** 2)))
                h_t, h_r = stats.t.ppf(0.975, len(inner)) * rms, float(np.max(np.abs(errs[:, j])))
                e = float(est[j])
                row[kind] = {"estimate": e, "error": e - float(truth[x]), "inner_rms": rms, "n_calib": len(inner)}
                for nm, h in (("between_t", h_t), ("rank_max", h_r)):
                    lo, hi = e - h, e + h
                    row[kind][nm] = {"lo": lo, "hi": hi, "width": hi - lo, "covers": bool(lo <= truth[x] <= hi)}
            rows.append(row)
        res[rule] = rows
    return res


def summarize(rows, names):
    sub = [r for r in rows if r["target"] in names]
    es = np.array([r["strat"]["error"] for r in sub])
    eu = np.array([r["unstrat"]["error"] for r in sub])
    out = {"of": len(sub)}
    for kind, e in (("strat", es), ("unstrat", eu)):
        out[f"{kind}_covered"] = int(sum(r[kind]["between_t"]["covers"] for r in sub))
        out[f"{kind}_rank_covered"] = int(sum(r[kind]["rank_max"]["covers"] for r in sub))
        out[f"{kind}_mean_width"] = float(np.mean([r[kind]["between_t"]["width"] for r in sub]))
        out[f"{kind}_rms_error"] = float(np.sqrt(np.mean(e ** 2)))
    out["rms_ratio"] = out["strat_rms_error"] / out["unstrat_rms_error"]
    return out


def leaf_diff(a, b, path, out, tol=TOL):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append(f"{path}.{k}: present on one side only")
            else:
                leaf_diff(a[k], b[k], f"{path}.{k}", out, tol)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append(f"{path}: length {len(a)} vs {len(b)}")
        for i, (x, y) in enumerate(zip(a, b)):
            leaf_diff(x, y, f"{path}[{i}]", out, tol)
    elif isinstance(a, bool) or isinstance(b, bool) or isinstance(a, str) or isinstance(b, str):
        if a != b:
            out.append(f"{path}: {a!r} vs {b!r}")
    elif not (abs(float(a) - float(b)) <= tol or (math.isnan(float(a)) and math.isnan(float(b)))):
        out.append(f"{path}: {a!r} vs {b!r}")


def full_data(fr, plans):
    ones = np.ones(len(fr.L))
    tabs = fr.tables(fr.f, fr.fl, fr.yl)
    return evaluate(fr, tabs, fr.target_stats(tabs[0], fr.fl, fr.yl), plans), tabs


def split_eval(fr, plans, tabs_all, a_mask):
    """Corrections from half A, target shares, means and truth from half B, then the reverse direction."""
    edges = tabs_all[0]
    out = []
    for A in (a_mask, ~a_mask):
        B = ~A
        tabs_a = fr.tables(fr.f, fr.fl, fr.yl, A.astype(float))
        tst_b = fr.target_stats(edges, fr.fl, fr.yl, B.astype(float))
        out.append(evaluate(fr, tabs_a, tst_b, plans))
    return out


def rule_numbers(fr, res, rule):
    rows = res[rule]
    e17, n15 = set(fr.evaluation), set(fr.evaluation) - set(RERANKED)
    s17, s15 = summarize(rows, e17), summarize(rows, n15)
    return {"count17": s17["strat_covered"], "count15": s15["strat_covered"], "unstrat_count17": s17["unstrat_covered"],
            "ratio17": s17["rms_ratio"], "ratio15": s15["rms_ratio"], "width17": s17["strat_mean_width"],
            "width15": s15["strat_mean_width"], "covered": {r["target"]: r["strat"]["between_t"]["covers"] for r in rows}}


def question_split_mc(fr, plans, tabs_all, splits, seed):
    rng = np.random.default_rng(seed)
    rec = {r: [] for r in plans}
    n = len(fr.L)
    for _ in range(splits):
        a = np.zeros(n, bool)
        a[rng.permutation(n)[: n // 2]] = True
        for res in split_eval(fr, plans, tabs_all, a):
            for r in plans:
                rec[r].append(rule_numbers(fr, res, r))
    return rec


def cluster_boot_mc(fr, plans, B, seed):
    rng = np.random.default_rng(seed)
    rec = {r: [] for r in plans}
    nL, nU = len(fr.L), len(fr.U)
    for _ in range(B):
        iL = fr.L[rng.integers(0, nL, nL)]
        iU = fr.U[rng.integers(0, nU, nU)]
        f_all = fr.f[:, np.concatenate([iL, iU])]
        fl, yl = fr.f[:, iL], fr.y[:, iL]
        tabs = fr.tables(f_all, fl, yl)
        res = evaluate(fr, tabs, fr.target_stats(tabs[0], fl, yl), plans)
        for r in plans:
            rec[r].append(rule_numbers(fr, res, r))
    return rec


def pct(x):
    lo, hi = np.percentile(np.asarray(x, float), (2.5, 97.5))
    return float(lo), float(hi)


def clopper_pearson(k, n, alpha):
    lo = 0.0 if k == 0 else float(stats.beta.ppf(alpha / 2, k, n - k + 1))
    hi = 1.0 if k == n else float(stats.beta.ppf(1 - alpha / 2, k + 1, n - k))
    return lo, hi


def stratppi_third(y_lab, f_lab, f_unl, edges):
    """StratPPI (Fisch et al. 2024, section 4) with PPI++ power tuning per stratum; strata weights from the population."""
    bl = np.searchsorted(edges, f_lab, side="right")
    bu = np.searchsorted(edges, f_unl, side="right")
    N = len(f_lab) + len(f_unl)
    est, var = 0.0, 0.0
    for k in range(K):
        yk, fk, uk = y_lab[bl == k], f_lab[bl == k], f_unl[bu == k]
        nk, Nk = len(yk), len(uk)
        wk = (nk + Nk) / N
        if wk == 0:
            continue
        fall = np.concatenate([fk, uk])
        vf = fall.var(ddof=1)
        lam = 0.0 if vf == 0 or nk < 2 else float(np.cov(yk, fk, ddof=1)[0, 1] / ((1 + nk / Nk) * vf))
        rk = yk - lam * fk
        est += wk * (lam * uk.mean() + rk.mean())
        var += wk ** 2 * (lam ** 2 * uk.var(ddof=1) / Nk + rk.var(ddof=1) / nk)
    h = Z * math.sqrt(var)
    return est, est - h, est + h


def audit_mc(fr, draws, seed):
    rng = np.random.default_rng(seed)
    out = {}
    for s in AUDIT_SYSTEMS:
        x = fr.ix[s]
        f_all, lab_f, lab_y = fr.f[x], fr.fl[x], fr.yl[x]
        theta = float(lab_y.mean())
        in_l = np.zeros(f_all.shape[0], bool)
        in_l[fr.L] = True
        e1 = np.quantile(f_all, np.linspace(0, 1, K + 1)[1:-1])
        e2 = np.quantile(lab_f, np.linspace(0, 1, K + 1)[1:-1])
        cov = {"v1": 0, "v2": 0}
        for _ in range(draws):
            pick = rng.choice(len(lab_f), 300, replace=False)
            rest = np.ones(len(lab_f), bool)
            rest[pick] = False
            f_unl_v1 = np.concatenate([f_all[~in_l], lab_f[rest]])
            for v, fu, e in (("v1", f_unl_v1, e1), ("v2", lab_f[rest], e2)):
                _, lo, hi = stratppi_third(lab_y[pick], lab_f[pick], fu, e)
                cov[v] += int(lo <= theta <= hi)
        out[s] = {v: {"covered": c, "trials": draws, "coverage": c / draws,
                      "simultaneous_95": clopper_pearson(c, draws, 0.05 / 19)} for v, c in cov.items()}
    return out


def seal_checks(name):
    seal = json.load(open(os.path.join(PKG, "results", name)))
    return [{"name": f"seal {name}: {f}", "ok": sha(os.path.join(PKG, f)) == h, "detail": h[:12]} for f, h in seal["files"].items()]


def check(checks, name, ok, detail=""):
    checks.append({"name": name, "ok": bool(ok), "detail": str(detail)[:600]})


def validate(ctx, out, det):
    """Compare the run outputs (out) with this validator's recomputation (det = deterministic, ctx = Monte Carlo)."""
    fr = ctx["frame"]
    checks = []
    check(checks, "ratings.csv sha256 equals the environment/README value", det["ratings_sha"] == RATINGS_SHA, det["ratings_sha"])
    check(checks, "receipt input sha256 equals ratings.csv", out["_receipt_input_sha"] == det["ratings_sha"])
    check(checks, "19 randomly labeled systems share one set of 1,000 labeled questions",
          fr.same_labeled and len(fr.L) == 1000 and len(fr.pool) == 19)
    ex = out["exactness.json"]
    check(checks, "exactness.json: passed, every max_abs_diff <= 1e-9, 0 coverage flips",
          ex["passed"] is True and all(v["max_abs_diff"] <= 1e-9 and v["cover_flips"] == 0 for k, v in ex.items() if isinstance(v, dict) and "cover_flips" in v)
          and ex["bootstrap_replicates_vs_slow_path"]["max_abs_diff"] <= 1e-9)
    fb = out["family_blocked.json"]
    e17, n15 = set(fr.evaluation), set(fr.evaluation) - set(RERANKED)
    for rule in RULES:
        mine = {r["target"]: r for r in det["full"][rule]}
        theirs = {r["target"]: r for r in fb[rule]["per_target"]}
        diffs = []
        check(checks, f"family_blocked.json {rule}: 19 targets in pool order", [r["target"] for r in fb[rule]["per_target"]] == fr.pool)
        for t in fr.pool:
            if t not in theirs:
                diffs.append(f"{t}: missing")
                continue
            leaf_diff(mine[t], theirs[t], f"{rule}.{t}", diffs)
        check(checks, f"family_blocked.json {rule}: every per-target value recomputed (1e-9)", not diffs, diffs[:5])
        agg = []
        for key, names in (("evaluation_17", e17), ("non_reranked_15", n15), ("reranked_2", set(RERANKED))):
            leaf_diff(summarize(det["full"][rule], names), fb[rule][key], f"{rule}.{key}", agg)
        check(checks, f"family_blocked.json {rule}: aggregates over 17, 15 and 2 targets recomputed", not agg, agg[:5])
    for rule, sealed_key in (("primary", "primary_all_sources_K5"), ("no_reranked", "no_judge_reranked_sources_K5")):
        sealed = {r["target"]: r for r in out["_sealed_zero_label"][sealed_key]}
        d = []
        for r in fb[rule]["per_target"]:
            for kind in ("strat", "unstrat"):
                for k2 in ("estimate", "error", "inner_rms"):
                    if abs(r[kind][k2] - sealed[r["target"]][kind][k2]) > TOL:
                        d.append(f"{r['target']}.{kind}.{k2}")
                iv = sealed[r["target"]][kind]["intervals"]
                if r[kind]["between_t"]["covers"] != iv["between_t"]["covers"] or r[kind]["rank_max"]["covers"] != iv["rank_max"]["covers"]:
                    d.append(f"{r['target']}.{kind}.covers")
        check(checks, f"family_blocked.json {rule} equals the sealed extension-run1 {sealed_key}", not d, d[:5])
    fbr = {r["target"]: r for r in fb["family_blocked"]["per_target"]}
    leak = [t for t, r in fbr.items() if any(family(s) == family(t) for s in r["sources"])]
    check(checks, "family-blocked sources never share the target's family", not leak, leak)
    # question split
    qs = out["question_split.json"]
    check(checks, "question split: identity, both halves = all 1,000 questions reproduce the full-data rules exactly", det["split_identity_ok"])
    check(checks, "question_split.json: 500 splits, 1,000 evaluations, halves of 500",
          (qs["splits"], qs["evaluations"], qs["half_size"]) == (500, 1000, 500))
    qmc = ctx["qs"]
    for rule in RULES:
        rec, rep = qmc[rule], qs[rule]
        n_m, n_p = len(rec), qs["evaluations"]
        bad = []
        for key, mk in (("mean_count17", "count17"), ("mean_count15", "count15"), ("mean_unstrat_count17", "unstrat_count17"),
                        ("mean_width17", "width17"), ("mean_width15", "width15")):
            v = np.array([r[mk] for r in rec], float)
            tol = 4 * v.std(ddof=1) * math.sqrt(1 / n_m + 1 / n_p) + 1e-9
            if abs(v.mean() - rep[key]) > tol:
                bad.append(f"{key}: validator {v.mean():.4f} vs run {rep[key]:.4f} (tol {tol:.4f})")
        for key, mk in (("median_ratio17", "ratio17"), ("median_ratio15", "ratio15")):
            v = np.array([r[mk] for r in rec], float)
            tol = 4 * 1.2533 * v.std(ddof=1) * math.sqrt(1 / n_m + 1 / n_p)
            if abs(np.median(v) - rep[key]) > tol:
                bad.append(f"{key}: validator {np.median(v):.4f} vs run {rep[key]:.4f} (tol {tol:.4f})")
        for t in fr.evaluation:
            p = np.mean([r["covered"][t] for r in rec])
            q = rep["per_target_coverage"][t]
            pq = max((p + q) / 2 * (1 - (p + q) / 2), 0.25 / n_m)
            tol = 4 * math.sqrt(pq * (1 / n_m + 1 / n_p))
            if abs(p - q) > tol:
                bad.append(f"per_target_coverage {t}: validator {p:.3f} vs run {q:.3f} (tol {tol:.3f})")
        dist = rep["count17_distribution"]
        if sum(dist.values()) != n_p or abs(sum(int(k) * v for k, v in dist.items()) / n_p - rep["mean_count17"]) > TOL:
            bad.append("count17_distribution does not sum to the evaluations or its mean")
        check(checks, f"question_split.json {rule}: summaries within Monte Carlo tolerance of the validator's own splits", not bad, bad[:6])
    # cluster bootstrap
    cb = out.get("cluster_bootstrap.json")
    check(checks, "cluster_bootstrap.json present", cb is not None)
    if cb is not None:
        check(checks, "cluster_bootstrap.json: B = 10,000", cb.get("B") == 10000)
        for rule in BOOT_RULES:
            rec, rep = ctx["boot"][rule], cb[rule]
            bad = []
            for key, mk, absol in (("count17_percentile95", "count17", 1.0), ("count15_percentile95", "count15", 1.0),
                                   ("ratio17_percentile95", "ratio17", None), ("ratio15_percentile95", "ratio15", None),
                                   ("width17_percentile95", "width17", None), ("width15_percentile95", "width15", None)):
                v = np.array([r[mk] for r in rec], float)
                lo, hi = pct(v)
                tol = absol if absol is not None else max(0.01, 0.15 * (hi - lo))
                if abs(lo - rep[key]["lo"]) > tol or abs(hi - rep[key]["hi"]) > tol:
                    bad.append(f"{key}: validator [{lo:.4f}, {hi:.4f}] vs run [{rep[key]['lo']:.4f}, {rep[key]['hi']:.4f}] (tol {tol:.3f})")
            for key, mk in (("mean_count17", "count17"), ("mean_count15", "count15")):
                v = np.array([r[mk] for r in rec], float)
                # variance floor 0.25 / n, as for per-target coverage: a count that never moved in this validator's
                # resamples must not give a zero tolerance (version 1 failed on 15.0000 vs 14.9997 that way)
                tol = 4 * math.sqrt(max(v.var(ddof=1), 0.25 / len(v)) * (1 / len(v) + 1 / cb["B"])) + 1e-9
                if abs(v.mean() - rep[key]) > tol:
                    bad.append(f"{key}: validator {v.mean():.4f} vs run {rep[key]:.4f} (tol {tol:.4f})")
            if abs(rep["coverage17_percentile95"]["lo"] - rep["count17_percentile95"]["lo"] / 17) > TOL:
                bad.append("coverage17 is not count17 / 17")
            if sum(rep["count17_distribution"].values()) != cb["B"]:
                bad.append("count17_distribution does not sum to B")
            check(checks, f"cluster_bootstrap.json {rule}: percentile bounds within tolerance of the validator's own resamples", not bad, bad[:6])
    # StratPPI audit
    au = out.get("stratppi_audit.json")
    check(checks, "stratppi_audit.json present", au is not None)
    if au is not None:
        sel = []
        for t in fr.pool:
            leaf_diff(det["selection"][t], au["selection"][t], f"selection.{t}", sel)
        check(checks, "audit selection: label-free gaps and z values recomputed for 19 systems (1e-9)", not sel, sel[:5])
        sealed_ctrl = out["_sealed_control"]
        rp = []
        for t in fr.evaluation:
            r = au["replay_sealed_draws"][t]
            k = sum(round(p["coverage"] * p["trials"]) for p in sealed_ctrl[t]["300"]["per_seed"])
            if r["trials"] != 5000 or r["prod"]["covered"] != k or not r["replay_matches_sealed_per_seed"]:
                rp.append(f"{t}: replay {r['prod']['covered']} vs sealed {k}")
        check(checks, "audit replay: first implementation reproduces the sealed n = 300 covered counts on 17 targets", not rp, rp[:5])
        p3 = au["replay_sealed_draws"]["Post-3"]
        check(checks, "audit replay Post-3: first implementation 4,426 of 5,000 (0.8852), the sealed 0.885",
              p3["prod"]["covered"] == round(sealed_ctrl["Post-3"]["300"]["coverage"] * 5000), p3["prod"]["covered"])
        ident, simb = [], []
        for t, blk in au["new_draws"].items():
            for k2, st in blk.items():
                if isinstance(st, dict) and "covered" in st:
                    if st["trials"] != 10000 or abs(st["coverage"] - st["covered"] / st["trials"]) > TOL:
                        ident.append(f"{t}.{k2}")
                    lo, hi = clopper_pearson(st["covered"], st["trials"], 0.05 / 19)
                    s = au["simultaneous_95"]["new_draws_19_systems"][t][k2]
                    if abs(lo - s["lo"]) > TOL or abs(hi - s["hi"]) > TOL or s["below_nominal"] != (hi < 0.95):
                        simb.append(f"{t}.{k2}")
        for t, s in au["simultaneous_95"]["sealed_n300_17_targets"].items():
            lo, hi = clopper_pearson(s["covered"], 5000, 0.05 / 17)
            k = round(sealed_ctrl[t]["300"]["coverage"] * 5000)
            if s["covered"] != k or abs(lo - s["lo"]) > TOL or abs(hi - s["hi"]) > TOL or s["below_nominal"] != (hi < 0.95):
                simb.append(f"sealed.{t}")
        check(checks, "audit new draws: 19 systems x 10,000 draws, coverage = covered / trials", not ident and len(au["new_draws"]) == 19, ident[:5])
        check(checks, "audit simultaneous 95%: Bonferroni Clopper-Pearson bounds and below-nominal flags recomputed", not simb, simb[:5])
        code = verdict_rule(au)
        check(checks, f"audit verdict recomputed from the AMENDMENT-2.md rule: {code}", code == au["verdict"]["code"], au["verdict"]["code"])
        third = ctx["audit"]
        bad = []
        for s in AUDIT_SYSTEMS:
            for v in ("v1", "v2"):
                mine = third[s][v]
                cands = [au["new_draws"][s][f"{v}_{impl}"] for impl in ("prod", "indep")]
                ok_num = any(abs(mine["coverage"] - c["coverage"]) <= 4 * math.sqrt(max(c["coverage"] * (1 - c["coverage"]), 1e-4)
                                                                              * (1 / mine["trials"] + 1 / c["trials"])) + 0.02 for c in cands)
                below = mine["simultaneous_95"][1] < 0.95
                run_below = au["simultaneous_95"]["new_draws_19_systems"][s][f"{v}_indep"]["below_nominal"]
                if not ok_num or below != run_below:
                    bad.append(f"{s} {v}: third implementation {mine['coverage']:.4f} (below nominal {below}) vs run "
                               f"{[round(c['coverage'], 4) for c in cands]} (second implementation below nominal {run_below})")
        check(checks, "audit: third StratPPI implementation on fresh draws agrees with the run's coverage and below-nominal flags",
              not bad, bad[:6])
    sm = out.get("summary.json")
    check(checks, "summary.json present", sm is not None)
    if sm is not None:
        d = []
        for rule in RULES:
            leaf_diff({k: fb[rule][k] for k in ("evaluation_17", "non_reranked_15", "reranked_2")}, sm["family_blocked"][rule], f"summary.fb.{rule}", d)
            leaf_diff({k: v for k, v in qs[rule].items() if k not in ("per_target_coverage", "count17_distribution")},
                      sm["question_split"][rule], f"summary.qs.{rule}", d)
        if cb is not None:
            leaf_diff(cb, sm["cluster_bootstrap"], "summary.cb", d)
        if au is not None:
            leaf_diff(au["verdict"], sm["audit_verdict"], "summary.verdict", d)
        check(checks, "summary.json repeats family_blocked, question_split, cluster_bootstrap and the verdict unchanged", not d, d[:5])
        check(checks, "summary.json pool and evaluation cohort", sm["pool"] == fr.pool and sm["evaluation_cohort"] == fr.evaluation)
        pdd = []
        for rule, sealed_key in (("primary", "primary_all_sources_K5"), ("no_reranked", "no_judge_reranked_sources_K5")):
            rows = out["_sealed_zero_label"][sealed_key]
            sub = [r for r in rows if r["target"] in n15]
            es = np.array([r["strat"]["error"] for r in sub])
            eu = np.array([r["unstrat"]["error"] for r in sub])
            mine = {"of": 15, "strat_covered": int(sum(r["strat"]["intervals"]["between_t"]["covers"] for r in sub)),
                    "unstrat_covered": int(sum(r["unstrat"]["intervals"]["between_t"]["covers"] for r in sub)),
                    "strat_mean_width": float(np.mean([r["strat"]["intervals"]["between_t"]["width"] for r in sub])),
                    "unstrat_mean_width": float(np.mean([r["unstrat"]["intervals"]["between_t"]["width"] for r in sub])),
                    "strat_rms": float(np.sqrt((es ** 2).mean())), "unstrat_rms": float(np.sqrt((eu ** 2).mean())),
                    "rms_ratio": float(np.sqrt((es ** 2).mean()) / np.sqrt((eu ** 2).mean())),
                    "unstrat_errors": {r["target"]: r["unstrat"]["error"] for r in sub},
                    "strat_errors": {r["target"]: r["strat"]["error"] for r in sub}}
            rep = sm["pool_dependence"]
            node = rep.get(f"{sealed_key}/non_reranked_15")
            if node is None:
                pdd.append(f"pool_dependence has no entry {sealed_key}/non_reranked_15")
                continue
            leaf_diff(mine, node, f"pool_dependence.{sealed_key}/non_reranked_15", pdd)
            sub17 = [r for r in rows if r["target"] in e17]
            node17 = rep.get(f"{sealed_key}/evaluation_17", {})
            mine17 = {"of": 17, "strat_covered": int(sum(r["strat"]["intervals"]["between_t"]["covers"] for r in sub17)),
                      "strat_mean_width": float(np.mean([r["strat"]["intervals"]["between_t"]["width"] for r in sub17])),
                      "unstrat_errors": {r["target"]: r["unstrat"]["error"] for r in sub17}}
            if set(mine17) - set(node17):
                pdd.append(f"pool_dependence {sealed_key}/evaluation_17 lacks {sorted(set(mine17) - set(node17))}")
            else:
                leaf_diff(mine17, {k: node17[k] for k in mine17}, f"pool_dependence.{sealed_key}/evaluation_17", pdd)
        check(checks, "pool dependence (A5) on the 15 non-reranked targets recomputed from the sealed outputs", not pdd, pdd[:5])
    return checks


def verdict_rule(au):
    """AMENDMENT-2.md 'Decision rule for the audit', applied to the run's own numbers."""
    rep, sim = au["replay_sealed_draws"], au["simultaneous_95"]["new_draws_19_systems"]
    p3 = sim["Post-3"]
    if not all(r["replay_matches_sealed_per_seed"] for r in rep.values()):
        return "replay_failed"
    many_differ = any(r["share_bounds_differ_gt_0.002"] > 0.01 for r in rep.values())
    if many_differ and p3["v1_prod"]["below_nominal"] and not p3["v1_indep"]["below_nominal"]:
        return "bug_in_first_implementation"
    if p3["v1_prod"]["below_nominal"] and p3["v1_indep"]["below_nominal"]:
        v2_below = p3["v2_prod"]["below_nominal"] or p3["v2_indep"]["below_nominal"]
        return "estimator_failure_on_this_system" if v2_below else "design_mismatch"
    if not p3["v1_prod"]["below_nominal"] and not p3["v1_indep"]["below_nominal"]:
        return "not_reproduced_on_new_draws"
    return "implementations_disagree"


def deterministic(fr, raw_sha):
    plans = {r: fr.plan(r) for r in RULES}
    full, tabs = full_data(fr, plans)
    # with A = all and B = all the split path must equal the full data (the reverse direction would have empty halves)
    tabs_a = fr.tables(fr.f, fr.fl, fr.yl, np.ones(len(fr.L)))
    same = evaluate(fr, tabs_a, fr.target_stats(tabs[0], fr.fl, fr.yl, np.ones(len(fr.L))), plans)
    d = []
    leaf_diff(full, same, "identity", d, tol=1e-12)
    selection = {}
    for s in fr.pool:
        x = fr.ix[s]
        fa, flab = fr.f[x], fr.fl[x]
        fu = fr.f[x, fr.U]
        se = fa.std(ddof=1) * math.sqrt(1 / len(flab) - 1 / len(fa))
        selection[s] = {"mean_f_labeled": float(flab.mean()), "mean_f_unlabeled": float(fu.mean()), "mean_f_all": float(fa.mean()),
                        "gap_all_minus_labeled": float(fa.mean() - flab.mean()),
                        "gap_z_under_random_labeling": float((fa.mean() - flab.mean()) / se)}
    return {"ratings_sha": raw_sha, "full": full, "split_identity_ok": not d, "selection": selection, "plans": plans, "tabs": tabs}


def load_outputs(run_dir):
    out = {}
    for n in ("exactness.json", "family_blocked.json", "question_split.json", "stratppi_audit.json", "cluster_bootstrap.json", "summary.json"):
        p = os.path.join(run_dir, n)
        out[n] = json.load(open(p)) if os.path.exists(p) else None
    receipt = os.path.join(os.path.dirname(run_dir.rstrip("/")), os.path.basename(run_dir.rstrip("/")) + ".receipt.json.gz")
    out["_receipt_input_sha"] = list(json.load(gzip.open(receipt))["input_sha256"].values())[0] if os.path.exists(receipt) else None
    sealed = os.path.join(PKG, "results", "extension-run1")
    out["_sealed_zero_label"] = json.load(open(os.path.join(sealed, "zero_label_per_target.json")))
    out["_sealed_control"] = json.load(open(os.path.join(sealed, "labeled_per_target.json")))["control"]
    return out, receipt


def corrupt_tests(ctx, out, data, raw_sha):
    """A corruption counts as rejected only if a check that passes on the clean outputs fails on the corrupted ones."""
    tests = []
    clean_failed = {c["name"] for c in validate(ctx, out, ctx["det"]) if not c["ok"]}

    def run(name, out2=None, data2=None):
        det = ctx["det"] if data2 is None else deterministic(Frame(data2), raw_sha)
        ch = validate(ctx, out2 if out2 is not None else out, det)
        failed = [c["name"] for c in ch if not c["ok"] and c["name"] not in clean_failed]
        tests.append({"name": name, "rejected": bool(failed), "failed_checks": failed[:4]})

    o = copy.deepcopy(out)
    pt = o["family_blocked.json"]["family_blocked"]["per_target"]
    pt[2]["target"], pt[3]["target"] = pt[3]["target"], pt[2]["target"]
    run("reorder: swap the target names of two family-blocked records", out2=o)
    d2 = {k: dict(v) for k, v in data.items()}
    yy = d2["RTR-6"]["y"].copy()
    lab = np.flatnonzero(~np.isnan(yy))
    yy[lab] = np.roll(yy[lab], 1)
    d2["RTR-6"]["y"] = yy
    run("reorder: RTR-6 human labels shifted by one labeled row against their scores", data2=d2)
    o = copy.deepcopy(out)
    o["family_blocked.json"]["family_blocked"]["per_target"][5]["strat"]["estimate"] += 1e-4
    run("score change: one family-blocked stratified estimate +0.0001", out2=o)
    d2 = {k: dict(v) for k, v in data.items()}
    ff = d2["LLM-as-retriever"]["f"].copy()
    i = int(np.flatnonzero(~np.isnan(d2["LLM-as-retriever"]["y"]))[3])
    ff[i] = min(1.0, ff[i] + 0.3)
    d2["LLM-as-retriever"]["f"] = ff
    run("score change: one LLM-as-retriever nli_score +0.3 in the data", data2=d2)
    o = copy.deepcopy(out)
    o["question_split.json"]["family_blocked"]["per_target_coverage"]["RTR-4"] = 0.9
    run("score change: question-split RTR-4 coverage 0.996 to 0.9", out2=o)
    if out.get("cluster_bootstrap.json") is not None:
        o = copy.deepcopy(out)
        o["cluster_bootstrap.json"]["family_blocked"]["ratio17_percentile95"]["hi"] += 0.1
        run("score change: bootstrap upper bound of the family-blocked RMS ratio +0.1", out2=o)
    if out.get("stratppi_audit.json") is not None:
        o = copy.deepcopy(out)
        o["stratppi_audit.json"]["new_draws"]["Post-3"]["v2_indep"]["covered"] -= 600
        run("score change: Post-3 V2 covered count -600 (second implementation)", out2=o)
        o = copy.deepcopy(out)
        o["stratppi_audit.json"]["verdict"]["code"] = "estimator_failure_on_this_system"
        run("label flip: audit verdict code replaced", out2=o)
    o = copy.deepcopy(out)
    rec = next(r for r in o["family_blocked.json"]["family_blocked"]["per_target"] if r["target"] == "Post-3")
    rec["sources"] = sorted(rec["sources"] + ["Post-1"])
    run("membership change: a Post source added to the Post-3 family-blocked source list", out2=o)
    o = copy.deepcopy(out)
    o["family_blocked.json"]["family_blocked"]["per_target"] = o["family_blocked.json"]["family_blocked"]["per_target"][:-1]
    run("membership change: one target dropped from the family-blocked records", out2=o)
    d2 = {k: dict(v) for k, v in data.items()}
    yy = d2["Post-8"]["y"].copy()
    j = int(np.flatnonzero(~np.isnan(yy))[0])
    yy[j] = 1.0 - yy[j]
    d2["Post-8"]["y"] = yy
    run("label flip: one Post-8 human label flipped in the data", data2=d2)
    o = copy.deepcopy(out)
    r1 = o["family_blocked.json"]["family_blocked"]["per_target"][1]["strat"]["between_t"]
    r1["covers"] = not r1["covers"]
    run("label flip: covers flag of Post+auto_ais_reranking family-blocked interval", out2=o)
    o = copy.deepcopy(out)
    o["family_blocked.json"]["family_blocked"]["evaluation_17"]["strat_covered"] = 17
    run("count change: family-blocked count 16 to 17", out2=o)
    return tests


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ratings")
    ap.add_argument("run_dir")
    ap.add_argument("dest")
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--splits", type=int, default=250)
    ap.add_argument("--draws", type=int, default=5000)
    a = ap.parse_args()
    if os.path.exists(a.dest):
        raise SystemExit(f"{a.dest} exists; validation records are never overwritten")
    raw = open(a.ratings, "rb").read()
    raw_sha = sha(raw)
    data = load_ratings(raw)
    fr = Frame(data)
    det = deterministic(fr, raw_sha)
    out, receipt = load_outputs(a.run_dir)
    ctx = {"frame": fr, "det": det,
           "qs": question_split_mc(fr, det["plans"], det["tabs"], a.splits, 11),
           "boot": cluster_boot_mc(fr, {r: det["plans"][r] for r in BOOT_RULES}, a.boot, 12),
           "audit": audit_mc(fr, a.draws, 13)}
    checks = validate(ctx, out, det)
    checks += seal_checks("freeze.json") + seal_checks("amendment-2-freeze.json")
    tests = corrupt_tests(ctx, out, data, raw_sha)
    rel = lambda p: os.path.relpath(os.path.abspath(p), PKG)
    names = [n for n in ("exactness.json", "family_blocked.json", "question_split.json", "stratppi_audit.json",
                         "cluster_bootstrap.json", "summary.json") if out[n] is not None]
    fbv = {r: summarize(det["full"][r], set(fr.evaluation)) for r in RULES}
    record = {
        "validator": "validate/validate_amendment2.py",
        "validator_version": 2,
        "validator_sha256": sha(os.path.abspath(__file__)),
        "changes_from_version_1": [
            "version 1 (validate/superseded/validate_amendment2.v1.py) wrote amendment-2-validation.json and "
            "amendment-2-rerun1-validation.json, which failed 2 checks through two validator defects:",
            "pool dependence: version 1 looked up the wrong summary.json block (evaluation_17 instead of non_reranked_15); "
            "version 2 reads both blocks by their exact keys",
            "bootstrap mean counts: version 1's tolerance was 0 when this validator's own resamples never moved the count; "
            "version 2 floors the variance at 0.25 / n, the rule already used for per-target split coverage",
            "corruption tests: a corruption now counts as rejected only through a check that passes on the clean outputs",
        ],
        "run_dir": rel(a.run_dir),
        "inputs": {**{rel(os.path.join(a.run_dir, n)): sha(os.path.join(a.run_dir, n)) for n in names},
                   **({rel(receipt): sha(receipt)} if os.path.exists(receipt) else {}),
                   "ratings.csv (cache/datasets/attributed-qa)": raw_sha},
        "missing_outputs": [n for n in ("stratppi_audit.json", "cluster_bootstrap.json", "summary.json") if out[n] is None],
        "definitions_used": [
            "families: Post = Post-1 to Post-8 and Post+auto_ais_reranking; RTR = the eight random-label RTR systems and "
            "RTR+auto_ais_reranking; LLM-as-retriever alone (AMENDMENT-2.md A2)",
            "family-blocked: sources outside the target's family; calibration on the 18 non-target systems, each estimated from "
            "systems outside its own family with the target excluded; half-width t(0.975, df = number of calibration systems) x RMS",
            "stratified estimate, bins, w_tk and Delta_k as in PROTOCOL.md Methods (equal-frequency K = 5 bins on the system's "
            "3,610 scores, numpy linear quantiles, searchsorted side=right; mean f over the labeled rows)",
            "question split: this validator's own halves (numpy default_rng seed 11); corrections from half A, the target's and "
            "calibration systems' shares, score means and truths from half B, then reversed; bins on all 3,610 scores",
            "cluster bootstrap: this validator's own resamples (seed 12); labeled and unlabeled question IDs resampled separately "
            "with replacement, jointly for the 19 systems; bins rebuilt on each resample; percentile 2.5 and 97.5",
            "third StratPPI: per-stratum PPI++ with lambda_k = cov(Y, f) / ((1 + n_k / N_k) var(f over the stratum)), no clipping; "
            "weights from the population; V1 population = 3,610 rows with truth the 1,000-label mean; V2 population = the "
            "1,000 labeled rows; bins are quantiles of the population's scores; own draws (seed 13)",
            "tolerances fixed before comparing: deterministic values 1e-9; Monte Carlo means 4 standard errors; medians 4 x 1.2533 "
            "standard errors; bootstrap count bounds 1; other bootstrap bounds max(0.01, 15% of the interval); third-implementation "
            "coverage 4 standard errors plus 0.02 against either run implementation, and the same below-nominal flag",
        ],
        "passed": all(c["ok"] for c in checks) and all(t["rejected"] for t in tests),
        "checks": checks,
        "corruption_tests": tests,
        "recomputed": {
            "family_blocked_count17": fbv["family_blocked"]["strat_covered"],
            "family_blocked_mean_width17": fbv["family_blocked"]["strat_mean_width"],
            "family_blocked_rms_ratio17": fbv["family_blocked"]["rms_ratio"],
            "family_blocked_no_reranked_count17": fbv["family_blocked_no_reranked"]["strat_covered"],
            "primary_count17": fbv["primary"]["strat_covered"],
            "question_split_family_blocked_mean_count17": float(np.mean([r["count17"] for r in ctx["qs"]["family_blocked"]])),
            "bootstrap_count17_percentile95": {r: pct([x["count17"] for x in ctx["boot"][r]]) for r in BOOT_RULES},
            "bootstrap_ratio17_percentile95": {r: pct([x["ratio17"] for x in ctx["boot"][r]]) for r in BOOT_RULES},
            "audit_third_implementation": ctx["audit"],
            "post3_gap_z": det["selection"]["Post-3"]["gap_z_under_random_labeling"],
            "audit_verdict_rule": verdict_rule(out["stratppi_audit.json"]) if out["stratppi_audit.json"] else None,
        },
        "monte_carlo": {"question_splits": a.splits, "evaluations": 2 * a.splits, "bootstrap_resamples": a.boot,
                        "audit_draws_per_system_and_design": a.draws, "seeds": {"splits": 11, "bootstrap": 12, "audit": 13}},
        "not_validated": [
            "the run's own question halves, bootstrap resamples and audit draws (not recorded in the outputs); they are checked "
            "through this validator's own Monte Carlo against the run's summaries",
            "the run's second StratPPI implementation itself; the third implementation here is compared with its coverage only",
            "the V1-prop arm (proportional allocation draws) beyond its count and bound identities",
        ],
    }
    with open(a.dest, "x") as fh:
        json.dump(record, fh, indent=1)
    print(json.dumps({"passed": record["passed"], "failed": [c for c in checks if not c["ok"]],
                      "corruptions_rejected": sum(t["rejected"] for t in tests), "of": len(tests),
                      "recomputed": {k: v for k, v in record["recomputed"].items() if k != "audit_third_implementation"},
                      "third": ctx["audit"]}, indent=1, default=str))


if __name__ == "__main__":
    main()
