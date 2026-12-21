"""Leave-one-system-out transfer of the judge-bias correction, and the check-then-act rule.

Every function takes the loaded data and returns plain dicts, so the runner and the tests share them.
"""
import math

import numpy as np

import ppi_core as pc

JUDGE_RERANKED = ("Post+auto_ais_reranking", "RTR+auto_ais_reranking")


def cohorts(data):
    pool = pc.random_label_systems(data)
    evaluation = [s for s in pool if s not in pc.DEV_SYSTEMS]
    return pool, evaluation


def zero_label_target(data, target, sources, K=5):
    """Point estimates, naive and between-system intervals for one target. Uses no target labels except for scoring."""
    theta = pc.truth(data, target)
    out = {"target": target, "truth": theta, "n_sources": len(sources), "sources": list(sources)}
    for name, strat in (("strat", True), ("unstrat", False)):
        est, info = pc.transfer_point(data, target, sources, K=K, stratified=strat)
        errs = pc.inner_errors(data, sources, K=K, stratified=strat)
        intervals = {
            "naive": pc.naive_interval(est, info),
            "between_t": pc.between_system_interval(est, errs),
            "rank_max": pc.rank_interval(est, errs),
        }
        out[name] = {
            "estimate": est,
            "error": est - theta,
            "inner_rms": math.sqrt(float((errs ** 2).mean())),
            "intervals": {k: {"lo": lo, "hi": hi, "width": hi - lo, "covers": bool(lo <= theta <= hi)}
                          for k, (lo, hi) in intervals.items()},
        }
    return out


def calibrated_scores(data, target, sources, K=5):
    """g(q) = f(q) + per-bin source rectifier, on every row of the target."""
    t = data[target]
    edges = pc.equal_freq_edges(t["f"], K)
    bt = pc.assign(t["f"], edges)
    rs, bs = [], []
    for s in sources:
        m = pc.labeled_mask(data[s])
        rs.append(data[s]["y"][m] - data[s]["f"][m])
        bs.append(pc.assign(data[s]["f"][m], edges))
    rs, bs = np.concatenate(rs), np.concatenate(bs)
    delta = np.array([rs[bs == k].mean() if (bs == k).any() else 0.0 for k in range(len(edges) + 1)])
    return t["f"] + delta[bt]


def check_then_act(data, target, sources, transfer_interval, m, n_full, trials, rng, K=5, z_crit=1.96):
    """Draw m target labels; accept the zero-label interval if the calibrated residual mean passes a z test,
    otherwise fall back to within-system StratPPI with n_full labels (the m labels plus n_full - m new ones)."""
    t = data[target]
    theta = pc.truth(data, target)
    g = calibrated_scores(data, target, sources, K=K)
    L = np.flatnonzero(pc.labeled_mask(t))
    lo_t, hi_t = transfer_interval
    accept = cover = 0
    widths, labels = [], []
    for _ in range(trials):
        order = rng.permutation(L)
        first = order[:m]
        r = t["y"][first] - g[first]
        se = r.std(ddof=1) / math.sqrt(m)
        z = r.mean() / se if se > 0 else (0.0 if abs(r.mean()) == 0 else math.inf)
        if abs(z) <= z_crit:
            accept += 1
            lo, hi = lo_t, hi_t
            labels.append(m)
        else:
            pick = order[:n_full]
            unl = np.ones(len(t["f"]), bool)
            unl[pick] = False
            _, lo, hi = pc.stratppi(t["y"][pick], t["f"][pick], t["f"][unl], K=K)
            labels.append(n_full)
        widths.append(hi - lo)
        cover += int(lo <= theta <= hi)
    return {"m": m, "trials": trials, "accept_rate": accept / trials, "coverage": cover / trials,
            "mean_width": float(np.mean(widths)), "mean_labels": float(np.mean(labels))}


def within_control(data, target, n, trials, rng, K=5):
    t = data[target]
    theta = pc.truth(data, target)
    L = np.flatnonzero(pc.labeled_mask(t))
    w, c = [], 0
    for _ in range(trials):
        pick = rng.choice(L, n, replace=False)
        unl = np.ones(len(t["f"]), bool)
        unl[pick] = False
        _, lo, hi = pc.stratppi(t["y"][pick], t["f"][pick], t["f"][unl], K=K)
        w.append(hi - lo)
        c += int(lo <= theta <= hi)
    return {"n": n, "trials": trials, "coverage": c / trials, "mean_width": float(np.mean(w))}


def paired_bootstrap_ratio(a, b, B, rng):
    """RMS(a) / RMS(b) over targets, resampling targets with replacement."""
    a, b = np.asarray(a), np.asarray(b)
    k = len(a)
    stats_ = []
    for _ in range(B):
        idx = rng.integers(0, k, k)
        den = math.sqrt(float((b[idx] ** 2).mean()))
        if den > 0:
            stats_.append(math.sqrt(float((a[idx] ** 2).mean())) / den)
    point = math.sqrt(float((a ** 2).mean())) / math.sqrt(float((b ** 2).mean()))
    lo, hi = np.quantile(stats_, [0.025, 0.975])
    return {"point": point, "lo": float(lo), "hi": float(hi), "B": B}


def bootstrap_mean(x, B, rng):
    x = np.asarray(x, dtype=float)
    k = len(x)
    s = [x[rng.integers(0, k, k)].mean() for _ in range(B)]
    lo, hi = np.quantile(s, [0.025, 0.975])
    return {"point": float(x.mean()), "lo": float(lo), "hi": float(hi), "B": B}
