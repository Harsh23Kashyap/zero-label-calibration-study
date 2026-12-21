"""Independent validator for the AMENDMENT-3 run (nested audit, factor ladder, question-level bootstrap, check-then-act).

Written from AMENDMENT-3.md, PROTOCOL.md and the StratPPI paper (section 4). It imports nothing from src/ or scripts/;
ratings.csv loading comes from validate/validate_extension.py. The generator seeds and the four conventions
(edges, weights, clip, merge) are the ones AMENDMENT-3.md and the run's output names state.
- Hashes and seals: ratings.csv, the receipt's input hash, the four seals.
- N1 nested audit: every subset's truth and score-gap z replayed exactly (19 systems x 200 subsets x 2 configs);
  every pooled, per-system, z-bin and Post-3 number recomputed from the raw per-subset values; the verdicts from
  the AMENDMENT-3 decision rule; and this validator's own three StratPPI conventions on the first --subsets subsets
  of each config (all 50 draws), compared per subset exactly. GLIDE itself scores a sample of those draws.
- N2 ladder: Post-3 replayed in full under V1 and V2 for all 8 settings with this validator's StratPPI (coverage,
  width, gap, toggles, discordant draws, attribution); the first convention's V1 coverage on all 17 targets against
  the sealed control; the cross-target counts recomputed from factor_ladder.json.
- N3 bootstrap: the unresampled K = 10 and labels-equivalent values recomputed against the sealed run (1e-9), and
  this validator's own question-level resamples (seed 14) compared with the run's percentile bounds by tolerance.
- N4 check-then-act: the Monte Carlo interval recomputed from the sealed per-target coverages.
Then plants corruptions (reorder, score change, membership change, label flip, count change, verdict change) and
requires each to fail a check that passes on the clean outputs.

Usage: <venv python> validate/validate_amendment3.py <ratings.csv> <run_dir> <out.json> [--subsets 40] [--boot 1000]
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
from validate_extension import RATINGS_SHA, load_ratings, sha  # noqa: E402

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.abspath(os.path.join(PKG, "..", "..", "toolkit")))
from prt import integrity  # noqa: E402

R = os.path.join(PKG, "results")
SEALED = os.path.join(R, "extension-run1")
NONRANDOM = ("RTR-1", "RTR-3", "RTR-5", "RTR-7")
DEV = ("RTR-10", "Post-6")
RERANKED = ("Post+auto_ais_reranking", "RTR+auto_ais_reranking")
CONFIGS = {"matched_fractions": (277, 83), "n300": (700, 300)}
IMPLS = ("first", "second", "reference_glide")
Z975 = 1.959963984540054
TOL = 1e-9
SEALS = ("results/freeze.json", "results/amendment-1-freeze.json", "results/amendment-2-freeze.json",
         "results/amendment-3-freeze.json")
FIRST = "edges=pool,weights=pool,clip=on"
SECOND = "edges=population,weights=population,clip=off"
_D = {}


# ---- this validator's StratPPI (paper section 4: per-stratum PPI++ mean, power-tuned lambda, weighted sum)

def strat_ppi(y, fl, fu, K=5, edges="pool", weights="pool", clip=True, merge="misc", skip_sparse=False):
    """Return (lo, hi, merged). edges: quantiles of the pool's scores or of labeled plus pool; weights: pool shares
    N_k / N or population shares (n_k + N_k) / (n + N); clip: lambda in [0, 1]; merge: sparse strata (under 2
    labeled or 2 pool rows) form one extra stratum ("misc") or join the nearest kept one ("nearest");
    skip_sparse: return NaN instead of merging (GLIDE has no merge rule)."""
    src = fu if edges == "pool" else np.concatenate([fl, fu])
    e = np.unique(np.quantile(src, np.linspace(0, 1, K + 1)[1:-1]))
    bl, bu = np.searchsorted(e, fl, side="right"), np.searchsorted(e, fu, side="right")
    nb = len(e) + 1
    cl, cu = np.bincount(bl, minlength=nb), np.bincount(bu, minlength=nb)
    keep = [k for k in range(nb) if cl[k] >= 2 and cu[k] >= 2]
    merged = nb - len(keep)
    if merged and skip_sparse:
        return math.nan, math.nan, merged
    if merge == "misc":
        mp = np.array([keep.index(k) if k in keep else len(keep) for k in range(nb)])
    else:
        mp = np.array([min(keep, key=lambda j: (abs(j - k), -j)) for k in range(nb)])
    gl, gu = mp[bl], mp[bu]
    n, N = len(fl), len(fu)
    est = var = 0.0
    for k in np.unique(np.concatenate([gl, gu])):
        yk, fk, uk = y[gl == k], fl[gl == k], fu[gu == k]
        nk, Nk = len(yk), len(uk)
        w = Nk / N if weights == "pool" else (nk + Nk) / (n + N)
        vf = np.concatenate([fk, uk]).var(ddof=1)
        lam = float(np.cov(yk, fk, ddof=1)[0, 1] / ((1 + nk / Nk) * vf)) if vf > 0 else 0.0
        if clip:
            lam = min(1.0, max(0.0, lam))
        rk = yk - lam * fk
        est += w * (lam * uk.mean() + rk.mean())
        var += w * w * (lam * lam * (uk.var(ddof=1) / Nk if Nk > 1 else 0.0) + (rk.var(ddof=1) / nk if nk > 1 else 0.0))
    h = Z975 * math.sqrt(var)
    return est - h, est + h, merged


IMPL_CONV = {"first": dict(edges="pool", weights="pool", clip=True, merge="misc"),
             "second": dict(edges="population", weights="population", clip=False, merge="nearest"),
             "reference_glide": dict(edges="population", weights="population", clip=False, merge="nearest", skip_sparse=True)}


def ladder_settings():
    out = {}
    for e in ("pool", "population"):
        for w in ("pool", "population"):
            for c in ("on", "off"):
                out[f"edges={e},weights={w},clip={c}"] = dict(edges=e, weights=w, clip=c == "on",
                                                              merge="misc" if e == "pool" else "nearest")
    return out


# ---- data: each system's rows sorted by question text (stable), the row order the sealed generator calls index

def load_sorted(raw):
    data = load_ratings(raw)
    for d in data.values():
        o = sorted(range(len(d["q"])), key=lambda i: d["q"][i])
        d["q"], d["a"] = [d["q"][i] for i in o], [d["a"][i] for i in o]
        d["f"], d["y"] = d["f"][o], d["y"][o]
    return data


# ---- workers

def _init(ratings):
    with open(ratings, "rb") as fh:
        _D["data"] = load_sorted(fh.read())


def nested_worker(args):
    t, cfg, S = args
    d = _D["data"][t]
    y, f = d["y"], d["f"]
    L = np.flatnonzero(~np.isnan(y))
    a_size, n = CONFIGS[cfg]
    tp = float(y[L].mean())
    out, merges = [], 0
    for s in range(S):
        rng = np.random.default_rng([2026, 12, 11, a_size, s])
        A = rng.choice(L, a_size, replace=False)
        ta = float(y[A].mean())
        ca, cp, wd = np.zeros(3), np.zeros(3), np.zeros(3)
        for _ in range(50):
            pick = rng.choice(A, n, replace=False)
            rest = np.setdiff1d(L, pick, assume_unique=True)
            for i, impl in enumerate(IMPLS):
                lo, hi, m = strat_ppi(y[pick], f[pick], f[rest], **IMPL_CONV[impl])
                merges += int(m > 0 and i == 0)
                ca[i] += lo <= ta <= hi
                cp[i] += lo <= tp <= hi
                wd[i] += hi - lo
        out.append({"cov_subset": (ca / 50).tolist(), "cov_population": (cp / 50).tolist(), "mean_width": (wd / 50).tolist()})
    return t, cfg, out, merges


def ladder_worker(args):
    t, full = args
    d = _D["data"][t]
    y, f = d["y"], d["f"]
    lab = ~np.isnan(y)
    L = np.flatnonzero(lab)
    theta = float(y[L].mean())
    sets = ladder_settings() if full else {FIRST: ladder_settings()[FIRST]}
    cov = {v: {k: [] for k in sets} for v in ("V1", "V2")}
    wid = {v: {k: [] for k in sets} for v in ("V1", "V2")}
    for seed in range(5):
        rng = np.random.default_rng([seed, 300, sum(map(ord, t))])
        for _ in range(1000):
            pick = rng.choice(L, 300, replace=False)
            unl = np.ones(len(f), bool)
            unl[pick] = False
            for v, pm in (("V1", unl), ("V2", unl & lab)) if full else (("V1", unl),):
                for k, c in sets.items():
                    lo, hi, _ = strat_ppi(y[pick], f[pick], f[pm], **c)
                    cov[v][k].append(lo <= theta <= hi)
                    wid[v][k].append(hi - lo)
    return t, theta, {v: {k: np.array(x) for k, x in cv.items() if x} for v, cv in cov.items()}, \
        {v: {k: float(np.mean(x)) for k, x in wv.items() if x} for v, wv in wid.items()}


# ---- question-level frame for the zero-label transfer (PROTOCOL.md Methods), K as a parameter

class Frame:
    def __init__(self, data):
        self.pool = sorted(s for s in data if s not in NONRANDOM)
        self.evaluation = [s for s in self.pool if s not in DEV]
        order = sorted(data[self.pool[0]]["q"])
        F, Y = [], []
        for s in self.pool:
            pos = {q: i for i, q in enumerate(data[s]["q"])}
            idx = np.array([pos[q] for q in order])
            F.append(data[s]["f"][idx])
            Y.append(data[s]["y"][idx])
        self.f, self.y = np.array(F), np.array(Y)
        lab = ~np.isnan(self.y)
        self.L, self.U = np.flatnonzero(lab[0]), np.flatnonzero(~lab[0])
        self.ix = {s: i for i, s in enumerate(self.pool)}

    def run(self, K, iL, iU):
        S = len(self.pool)
        f_all = self.f[:, np.concatenate([iL, iU])]
        fl, yl = self.f[:, iL], self.y[:, iL]
        edges = np.array([np.quantile(f_all[x], np.linspace(0, 1, K + 1)[1:-1]) for x in range(S)])
        num, den, wt = np.zeros((S, S, K)), np.zeros((S, S, K)), np.zeros((S, K))
        r = yl - fl
        for x in range(S):
            for s in range(S):
                b = np.searchsorted(edges[x], fl[s], side="right")
                num[x, s] = np.bincount(b, weights=r[s], minlength=K)
                den[x, s] = np.bincount(b, minlength=K)
            wt[x] = den[x, x] / fl.shape[1]
        mf, truth = fl.mean(1), yl.mean(1)

        def est(x, srcs):
            m = np.zeros(S)
            m[[self.ix[s] for s in srcs]] = 1
            nk, dk = m @ num[x], m @ den[x]
            delta = np.where(dk > 0, nk / np.where(dk > 0, dk, 1), 0.0)
            return mf[x] + float(wt[x] @ delta), mf[x] + nk.sum() / dk.sum()

        rows = {}
        for t in self.pool:
            src = [s for s in self.pool if s != t]
            x = self.ix[t]
            e = est(x, src)
            errs = np.array([[a - truth[self.ix[u]] for a in est(self.ix[u], [s for s in src if s != u])] for u in src])
            rms_s = float(np.sqrt(np.mean(errs[:, 0] ** 2)))
            h = stats.t.ppf(0.975, len(src)) * rms_s
            rows[t] = {"estimate": e[0], "width": 2 * h, "covers": bool(e[0] - h <= truth[x] <= e[0] + h),
                       "err_s": e[0] - truth[x], "err_u": e[1] - truth[x]}
        return rows


def boot_numbers(rows10, rows5, evaluation, w300):
    e17 = list(evaluation)
    e15 = [t for t in evaluation if t not in RERANKED]

    def ratio(ts):
        return float(np.sqrt(np.mean([rows10[t]["err_s"] ** 2 for t in ts])) / np.sqrt(np.mean([rows10[t]["err_u"] ** 2 for t in ts])))

    neq = [300 * (w300[t] / rows5[t]["width"]) ** 2 for t in e17]
    return (sum(rows10[t]["covers"] for t in e17), sum(rows10[t]["covers"] for t in e15), ratio(e17), ratio(e15),
            float(np.mean([rows10[t]["width"] for t in e17])), float(np.median(neq)), float(np.mean(neq)))


def boot_worker(args):
    lo, hi, w300 = args
    fr = _D.setdefault("frame", Frame(_D["data"]))
    out = []
    for b in range(lo, hi):
        rng = np.random.default_rng([14, b])
        iL = fr.L[rng.integers(0, len(fr.L), len(fr.L))]
        iU = fr.U[rng.integers(0, len(fr.U), len(fr.U))]
        out.append(boot_numbers(fr.run(10, iL, iU), fr.run(5, iL, iU), fr.evaluation, w300))
    return out


# ---- checks on the outputs (cheap; reused by every corruption test)

def check(checks, name, ok, detail=""):
    checks.append({"name": name, "ok": bool(ok), "detail": str(detail)[:600]})


def mean_ci(x):
    x = np.asarray(x, float)
    m, h = float(x.mean()), Z975 * float(x.std(ddof=1)) / math.sqrt(len(x))
    return {"mean": m, "lo": m - h, "hi": m + h, "clusters": len(x)}


def close(a, b, tol=TOL):
    return all(abs(a[k] - b[k]) <= tol for k in ("mean", "lo", "hi")) and a["clusters"] == b["clusters"]


def verdict(pooled):
    d, p = pooled["paired_diff_subset_minus_population"], pooled["cov_population_truth"]
    if p["hi"] < 0.95:
        return "shortfall_with_matched_truth"
    if d["hi"] < 0:
        return "truth_mismatch_lowers_coverage"
    if d["lo"] <= 0 <= d["hi"]:
        return "no_resolvable_truth_effect"
    return "other"


def validate(ctx, out, data, mc):
    checks = []
    S = 200
    raw_sha = ctx["ratings_sha"]
    check(checks, "ratings.csv sha256 equals the environment/README value", raw_sha == RATINGS_SHA, raw_sha)
    check(checks, "receipt input sha256 equals ratings.csv", ctx["receipt_sha"] == raw_sha, ctx["receipt_sha"])
    check(checks, "receipt return code 0", ctx["receipt_rc"] == 0, ctx["receipt_rc"])
    check(checks, "all four seals pass", not any(ctx["seals"].values()), ctx["seals"])
    check(checks, "the amendment-3 seal covers AMENDMENT-3.md, scripts/amendment3.py and environment/uv.lock",
          all(k in ctx["seal3_files"] for k in ("AMENDMENT-3.md", "scripts/amendment3.py", "environment/uv.lock")))

    # data identities and cohorts
    pool = sorted(s for s in data if s not in NONRANDOM)
    evaluation = [s for s in pool if s not in DEV]
    nlab = {s: int((~np.isnan(data[s]["y"])).sum()) for s in pool}
    check(checks, "19 randomly labeled systems with 1,000 labels each", len(pool) == 19 and all(v == 1000 for v in nlab.values()), nlab)
    sm, nest, lad, bt = out["summary.json"], out["nested_audit.json"], out["factor_ladder.json"], out["bootstrap_recompute.json"]
    check(checks, "summary pool is the 19 systems", sorted(sm["pool"]) == pool, sm["pool"])
    check(checks, "evaluation cohort is the pool minus RTR-10 and Post-6 (17)", sorted(sm["evaluation_cohort"]) == sorted(evaluation))
    check(checks, "200 subsets, 50 draws, 10,000 resamples", sm["subsets"] == 200 and sm["draws"] == 50 and sm["boot"] == 10000)

    # N1: structure, replayed subset truths and z, pooled numbers
    raw = nest.get("raw", {})
    keys = sorted(f"{c}/{t}" for c in CONFIGS for t in pool)
    check(checks, "nested raw has every config x system (38 blocks), 200 subsets each",
          sorted(raw) == keys and all(len(raw[k]["subsets"]) == S for k in raw), sorted(raw)[:3])
    bad = []
    for c, (a_size, n) in CONFIGS.items():
        blk = nest.get(c, {})
        if (blk.get("population_rows"), blk.get("subset_rows"), blk.get("n_labels"), blk.get("subsets")) != (1000, a_size, n, S):
            bad.append(f"{c}: sizes")
        for t in pool:
            k = f"{c}/{t}"
            if k not in raw:
                continue
            y, f = data[t]["y"], data[t]["f"]
            L = np.flatnonzero(~np.isnan(y))
            if abs(raw[k]["theta_population"] - float(y[L].mean())) > TOL:
                bad.append(f"{k}: theta_population")
            se_f = f[L].std(ddof=1) * math.sqrt(1 / a_size - 1 / len(L))
            for s in range(min(S, len(raw[k]["subsets"]))):
                A = np.random.default_rng([2026, 12, 11, a_size, s]).choice(L, a_size, replace=False)
                rec = raw[k]["subsets"][s]
                if abs(rec["theta_subset"] - float(y[A].mean())) > TOL or abs(rec["gap_z"] - float((f[L].mean() - f[A].mean()) / se_f)) > 1e-9:
                    bad.append(f"{k} subset {s}")
                    break
    check(checks, "N1: sizes, population truths, every subset truth and score-gap z replayed exactly", not bad, bad[:6])

    bad, vbad = [], []
    for c in CONFIGS:
        for i, impl in enumerate(IMPLS):
            try:
                cs = np.array([[raw[f"{c}/{t}"]["subsets"][s]["cov_subset"][i] for t in pool] for s in range(S)])
                cp = np.array([[raw[f"{c}/{t}"]["subsets"][s]["cov_population"][i] for t in pool] for s in range(S)])
                w = np.array([[raw[f"{c}/{t}"]["subsets"][s]["mean_width"][i] for t in pool] for s in range(S)])
                zall = np.array([[raw[f"{c}/{t}"]["subsets"][s]["gap_z"] for t in pool] for s in range(S)])
            except (KeyError, IndexError) as ex:
                bad.append(f"{c}/{impl}: raw incomplete {ex}")
                continue
            got = nest[c]["implementations"][impl]
            pl = {"cov_subset_truth": mean_ci(cs.mean(1)), "cov_population_truth": mean_ci(cp.mean(1)),
                  "paired_diff_subset_minus_population": mean_ci((cs - cp).mean(1))}
            for k2, v in pl.items():
                if not close(v, got["pooled_19"][k2]):
                    bad.append(f"{c}/{impl}: pooled {k2}")
            if abs(float(w.mean()) - got["pooled_19"]["mean_width"]) > TOL:
                bad.append(f"{c}/{impl}: pooled width")
            for j, t in enumerate(pool):
                ps = got["per_system"].get(t)
                if ps is None or not (close(mean_ci(cs[:, j]), ps["cov_subset_truth"]) and close(mean_ci(cp[:, j]), ps["cov_population_truth"])
                                      and close(mean_ci(cs[:, j] - cp[:, j]), ps["paired_diff"])):
                    bad.append(f"{c}/{impl}/{t}: per-system")
            edges = (-np.inf, -1.96, -1.0, 1.0, 1.96, np.inf)
            for lo, hi in zip(edges[:-1], edges[1:]):
                m = (zall > lo) & (zall <= hi)
                gb = got["by_gap_z_all_systems"].get(f"({lo}, {hi}]", {})
                if gb.get("system_subset_pairs") != int(m.sum()) or (m.any() and (abs(gb["cov_subset_truth"] - float(cs[m].mean())) > TOL
                                                                                    or abs(gb["cov_population_truth"] - float(cp[m].mean())) > TOL)):
                    bad.append(f"{c}/{impl}: z bin ({lo}, {hi}]")
            k3 = pool.index("Post-3")
            le = zall[:, k3] <= -1.38
            p3 = got["post3_by_gap_z"]
            if p3["subsets_with_z_le_-1.38"] != int(le.sum()) or abs(p3["cov_subset_truth_z_le_-1.38"] - float(cs[le, k3].mean())) > TOL \
                    or abs(p3["cov_subset_truth_z_gt_-1.38"] - float(cs[~le, k3].mean())) > TOL:
                bad.append(f"{c}/{impl}: Post-3 z split")
            if got["verdict"] != verdict(got["pooled_19"]) or got["verdict"] != verdict(pl):
                vbad.append(f"{c}/{impl}: {got['verdict']} vs {verdict(pl)}")
            if sm["nested_verdict"][c][impl] != got["verdict"]:
                vbad.append(f"{c}/{impl}: summary verdict")
    check(checks, "N1: pooled, per-system, z-bin and Post-3 numbers recomputed from the raw per-subset values", not bad, bad[:6])
    check(checks, "N1: verdicts follow the AMENDMENT-3 decision rule (and summary repeats them)", not vbad, vbad)
    check(checks, "N1: headline verdicts are shortfall_with_matched_truth (matched fractions) and "
          "truth_mismatch_lowers_coverage (n300) for all three implementations",
          all(sm["nested_verdict"]["matched_fractions"][i] == "shortfall_with_matched_truth" and
              sm["nested_verdict"]["n300"][i] == "truth_mismatch_lowers_coverage" for i in IMPLS), sm["nested_verdict"])
    check(checks, "N1: GLIDE skipped no sparse draw; GLIDE equals the second implementation within 1e-12",
          all(nest[c]["glide_skipped_sparse"] == 0 and nest[c]["max_abs_diff_second_vs_glide"] < 1e-12 for c in CONFIGS) and
          sum(raw[k]["glide_skipped_sparse"] for k in raw) == 0)

    if mc is not None:
        bad = []
        for (t, c), recs in mc["nested"].items():
            if f"{c}/{t}" not in raw:
                bad.append(f"{c}/{t}: missing")
                continue
            for s, r in enumerate(recs):
                g = raw[f"{c}/{t}"]["subsets"][s]
                if any(abs(r[k][i] - g[k][i]) > (1e-12 if k != "mean_width" else 1e-10) for k in ("cov_subset", "cov_population", "mean_width") for i in range(3)):
                    bad.append(f"{c}/{t} subset {s}: {r} vs {g}")
        check(checks, f"N1: this validator's own three conventions on subsets 0 to {mc['subsets'] - 1} of both configs "
              f"(19 systems x 50 draws) give the same per-subset coverage and width", not bad, bad[:4])
        check(checks, "N1: GLIDE itself equals this validator's reference convention on the sampled draws (1e-12)",
              mc["glide_maxdiff"] is not None and mc["glide_maxdiff"] < 1e-12, mc["glide_maxdiff"])

    # N2: ladder
    targets = lad.get("targets", {})
    check(checks, "N2: ladder covers the 17 evaluation targets, 5,000 trials each, no merge",
          sorted(targets) == sorted(evaluation) and all(v["trials"] == 5000 and v["draws_with_a_merge"] == {"V1": 0, "V2": 0} for v in targets.values()))
    check(checks, "N2: run's own exactness flags and corner differences under 1e-12",
          lad.get("corners_exact") is True and lad.get("replay_matches_sealed_coverage") is True and
          all(max(v[d]["exactness"]["first_corner_vs_first_impl"], v[d]["exactness"]["second_corner_vs_second_impl"],
                  v[d]["exactness"]["glide_population_vs_second_corner"]) < 1e-12 for v in targets.values() for d in ("V1", "V2")))
    bad = []
    for t, v in targets.items():
        if abs(v["theta"] - float(np.nanmean(data[t]["y"]))) > TOL:
            bad.append(f"{t}: theta")
        for d in ("V1", "V2"):
            b = v[d]
            cv = b["coverage"]
            if abs(cv[FIRST] - cv["first_impl"]) > TOL or abs(cv[SECOND] - cv["second_impl"]) > TOL:
                bad.append(f"{t}/{d}: corners vs implementations")
            gap = cv[SECOND] - cv[FIRST]
            if abs(b["gap_second_minus_first"] - gap) > TOL:
                bad.append(f"{t}/{d}: gap")
            for fac, alt in (("edges", "edges=population,weights=pool,clip=on"), ("weights", "edges=pool,weights=population,clip=on"),
                             ("clip", "edges=pool,weights=pool,clip=off")):
                tg = b["single_toggles_from_first"][fac]
                if tg["setting"] != alt or abs(tg["delta"] - (cv[alt] - cv[FIRST])) > TOL:
                    bad.append(f"{t}/{d}: toggle {fac}")
                if gap != 0 and abs(tg["share_of_gap"] - (cv[alt] - cv[FIRST]) / gap) > 1e-6:
                    bad.append(f"{t}/{d}: share {fac}")
                pos = {"edges": 0, "weights": 1, "clip": 2}[fac]
                on = [cv[k] for k in cv if "=" in k and k.split(",")[pos].split("=")[1] in ("population", "off")]
                off = [cv[k] for k in cv if "=" in k and k.split(",")[pos].split("=")[1] in ("pool", "on")]
                if len(on) != 4 or len(off) != 4 or abs(b["main_effects"][fac] - (np.mean(on) - np.mean(off))) > TOL:
                    bad.append(f"{t}/{d}: main effect {fac}")
            tog = b["single_toggles_from_first"]
            best = max(tog, key=lambda q: abs(tog[q]["delta"]))
            ga = b["gap_attribution"]
            if ga["largest_single_toggle"] != best or ga["isolated"] != bool(tog[best]["share_of_gap"] is not None and tog[best]["share_of_gap"] >= 0.75):
                bad.append(f"{t}/{d}: attribution")
            if d == "V1" and abs(cv["first_impl"] - ctx["sealed_lab"]["control"][t]["300"]["coverage"]) > 1e-12:
                bad.append(f"{t}: first_impl V1 vs sealed control")
    check(checks, "N2: truths, corners, gaps, toggles, shares, main effects, attribution and the sealed replay recomputed", not bad, bad[:6])
    v2w = sum(targets[t]["V2"]["gap_attribution"]["largest_single_toggle"] == "weights" for t in targets)
    v1c = {f: sum(targets[t]["V1"]["gap_attribution"]["largest_single_toggle"] == f for t in targets) for f in ("edges", "weights", "clip")}
    v1gap = float(np.mean([targets[t]["V1"]["gap_second_minus_first"] for t in targets])) if targets else math.nan
    check(checks, "N2: cross-target counts as reported (V2 weights largest on 17 of 17; V1 weights 8, clip 8, edges 1; V1 mean gap 0.0015)",
          v2w == 17 and v1c == {"edges": 1, "weights": 8, "clip": 8} and round(v1gap, 4) == 0.0015, f"{v2w} {v1c} {v1gap}")
    check(checks, "N2: summary ladder_post3 repeats factor_ladder Post-3", sm["ladder_post3"] == targets.get("Post-3"))
    if mc is not None:
        lp, bad = mc["ladder"], []
        p3 = targets["Post-3"]
        for d in ("V1", "V2"):
            for k, a in lp["Post-3"]["cov"][d].items():
                if abs(float(a.mean()) - p3[d]["coverage"][k]) > 1e-12 or abs(lp["Post-3"]["wid"][d][k] - p3[d]["mean_width"][k]) > 1e-10:
                    bad.append(f"Post-3/{d}/{k}: {a.mean()} vs {p3[d]['coverage'][k]}")
            c1 = lp["Post-3"]["cov"][d]
            if int((c1[FIRST] != c1[SECOND]).sum()) != p3[d]["discordant_first_vs_second"]:
                bad.append(f"Post-3/{d}: discordant first vs second")
            for fac, tg in p3[d]["single_toggles_from_first"].items():
                if int((c1[tg["setting"]] != c1[FIRST]).sum()) != tg["discordant_draws"]:
                    bad.append(f"Post-3/{d}: discordant {fac}")
        check(checks, "N2: Post-3 replayed with this validator's StratPPI: all 8 settings x V1, V2 coverage, width and discordant draws exact",
              not bad, bad[:6])
        bad = [t for t in evaluation if abs(float(lp[t]["cov"]["V1"][FIRST].mean()) - ctx["sealed_lab"]["control"][t]["300"]["coverage"]) > 1e-12]
        check(checks, "N2: this validator's first convention on the replayed draws equals the sealed control coverage on 17 of 17", not bad, bad)
        p = p3["V1"]
        check(checks, "N2: Post-3 V1 headline (first 0.8852, second 0.9036, weights +0.0200, clip -0.0002, edges +0.0060, 160 discordant)",
              round(p["coverage"]["first_impl"], 4) == 0.8852 and round(p["coverage"]["second_impl"], 4) == 0.9036 and
              round(p["single_toggles_from_first"]["weights"]["delta"], 4) == 0.02 and round(p["single_toggles_from_first"]["clip"]["delta"], 4) == -0.0002
              and round(p["single_toggles_from_first"]["edges"]["delta"], 4) == 0.006 and p["discordant_first_vs_second"] == 160)

    # N3: bootstrap
    cb = bt["cluster_bootstrap"]
    check(checks, "N3: B = 10,000; sealed K = 10 count 16 equals extension-run1",
          cb["B"] == 10000 and cb["k10_primary"]["sealed_point"]["count17"] == ctx["sealed_sum"]["all_sources_K10"]["strat_between_t"]["covered"] == 16)
    neq = np.array([ctx["sealed_sum"]["labels_equivalent_stratppi"]["per_target"][t] for t in evaluation])
    le = cb["labels_equivalent"]
    check(checks, "N3: labels-equivalent median 78.0 and mean 95.7 are the median and mean of the 17 sealed values",
          abs(le["median_point"] - float(np.median(neq))) < TOL and abs(le["mean_point"] - float(neq.mean())) < TOL and
          round(le["median_point"], 1) == 78.0 and round(le["mean_point"], 1) == 95.7, f"{le['median_point']} {le['mean_point']}")
    ex = mc["unresampled"] if mc is not None else None
    if ex is not None:
        check(checks, "N3: this validator's unresampled K = 10 estimates and widths equal the sealed run (1e-9)", ex["k10"] < 1e-9, ex["k10"])
        check(checks, "N3: this validator's unresampled labels-equivalent values equal the sealed per-target values (1e-6)", ex["neq"] < 1e-6, ex["neq"])
    check(checks, "N3: exactness block passed and is repeated in summary", bt["exactness"]["passed"] is True and sm["exactness"] == bt["exactness"])
    k = cb["k10_primary"]
    order_ok = all(k[q]["lo"] <= k[q]["hi"] for q in ("count17_percentile95", "count15_percentile95", "ratio17_percentile95", "ratio15_percentile95", "width17_percentile95")) \
        and le["median_percentile95"]["lo"] <= le["median_percentile95"]["hi"] and le["mean_percentile95"]["lo"] <= le["mean_percentile95"]["hi"]
    check(checks, "N3: percentile bounds ordered; counts within 0 to 17 and 0 to 15; share in [0, 1]", order_ok and
          0 <= k["count17_percentile95"]["lo"] and k["count17_percentile95"]["hi"] <= 17 and k["count15_percentile95"]["hi"] <= 15 and 0 <= k["share_ratio17_lt1"] <= 1)
    if mc is not None:
        B = mc["boot"]
        names = ["count17_percentile95", "count15_percentile95", "ratio17_percentile95", "ratio15_percentile95", "width17_percentile95",
                 "median_percentile95", "mean_percentile95"]
        bad = []
        for j, nm in enumerate(names):
            lo, hi = np.percentile(B[:, j], (2.5, 97.5))
            got = k[nm] if j < 5 else le[nm]
            tol = 1.0 if j < 2 else max(0.01 * (1 if j < 5 else 100), 0.15 * (got["hi"] - got["lo"]))
            if abs(lo - got["lo"]) > tol or abs(hi - got["hi"]) > tol:
                bad.append(f"{nm}: own ({lo:.4f}, {hi:.4f}) vs run ({got['lo']:.4f}, {got['hi']:.4f}), tol {tol:.4f}")
        sh = float(np.mean(B[:, 2] < 1))
        if abs(sh - k["share_ratio17_lt1"]) > 0.02:
            bad.append(f"share ratio17 < 1: {sh} vs {k['share_ratio17_lt1']}")
        check(checks, f"N3: this validator's own {len(B)} question-level resamples give the run's percentile bounds within tolerance",
              not bad, bad)

    # N4
    cta, bad = bt["check_then_act_monte_carlo"], []
    for m in ("50", "100"):
        p = np.array([ctx["sealed_lab"]["check_then_act"][t][m]["coverage"] for t in evaluation])
        se = math.sqrt(float((p * (1 - p) / 5000).sum())) / len(p)
        if any(abs(cta[m][q] - v) > TOL for q, v in (("mean_coverage", p.mean()), ("monte_carlo_lo", p.mean() - Z975 * se),
                                                      ("monte_carlo_hi", p.mean() + Z975 * se))):
            bad.append(m)
    check(checks, "N4: check-then-act mean coverage and Monte Carlo interval recomputed from the sealed per-target coverages", not bad, bad)
    check(checks, "summary repeats nested pooled, Post-3, paper systems, bootstrap and check-then-act blocks unchanged",
          sm["nested_pooled"] == {c: {i: nest[c]["implementations"][i]["pooled_19"] for i in IMPLS} for c in CONFIGS} and
          sm["nested_post3"] == {c: {i: nest[c]["implementations"][i]["per_system"]["Post-3"] for i in IMPLS} for c in CONFIGS} and
          sm["nested_paper_systems"] == {c: {s: nest[c]["implementations"]["reference_glide"]["per_system"][s] for s in DEV} for c in CONFIGS} and
          sm["bootstrap"] == cb and sm["check_then_act_monte_carlo"] == cta)
    wrote = [r.get("file") for r in out["progress"] if r.get("stage") == "wrote"]
    check(checks, "progress.jsonl: exactness passed, 17 ladder and 38 nested records, files written in order",
          sum(r.get("stage") == "ladder" for r in out["progress"]) == 17 and sum(r.get("stage") == "nested" for r in out["progress"]) == 38 and
          wrote == ["factor_ladder.json", "nested_audit.json", "bootstrap_recompute.json", "summary.json"] and
          out["progress"][0].get("stage") == "exactness" and out["progress"][0].get("passed") is True, wrote)
    return checks


# ---- driver

def load_outputs(run_dir):
    out = {}
    for n in ("summary.json", "factor_ladder.json", "nested_audit.json", "bootstrap_recompute.json"):
        with open(os.path.join(run_dir, n)) as fh:
            out[n] = json.load(fh)
    with open(os.path.join(run_dir, "progress.jsonl")) as fh:
        out["progress"] = [json.loads(x) for x in fh if x.strip()]
    return out


def corrupt_tests(ctx, out, data, mc):
    tests = []
    base = {c["name"]: c["ok"] for c in validate(ctx, out, data, mc)}

    def run(name, out2=None, data2=None, ctx2=None):
        res = validate(ctx2 or ctx, out2 or out, data2 or data, mc)
        failed = [c["name"] for c in res if not c["ok"] and base.get(c["name"])]
        tests.append({"corruption": name, "rejected": bool(failed), "failed_checks": failed[:4]})

    o = copy.deepcopy(out)
    s = o["nested_audit.json"]["raw"]["matched_fractions/Post-3"]["subsets"]
    s[0], s[1] = s[1], s[0]
    run("reorder: swap subsets 0 and 1 of Post-3 in the nested raw records", out2=o)
    o = copy.deepcopy(out)
    o["factor_ladder.json"]["targets"]["Post-3"]["V1"]["coverage"]["edges=pool,weights=population,clip=on"] += 0.001
    run("score change: Post-3 V1 weights-toggle coverage +0.001", out2=o)
    o = copy.deepcopy(out)
    o["nested_audit.json"]["matched_fractions"]["implementations"]["reference_glide"]["pooled_19"]["cov_population_truth"]["hi"] += 0.02
    run("score change: reference population-truth upper bound +0.02 (matched fractions)", out2=o)
    o = copy.deepcopy(out)
    o["nested_audit.json"]["raw"]["n300/Post-7"]["subsets"][5]["cov_subset"][2] -= 0.02
    run("score change: one raw per-subset coverage -0.02", out2=o)
    o = copy.deepcopy(out)
    o["summary.json"]["evaluation_cohort"] = [t for t in o["summary.json"]["evaluation_cohort"] if t != "Post-3"] + ["RTR-1"]
    run("membership change: Post-3 replaced by RTR-1 in the evaluation cohort", out2=o)
    o = copy.deepcopy(out)
    del o["nested_audit.json"]["raw"]["matched_fractions/Post-1"]
    run("membership change: one system's nested raw block removed", out2=o)
    d2 = copy.deepcopy(data)
    y = d2["Post-3"]["y"]
    i = int(np.flatnonzero(~np.isnan(y))[0])
    y[i] = 1.0 - y[i]
    run("label flip: one human label of Post-3", data2=d2)
    o = copy.deepcopy(out)
    o["nested_audit.json"]["n300"]["glide_skipped_sparse"] = 1
    run("count change: GLIDE sparse skips 0 to 1", out2=o)
    o = copy.deepcopy(out)
    o["factor_ladder.json"]["targets"]["Post-3"]["V1"]["discordant_first_vs_second"] += 1
    run("count change: Post-3 V1 discordant draws +1", out2=o)
    o = copy.deepcopy(out)
    o["nested_audit.json"]["matched_fractions"]["implementations"]["first"]["verdict"] = "truth_mismatch_lowers_coverage"
    run("verdict change: first implementation, matched fractions", out2=o)
    o = copy.deepcopy(out)
    o["bootstrap_recompute.json"]["cluster_bootstrap"]["labels_equivalent"]["median_point"] = 95.74351261937241
    run("score change: labels-equivalent headline swapped to the mean", out2=o)
    o = copy.deepcopy(out)
    o["bootstrap_recompute.json"]["cluster_bootstrap"]["k10_primary"]["ratio17_percentile95"]["hi"] += 0.1
    run("score change: K = 10 ratio upper bound +0.1", out2=o)
    run("hash change: ratings.csv bytes altered", ctx2={**ctx, "ratings_sha": sha(b"altered")})
    return tests


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ratings")
    ap.add_argument("run_dir")
    ap.add_argument("out")
    ap.add_argument("--subsets", type=int, default=40)
    ap.add_argument("--boot", type=int, default=1000)
    ap.add_argument("--procs", type=int, default=4)
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists; records are never overwritten")
    run_dir = os.path.abspath(a.run_dir)
    name = os.path.basename(run_dir)
    with open(a.ratings, "rb") as fh:
        raw = fh.read()
    data = load_sorted(raw)
    with gzip.open(os.path.join(R, f"{name}.receipt.json.gz")) as fh:
        rc = json.load(fh)
    with open(os.path.join(R, "amendment-3-freeze.json")) as fh:
        seal3 = json.load(fh)
    ctx = {"ratings_sha": sha(raw), "receipt_sha": list(rc["input_sha256"].values())[0], "receipt_rc": rc["returncode"],
           "seals": {s: integrity.check_seal(PKG, s) for s in SEALS}, "seal3_files": seal3["files"]}
    for n, k in (("labeled_per_target.json", "sealed_lab"), ("summary.json", "sealed_sum"), ("zero_label_per_target.json", "sealed_zero")):
        with open(os.path.join(SEALED, n)) as fh:
            ctx[k] = json.load(fh)
    out = load_outputs(run_dir)
    pool = sorted(s for s in data if s not in NONRANDOM)
    evaluation = [s for s in pool if s not in DEV]

    # own Monte Carlo and recomputation (expensive part, done once)
    _init(a.ratings)
    fr = Frame(data)
    w300 = {t: ctx["sealed_lab"]["control"][t]["300"]["mean_width"] for t in evaluation}
    r10, r5 = fr.run(10, fr.L, fr.U), fr.run(5, fr.L, fr.U)
    ref10 = {r["target"]: r for r in ctx["sealed_zero"]["all_sources_K10"]}
    unres = {"k10": max(abs(r10[t]["estimate"] - ref10[t]["strat"]["estimate"]) + abs(r10[t]["width"] - ref10[t]["strat"]["intervals"]["between_t"]["width"])
                        for t in evaluation),
             "neq": max(abs(300 * (w300[t] / r5[t]["width"]) ** 2 - ctx["sealed_sum"]["labels_equivalent_stratppi"]["per_target"][t]) for t in evaluation)}
    with Pool(a.procs, initializer=_init, initargs=(a.ratings,)) as P:
        lad = {}
        for t, theta, cov, wid in P.imap_unordered(ladder_worker, [(t, t == "Post-3") for t in evaluation]):
            lad[t] = {"cov": cov, "wid": wid}
        nested, merges = {}, 0
        for t, c, recs, m in P.imap_unordered(nested_worker, [(t, c, a.subsets) for c in CONFIGS for t in pool]):
            nested[(t, c)] = recs
            merges += m
        step = max(1, a.boot // (a.procs * 4))
        rows = []
        for part in P.imap(boot_worker, [(i, min(i + step, a.boot), w300) for i in range(0, a.boot, step)]):
            rows += part
    # GLIDE itself on a sample of nested draws (Post-3, matched fractions, subset 0)
    gmax = None
    try:
        from glide.estimators import StratifiedPPIMeanEstimator
        est = StratifiedPPIMeanEstimator()
        y, f = data["Post-3"]["y"], data["Post-3"]["f"]
        L = np.flatnonzero(~np.isnan(y))
        rng = np.random.default_rng([2026, 12, 11, 277, 0])
        A = rng.choice(L, 277, replace=False)
        gmax = 0.0
        for _ in range(50):
            pick = rng.choice(A, 83, replace=False)
            rest = np.setdiff1d(L, pick, assume_unique=True)
            fl, fu = f[pick], f[rest]
            e = np.unique(np.quantile(np.concatenate([fl, fu]), np.linspace(0, 1, 6)[1:-1]))
            g = est.estimate(np.concatenate([y[pick], np.full(len(fu), np.nan)]), np.concatenate([fl, fu]),
                             np.concatenate([np.searchsorted(e, fl, side="right"), np.searchsorted(e, fu, side="right")]), confidence_level=0.95)
            lo, hi, _ = strat_ppi(y[pick], fl, fu, **IMPL_CONV["reference_glide"])
            gmax = max(gmax, abs(g.confidence_interval.lower_bound - lo), abs(g.confidence_interval.upper_bound - hi))
    except ImportError:
        gmax = None
    mc = {"nested": nested, "subsets": a.subsets, "ladder": lad, "boot": np.array(rows, float), "unresampled": unres,
          "glide_maxdiff": gmax, "first_convention_merges": merges}

    checks = validate(ctx, out, data, mc)
    tests = corrupt_tests(ctx, out, data, mc)
    rec = {"validator": "validate/validate_amendment3.py", "validator_sha256": sha(os.path.abspath(__file__)),
           "run_dir": os.path.relpath(run_dir, PKG), "ratings_sha256": ctx["ratings_sha"],
           "passed": all(c["ok"] for c in checks), "checks_passed": sum(c["ok"] for c in checks), "checks_total": len(checks),
           "checks": checks, "corruption_tests": tests,
           "corruptions_rejected": sum(t["rejected"] for t in tests), "corruptions_total": len(tests),
           "own_monte_carlo": {"nested_subsets_rescored_per_config": a.subsets, "nested_draws_rescored": a.subsets * 50 * 19 * 2 * 3,
                               "first_convention_draws_with_a_merge": merges, "ladder_post3_intervals": 5000 * 2 * 8,
                               "ladder_first_convention_targets": 17, "own_bootstrap_resamples": a.boot, "own_bootstrap_seed": "[14, b]",
                               "glide_sample_max_abs_diff": gmax,
                               "unresampled_k10_max_abs_diff": unres["k10"], "unresampled_labels_equivalent_max_abs_diff": unres["neq"]},
           "tolerances": {"replayed truths, z, pooled and per-system means, verdict inputs": "1e-9",
                          "own StratPPI per-subset coverage": "1e-12 (counts of 50 draws); width 1e-10",
                          "own bootstrap percentile bounds": "counts 1; ratios and width max(0.01, 15% of the run's interval); "
                                                             "labels-equivalent max(1 label, 15% of the run's interval); share 0.02"},
           "independence_note": "No producer module is imported. The validator's StratPPI is its own code; the generator seeds, row "
                                "order (each system's rows sorted by question text) and the four conventions are taken from AMENDMENT-3.md and the run's "
                                "setting names, so a convention both sides share by construction is not tested independently. Its own "
                                "bootstrap uses different resamples (seed [14, b]) than the run ([b, 2026, 12, 4]), so the percentile "
                                "bounds are compared by tolerance, not exactly; the clean rerun compares them exactly."}
    with open(a.out, "x") as fh:
        json.dump(rec, fh, indent=1)
    print(f"{rec['checks_passed']} of {rec['checks_total']} checks; {rec['corruptions_rejected']} of {rec['corruptions_total']} corruptions rejected")
    for c in checks:
        if not c["ok"]:
            print("FAIL", c["name"], c["detail"])
    for t in tests:
        if not t["rejected"]:
            print("NOT REJECTED", t["corruption"])


if __name__ == "__main__":
    main()
