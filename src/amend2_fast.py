"""Table form of the sealed zero-label transfer (ppi_core.transfer_point, inner_errors and the
between-system t and rank intervals) for AMENDMENT-2.

Per-bin sums of every system's labeled rows under every system's bins let question resamples,
question splits and family-blocked source rules run without re-concatenating rows. Row weights
stand for multiplicities (bootstrap) or 0/1 membership (question split). The amendment run checks
this module against the sealed slow path before using it.
"""
import math

import numpy as np
from scipy import stats

import ppi_core as pc

JUDGE_RERANKED = ("Post+auto_ais_reranking", "RTR+auto_ais_reranking")


def family(s):
    return "Post" if s.startswith("Post") else "RTR" if s.startswith("RTR") else s


def source_rule(name, pool):
    """Return (sources(t), calibration(t), inner_sources(c, t)) for a named configuration."""
    rr = set(JUDGE_RERANKED)
    if name == "primary":
        src = lambda t: [s for s in pool if s != t]
        return src, src, lambda c, t: [s for s in src(t) if s != c]
    if name == "no_reranked":
        src = lambda t: [s for s in pool if s != t and s not in rr]
        return src, src, lambda c, t: [s for s in src(t) if s != c]
    if name == "family_blocked":
        return (lambda t: [s for s in pool if family(s) != family(t)],
                lambda t: [s for s in pool if s != t],
                lambda c, t: [s for s in pool if family(s) != family(c) and s != t])
    if name == "family_blocked_no_reranked":
        return (lambda t: [s for s in pool if family(s) != family(t) and s not in rr],
                lambda t: [s for s in pool if s != t and s not in rr],
                lambda c, t: [s for s in pool if family(s) != family(c) and s != t and s not in rr])
    raise ValueError(name)


class Frame:
    def __init__(self, data, systems):
        q0, L0 = data[systems[0]]["question"], pc.labeled_mask(data[systems[0]])
        for s in systems:
            if not ((data[s]["question"] == q0).all() and (pc.labeled_mask(data[s]) == L0).all()):
                raise ValueError(f"{s}: questions or labeled rows differ from {systems[0]}")
        self.systems = list(systems)
        self.pos = {s: i for i, s in enumerate(self.systems)}
        self.L, self.U = np.flatnonzero(L0), np.flatnonzero(~L0)
        self.F_all = np.stack([data[s]["f"] for s in self.systems])
        self.F = self.F_all[:, self.L]
        self.Y = np.stack([data[s]["y"][self.L] for s in self.systems])
        self.R = self.Y - self.F

    def tables(self, K, mult_all=None, w_src=None, w_tgt=None):
        S, nL = self.F.shape
        w_src = np.ones(nL) if w_src is None else np.asarray(w_src, float)
        w_tgt = np.ones(nL) if w_tgt is None else np.asarray(w_tgt, float)
        KM = K + 1
        T = {"K": K, "nbins": np.zeros(S, int), "S": np.zeros((S, S, KM)), "N": np.zeros((S, S, KM)),
             "Wt": np.zeros((S, KM)), "Fs": np.zeros((S, KM)), "Wc": np.zeros((S, KM))}
        rw = (self.R * w_src).ravel()
        cw = np.broadcast_to(w_src, (S, nL)).ravel()
        base = (np.arange(S)[:, None] * KM)
        for a in range(S):
            scores = self.F_all[a] if mult_all is None else np.repeat(self.F_all[a], mult_all)
            edges = pc.equal_freq_edges(scores, K)
            T["nbins"][a] = len(edges) + 1
            bins = np.asarray(pc.assign(self.F.ravel(), edges)).reshape(S, nL)
            idx = (base + bins).ravel()
            T["S"][a] = np.bincount(idx, weights=rw, minlength=S * KM).reshape(S, KM)
            T["N"][a] = np.bincount(idx, weights=cw, minlength=S * KM).reshape(S, KM)
            ba = bins[a]
            T["Wc"][a] = np.bincount(ba, weights=w_tgt, minlength=KM)
            T["Fs"][a] = np.bincount(ba, weights=w_tgt * self.F[a], minlength=KM)
            T["Wt"][a] = T["Wc"][a] / w_tgt.sum()
        T["truth"] = (self.Y * w_tgt).sum(1) / w_tgt.sum()
        T["meanF"] = (self.F * w_tgt).sum(1) / w_tgt.sum()
        T["Rsum"] = (self.R * w_src).sum(1)
        T["Rcnt"] = np.full(S, w_src.sum())
        return T

    def estimate(self, T, target, sources, stratified=True):
        a, idx = self.pos[target], [self.pos[s] for s in sources]
        if not stratified:
            return float(T["meanF"][a] + T["Rsum"][idx].sum() / T["Rcnt"][idx].sum())
        num, den = T["S"][a, idx].sum(0), T["N"][a, idx].sum(0)
        est = 0.0
        for k in range(T["nbins"][a]):
            if T["Wc"][a, k] == 0:
                continue
            delta = num[k] / den[k] if den[k] > 0 else 0.0
            est += T["Wt"][a, k] * (T["Fs"][a, k] / T["Wc"][a, k] + delta)
        return float(est)

    def evaluate(self, T, targets, rule):
        """Per target: truth, estimates, between-system t and rank intervals, for both corrections."""
        src, calib, inner = rule
        out = []
        for t in targets:
            row = {"target": t, "truth": float(T["truth"][self.pos[t]])}
            for name, strat in (("strat", True), ("unstrat", False)):
                est = self.estimate(T, t, src(t), strat)
                errs = np.array([self.estimate(T, c, inner(c, t), strat) - T["truth"][self.pos[c]] for c in calib(t)])
                rms = math.sqrt(float((errs ** 2).mean()))
                h = stats.t.ppf(0.975, len(errs)) * rms
                hr = float(np.abs(errs).max())
                row[name] = {"estimate": est, "error": est - row["truth"], "inner_rms": rms, "n_calib": len(errs),
                             "between_t": {"lo": est - h, "hi": est + h, "width": 2 * h,
                                           "covers": bool(est - h <= row["truth"] <= est + h)},
                             "rank_max": {"lo": est - hr, "hi": est + hr, "width": 2 * hr,
                                          "covers": bool(est - hr <= row["truth"] <= est + hr)}}
            out.append(row)
        return out


def summarize(rows, subset=None):
    rows = [r for r in rows if subset is None or r["target"] in subset]
    n = len(rows)
    out = {"of": n}
    for m in ("strat", "unstrat"):
        out[f"{m}_covered"] = int(sum(r[m]["between_t"]["covers"] for r in rows))
        out[f"{m}_rank_covered"] = int(sum(r[m]["rank_max"]["covers"] for r in rows))
        out[f"{m}_mean_width"] = float(np.mean([r[m]["between_t"]["width"] for r in rows]))
        out[f"{m}_rms_error"] = math.sqrt(float(np.mean([r[m]["error"] ** 2 for r in rows])))
    out["rms_ratio"] = out["strat_rms_error"] / out["unstrat_rms_error"]
    return out
