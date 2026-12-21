"""AMENDMENT-1: StratPPI whose sparse strata join the nearest stratum that has labels.

ppi_core.stratppi (sealed) merges every stratum with fewer than 2 labeled or 2 unlabeled rows into one
miscellaneous stratum. When none of the merged strata has a label, that stratum's labeled mean is empty and the
interval is NaN. Here each sparse bin joins the nearest kept bin by bin index (the lower one on a tie). When no
bin is sparse the result equals ppi_core.stratppi exactly.
"""
import math

import numpy as np
from scipy import stats

import ppi_core as pc


def nearest_bins(b_lab, b_unl, K, min_count=2):
    keep = [k for k in range(K) if (b_lab == k).sum() >= min_count and (b_unl == k).sum() >= min_count]
    if not keep:
        return np.zeros_like(b_lab), np.zeros_like(b_unl), 1, K
    mapping = {k: i for i, k in enumerate(keep)}
    for k in range(K):
        if k not in mapping:
            mapping[k] = mapping[min(keep, key=lambda j: (abs(j - k), j))]
    m = np.vectorize(mapping.get)
    return m(b_lab), m(b_unl), len(keep), K - len(keep)


def stratppi_nearest(y, f_lab, f_unl, K=5, alpha=0.05, tune=True, edges=None):
    """Returns (estimate, lo, hi, n_bins_moved). Same estimator as ppi_core.stratppi apart from the merge rule."""
    if edges is None:
        edges = pc.equal_freq_edges(f_unl, K)
    b_lab, b_unl = pc.assign(f_lab, edges), pc.assign(f_unl, edges)
    b_lab, b_unl, Kb, moved = nearest_bins(b_lab, b_unl, len(edges) + 1, min_count=2)
    N = len(f_unl)
    est, var = 0.0, 0.0
    for k in range(Kb):
        yk, flk, fuk = y[b_lab == k], f_lab[b_lab == k], f_unl[b_unl == k]
        w = len(fuk) / N
        lam = pc.ppi_lambda(yk, flk, fuk) if tune else 1.0
        est += w * (lam * fuk.mean() + (yk - lam * flk).mean())
        v_unl = fuk.var(ddof=1) / len(fuk) if len(fuk) > 1 else 0.0
        v_lab = (yk - lam * flk).var(ddof=1) / len(yk) if len(yk) > 1 else 0.0
        var += w ** 2 * (lam ** 2 * v_unl + v_lab)
    h = stats.norm.ppf(1 - alpha / 2) * math.sqrt(var)
    return est, est - h, est + h, moved
