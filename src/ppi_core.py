"""Mean estimators for hybrid human and autorater evaluation on AttributedQA.

Within-system estimators follow the papers' definitions:
  classical: Clopper-Pearson on the n human labels (BayesPPI section 2) and Wald.
  difference: PPI mean interval of Angelopoulos et al. 2023 (lambda = 1).
  ppi++: power-tuned lambda, clipped to [0, 1] as in ppi_py.
  stratppi: StratPPI eq. 8 with proportional allocation and per-stratum lambda_k (Prop. 2).
  bayes_strat: BayesPPI stratified difference estimate, K equal-frequency bins on unlabeled
    scores, Dirichlet(1/K) bin weights, Gaussian (Student t below 30) means, Monte Carlo interval.

Transfer estimators use no target labels: the autorater rectifier is learned on other systems.
"""
import csv
import hashlib
import math
from collections import defaultdict

import numpy as np
from scipy import stats

RATINGS_SHA256 = "fc534f1c812ed11b689550714cf5f1481d2a5f4179e6960882a7aee02e9f6d56"
SELECTIVE = ("RTR-1", "RTR-3", "RTR-5", "RTR-7")
DEV_SYSTEMS = ("RTR-10", "Post-6")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()


def load(path, check_hash=True):
    """Return {system: dict(question, f, auto, y)} with rows in file order; y is NaN when unlabeled."""
    if check_hash and sha256(path) != RATINGS_SHA256:
        raise ValueError(f"ratings.csv hash mismatch: {path}")
    acc = defaultdict(lambda: {"question": [], "f": [], "auto": [], "y": []})
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            d = acc[r["system_name"]]
            d["question"].append(r["question"])
            d["f"].append(float(r["nli_score"]))
            d["auto"].append(1.0 if r["auto_ais"] == "Y" else 0.0)
            h = r["human_rating"]
            d["y"].append(1.0 if h == "Y" else 0.0 if h == "N" else math.nan)
    out = {}
    for s, d in acc.items():
        order = np.argsort(np.array(d["question"], dtype=object), kind="stable")
        out[s] = {
            "question": np.array(d["question"], dtype=object)[order],
            "f": np.array(d["f"])[order],
            "auto": np.array(d["auto"])[order],
            "y": np.array(d["y"])[order],
        }
    return out


def random_label_systems(data):
    return sorted(s for s in data if s not in SELECTIVE)


# within-system intervals: each returns (estimate, lower, upper)

def clopper_pearson(y, alpha=0.05):
    n, k = len(y), int(round(y.sum()))
    lo = 0.0 if k == 0 else stats.beta.ppf(alpha / 2, k, n - k + 1)
    hi = 1.0 if k == n else stats.beta.ppf(1 - alpha / 2, k + 1, n - k)
    return k / n, lo, hi


def wald(y, alpha=0.05):
    z = stats.norm.ppf(1 - alpha / 2)
    p = y.mean()
    h = z * math.sqrt(p * (1 - p) / len(y))
    return p, p - h, p + h


def ppi_lambda(y, f_lab, f_unl):
    n, N = len(y), len(f_unl)
    f_all = np.concatenate([f_lab, f_unl])
    var_f = f_all.var(ddof=1)
    if var_f <= 0:
        return 0.0
    cov = np.cov(y, f_lab, ddof=1)[0, 1]
    return float(np.clip(cov / ((1 + n / N) * var_f), 0.0, 1.0))


def ppi_mean(y, f_lab, f_unl, lam=1.0, alpha=0.05):
    """lam=1 is the difference estimate; lam=None power-tunes (PPI++)."""
    if lam is None:
        lam = ppi_lambda(y, f_lab, f_unl)
    n, N = len(y), len(f_unl)
    est = lam * f_unl.mean() + (y - lam * f_lab).mean()
    var = lam ** 2 * f_unl.var(ddof=1) / N + (y - lam * f_lab).var(ddof=1) / n
    h = stats.norm.ppf(1 - alpha / 2) * math.sqrt(var)
    return est, est - h, est + h


def equal_freq_edges(scores, K):
    q = np.quantile(scores, np.linspace(0, 1, K + 1)[1:-1])
    return np.unique(q)


def assign(scores, edges):
    return np.searchsorted(edges, scores, side="right")


def _merged_bins(b_lab, b_unl, K, min_count=3):
    """BayesPPI merge rule: bins with fewer than min_count labeled or unlabeled members join one miscellaneous bin."""
    keep = [k for k in range(K) if (b_lab == k).sum() >= min_count and (b_unl == k).sum() >= min_count]
    misc = [k for k in range(K) if k not in keep]
    mapping = {k: i for i, k in enumerate(keep)}
    for k in misc:
        mapping[k] = len(keep)
    m = np.vectorize(mapping.get)
    return m(b_lab), m(b_unl), len(keep) + (1 if misc else 0)


def stratppi(y, f_lab, f_unl, K=5, alpha=0.05, tune=True, edges=None):
    """StratPPI with strata from equal-frequency bins on unlabeled scores; weights from unlabeled shares."""
    if edges is None:
        edges = equal_freq_edges(f_unl, K)
    b_lab, b_unl = assign(f_lab, edges), assign(f_unl, edges)
    b_lab, b_unl, Kb = _merged_bins(b_lab, b_unl, len(edges) + 1, min_count=2)
    N = len(f_unl)
    est, var = 0.0, 0.0
    for k in range(Kb):
        yk, flk, fuk = y[b_lab == k], f_lab[b_lab == k], f_unl[b_unl == k]
        w = len(fuk) / N
        lam = ppi_lambda(yk, flk, fuk) if tune else 1.0
        est += w * (lam * fuk.mean() + (yk - lam * flk).mean())
        v_unl = fuk.var(ddof=1) / len(fuk) if len(fuk) > 1 else 0.0
        v_lab = (yk - lam * flk).var(ddof=1) / len(yk) if len(yk) > 1 else 0.0
        var += w ** 2 * (lam ** 2 * v_unl + v_lab)
    h = stats.norm.ppf(1 - alpha / 2) * math.sqrt(var)
    return est, est - h, est + h


