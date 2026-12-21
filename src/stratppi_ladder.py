"""StratPPI for a mean with each convention as a switch, for the AMENDMENT-3 factor ladder.

The first implementation (ppi_core.stratppi) and the second (stratppi_indep.stratppi_mean) differ in four
conventions. Each one is a switch here:
  edges:   "pool" = equal-frequency edges on the unlabeled pool's scores (first); "population" = on labeled plus pool (second)
  weights: "pool" = N_k / N, the pool's stratum shares (first); "population" = (n_k + N_k) / (n + N) (second)
  clip:    lambda_k clipped to [0, 1] (first) or left unclipped (second, and GLIDE)
  merge:   "misc" = sparse strata join one miscellaneous stratum (first); "nearest" = each joins the nearest kept one (second)
The corner (pool, pool, True, misc) must equal ppi_core.stratppi and (population, population, False, nearest) must
equal stratppi_indep.stratppi_mean; the amendment run checks both before using any other corner.
glide_interval scores a draw with GLIDE's StratifiedPPIMeanEstimator, the named reference implementation.
"""
import math

import numpy as np

Z975 = 1.959963984540054


def _edges(scores, K):
    return np.unique(np.quantile(np.asarray(scores, float), np.linspace(0, 1, K + 1)[1:-1]))


def _merge(n_lab, n_unl, rule, min_count=2):
    nb = len(n_lab)
    keep = [k for k in range(nb) if n_lab[k] >= min_count and n_unl[k] >= min_count]
    if rule == "misc":
        misc = [k for k in range(nb) if k not in keep]
        mp = {k: i for i, k in enumerate(keep)}
        for k in misc:
            mp[k] = len(keep)
        return np.array([mp[k] for k in range(nb)]), len(keep) + (1 if misc else 0), len(misc)
    if not keep:
        return np.zeros(nb, int), 1, nb
    mp = np.array([min(keep, key=lambda j: (abs(j - k), -j)) for k in range(nb)])
    return mp, len(keep), nb - len(keep)


def strata(f_lab, f_unl, K=5, edges="pool", merge="misc"):
    """Stratum ids for labeled and pool rows after the merge, and the number of strata merged away."""
    e = _edges(f_unl if edges == "pool" else np.concatenate([f_lab, f_unl]), K)
    b_lab, b_unl = np.searchsorted(e, f_lab, side="right"), np.searchsorted(e, f_unl, side="right")
    nb = len(e) + 1
    mp, _, merged = _merge(np.bincount(b_lab, minlength=nb), np.bincount(b_unl, minlength=nb), merge)
    return mp[b_lab], mp[b_unl], merged


def stratppi(y, f_lab, f_unl, K=5, edges="pool", weights="pool", clip=True, merge="misc", z=Z975):
    """Return (estimate, lower, upper, strata_merged)."""
    y, f_lab, f_unl = (np.asarray(a, float) for a in (y, f_lab, f_unl))
    s_lab, s_unl, merged = strata(f_lab, f_unl, K, edges, merge)
    N, total = len(f_unl), len(f_lab) + len(f_unl)
    est = var = 0.0
    for k in np.unique(np.concatenate([s_lab, s_unl])):
        yk, flk, fuk = y[s_lab == k], f_lab[s_lab == k], f_unl[s_unl == k]
        nk, Nk = len(yk), len(fuk)
        w = Nk / N if weights == "pool" else (nk + Nk) / total
        vf = np.concatenate([flk, fuk]).var(ddof=1)
        lam = float(np.cov(yk, flk, ddof=1)[0, 1] / ((1 + nk / Nk) * vf)) if vf > 0 else 0.0
        if clip:
            lam = min(max(lam, 0.0), 1.0)
        rect = yk - lam * flk
        est += w * (lam * fuk.mean() + rect.mean())
        v_unl = fuk.var(ddof=1) / Nk if Nk > 1 else 0.0
        v_lab = rect.var(ddof=1) / nk if nk > 1 else 0.0
        var += w * w * (lam * lam * v_unl + v_lab)
    h = z * math.sqrt(var)
    return est, est - h, est + h, merged


CORNERS = {
    "first": dict(edges="pool", weights="pool", clip=True, merge="misc"),
    "second": dict(edges="population", weights="population", clip=False, merge="nearest"),
}


def ladder_settings():
    """All 8 combinations of edges, weights and clip; merge follows the edges rule of the same implementation."""
    out = {}
    for e in ("pool", "population"):
        for w in ("pool", "population"):
            for c in (True, False):
                out[f"edges={e},weights={w},clip={'on' if c else 'off'}"] = dict(edges=e, weights=w, clip=c,
                                                                              merge="misc" if e == "pool" else "nearest")
    return out


_GLIDE = None


def glide_interval(y, f_lab, f_unl, K=5, edges="population", z_level=0.95):
    """GLIDE StratifiedPPIMeanEstimator on one draw. Strata from the given edge rule; GLIDE has no merge rule,
    so a draw with a stratum under 2 labeled or 2 pool rows returns None."""
    global _GLIDE
    if _GLIDE is None:
        from glide.estimators import StratifiedPPIMeanEstimator
        _GLIDE = StratifiedPPIMeanEstimator()
    f_lab, f_unl = np.asarray(f_lab, float), np.asarray(f_unl, float)
    e = _edges(f_unl if edges == "pool" else np.concatenate([f_lab, f_unl]), K)
    b_lab, b_unl = np.searchsorted(e, f_lab, side="right"), np.searchsorted(e, f_unl, side="right")
    nb = len(e) + 1
    if (np.bincount(b_lab, minlength=nb) < 2).any() or (np.bincount(b_unl, minlength=nb) < 2).any():
        return None
    yy = np.concatenate([np.asarray(y, float), np.full(len(f_unl), np.nan)])
    r = _GLIDE.estimate(yy, np.concatenate([f_lab, f_unl]), np.concatenate([b_lab, b_unl]), confidence_level=z_level)
    ci = r.confidence_interval
    return float(ci.mean), float(ci.lower_bound), float(ci.upper_bound)
