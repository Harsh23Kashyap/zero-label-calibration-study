"""Second implementation of within-system StratPPI for a mean, for the AMENDMENT-2 audit.

Written from Fisch et al. 2024 (arXiv:2406.04291) section 4 only: the stratum-weighted PPI++ loss,
the plug-in variance of Theorem 1 and the lambda_k of Proposition 2 for the 1-d mean (unclipped, as the
paper allows for the squared loss). It does not import or copy the study's first implementation.
"""
import math

import numpy as np

Z975 = 1.959963984540054


def edges_equal_freq(scores, K):
    return np.unique(np.quantile(np.asarray(scores, float), np.arange(1, K) / K))


def stratum_index(scores, edges):
    return np.searchsorted(edges, scores, side="right")


def merge_map(n_lab, n_unl, min_lab=2, min_unl=2):
    """A stratum with fewer than min_lab labeled or min_unl unlabeled rows joins its nearest kept stratum."""
    keep = [k for k in range(len(n_lab)) if n_lab[k] >= min_lab and n_unl[k] >= min_unl]
    if not keep:
        return np.zeros(len(n_lab), int)
    return np.array([min(keep, key=lambda j: (abs(j - k), -j)) for k in range(len(n_lab))])


def stratppi_mean(y, f_lab, f_unl, K=5, edges=None, tune=True, z=Z975):
    """Return (estimate, lower, upper, n_strata_used). Weights are population shares n_k + N_k."""
    y, f_lab, f_unl = (np.asarray(a, float) for a in (y, f_lab, f_unl))
    if edges is None:
        edges = edges_equal_freq(np.concatenate([f_lab, f_unl]), K)
    s_lab, s_unl = stratum_index(f_lab, edges), stratum_index(f_unl, edges)
    nb = len(edges) + 1
    mp = merge_map(np.bincount(s_lab, minlength=nb), np.bincount(s_unl, minlength=nb))
    s_lab, s_unl = mp[s_lab], mp[s_unl]
    total = len(f_lab) + len(f_unl)
    est = var = 0.0
    used = np.unique(np.concatenate([s_lab, s_unl]))
    for k in used:
        yl, fl, fu = y[s_lab == k], f_lab[s_lab == k], f_unl[s_unl == k]
        nk, Nk = len(yl), len(fu)
        wk = (nk + Nk) / total
        lam = 1.0
        if tune:
            vf = np.concatenate([fl, fu]).var(ddof=1)
            c = float(np.mean((yl - yl.mean()) * (fl - fl.mean())) * nk / (nk - 1))
            lam = c / ((1.0 + nk / Nk) * vf) if vf > 0 else 0.0
        rect = yl - lam * fl
        est += wk * (lam * fu.mean() + rect.mean())
        var += wk * wk * (rect.var(ddof=1) / nk + lam * lam * fu.var(ddof=1) / Nk)
    h = z * math.sqrt(var)
    return est, est - h, est + h, len(used)


def proportional_draw(rng, labeled_idx, strata_of_labeled, weights, n):
    """Stratified draw of n labeled rows with n_k proportional to the population weights (largest remainder)."""
    raw = np.asarray(weights, float) * n
    nk = np.floor(raw).astype(int)
    for k in np.argsort(-(raw - nk), kind="stable")[: n - nk.sum()]:
        nk[k] += 1
    picks = []
    for k, m in enumerate(nk):
        pool = labeled_idx[strata_of_labeled == k]
        picks.append(rng.choice(pool, min(m, len(pool)), replace=False))
    return np.concatenate(picks)