def bayes_strat(y, f_lab, f_unl, K=5, alpha=0.05, draws=10_000, rng=None, mc=True):
    """BayesPPI stratified difference estimate (section 4.2 and Appendix sample code)."""
    rng = np.random.default_rng() if rng is None else rng
    edges = equal_freq_edges(f_unl, K)
    b_lab, b_unl, Kb = _merged_bins(assign(f_lab, edges), assign(f_unl, edges), len(edges) + 1)
    counts = np.array([(b_unl == k).sum() for k in range(Kb)], dtype=float)
    mf = np.array([f_unl[b_unl == k].mean() for k in range(Kb)])
    sf = np.array([f_unl[b_unl == k].std(ddof=1) / math.sqrt(counts[k]) for k in range(Kb)])
    d = [y[b_lab == k] - f_lab[b_lab == k] for k in range(Kb)]
    md = np.array([dk.mean() for dk in d])
    sd = np.array([dk.std(ddof=1) / math.sqrt(len(dk)) for dk in d])
    nd = np.array([len(dk) for dk in d])
    est = float((counts / counts.sum()) @ (mf + md))
    if not mc:
        p = counts / counts.sum()
        var = float(p ** 2 @ (sf ** 2 + sd ** 2))
        h = stats.norm.ppf(1 - alpha / 2) * math.sqrt(var)
        return est, est - h, est + h
    p = rng.dirichlet(counts + 1.0 / Kb, size=draws)
    zf = rng.standard_normal((draws, Kb))
    zd = np.where(nd < 30, rng.standard_t(np.maximum(nd - 1, 1), size=(draws, Kb)), rng.standard_normal((draws, Kb)))
    g = (p * (mf + sf * zf + md + sd * zd)).sum(axis=1)
    lo, hi = np.quantile(g, [alpha / 2, 1 - alpha / 2])
    return est, float(lo), float(hi)


# transfer: rectifier learned on source systems, applied to a target with zero labels

def labeled_mask(sysdata):
    return ~np.isnan(sysdata["y"])


def transfer_point(data, target, sources, K=5, stratified=True):
    """Estimate of the target's mean human label on its labeled questions, using only source labels.

    Bins are equal-frequency on the target's own scores over all its rows (no labels used).
    """
    t = data[target]
    L = labeled_mask(t)
    ft = t["f"][L]
    if not stratified:
        resid = np.concatenate([data[s]["y"][labeled_mask(data[s])] - data[s]["f"][labeled_mask(data[s])] for s in sources])
        return float(ft.mean() + resid.mean()), {"n_source_rows": len(resid), "resid_var": float(resid.var(ddof=1))}
    edges = equal_freq_edges(t["f"], K)
    bt = assign(ft, edges)
    rs, bs = [], []
    for s in sources:
        m = labeled_mask(data[s])
        rs.append(data[s]["y"][m] - data[s]["f"][m])
        bs.append(assign(data[s]["f"][m], edges))
    rs, bs = np.concatenate(rs), np.concatenate(bs)
    est, var = 0.0, 0.0
    for k in range(len(edges) + 1):
        w = (bt == k).mean()
        if w == 0:
            continue
        rk = rs[bs == k]
        delta = rk.mean() if len(rk) else 0.0
        est += w * (ft[bt == k].mean() + delta)
        var += w ** 2 * (rk.var(ddof=1) / len(rk) if len(rk) > 1 else 0.0)
    return float(est), {"naive_var": float(var)}


def naive_interval(est, info, alpha=0.05):
    if "naive_var" in info:
        var = info["naive_var"]
    else:
        var = info["resid_var"] / info["n_source_rows"]
    h = stats.norm.ppf(1 - alpha / 2) * math.sqrt(var)
    return est - h, est + h


def truth(data, s):
    y = data[s]["y"]
    return float(np.nanmean(y))


def inner_errors(data, sources, K=5, stratified=True):
    """Leave-one-out transfer errors among the sources only; the target is never touched."""
    errs = []
    for s in sources:
        rest = [r for r in sources if r != s]
        est, _ = transfer_point(data, s, rest, K=K, stratified=stratified)
        errs.append(est - truth(data, s))
    return np.array(errs)


def between_system_interval(est, errs, alpha=0.05):
    """If transfer errors are i.i.d. N(0, tau^2) across systems, e_target / rms(e_sources) ~ t_S."""
    S = len(errs)
    rms = math.sqrt(float((errs ** 2).mean()))
    h = stats.t.ppf(1 - alpha / 2, S) * rms
    return est - h, est + h


def rank_interval(est, errs):
    """Distribution-free under exchangeability of systems: P(|e_t| <= max |e_s|) = S / (S + 1)."""
    h = float(np.abs(errs).max())
    return est - h, est + h


def wilson(k, n, alpha=0.05):
    z = stats.norm.ppf(1 - alpha / 2)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return c - h, c + h
