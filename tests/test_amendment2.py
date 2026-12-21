import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import amend2_fast as af  # noqa: E402
import stratppi_indep as si  # noqa: E402
import transfer_study as ts  # noqa: E402

NAMES = ("LLM-as-retriever", "Post-1", "Post-2", "Post+auto_ais_reranking", "RTR-2", "RTR-4", "RTR+auto_ais_reranking")


def synthetic(seed=0, n=400, n_lab=150):
    rng = np.random.default_rng(seed)
    q = np.array([f"q{i:04d}" for i in range(n)], dtype=object)
    lab = np.zeros(n, bool)
    lab[rng.choice(n, n_lab, replace=False)] = True
    data = {}
    for j, s in enumerate(NAMES):
        f = np.clip(rng.beta(2, 2, n) + 0.05 * j, 0, 1)
        y = (rng.random(n) < np.clip(f + 0.1 * rng.standard_normal(n), 0, 1)).astype(float)
        y[~lab] = np.nan
        data[s] = {"question": q, "f": f, "auto": (f > 0.5).astype(float), "y": y}
    return data


def test_one_stratum_equals_unclipped_ppi_plus_plus():
    rng = np.random.default_rng(3)
    f_lab, f_unl = rng.random(80), rng.random(500)
    y = (rng.random(80) < f_lab).astype(float)
    est, lo, hi, used = si.stratppi_mean(y, f_lab, f_unl, edges=np.array([]))
    n, N = len(y), len(f_unl)
    lam = np.cov(y, f_lab, ddof=1)[0, 1] / ((1 + n / N) * np.concatenate([f_lab, f_unl]).var(ddof=1))
    ref = lam * f_unl.mean() + (y - lam * f_lab).mean()
    var = (y - lam * f_lab).var(ddof=1) / n + lam ** 2 * f_unl.var(ddof=1) / N
    assert used == 1 and math.isclose(est, ref, rel_tol=1e-12)
    assert math.isclose(hi - lo, 2 * si.Z975 * math.sqrt(var), rel_tol=1e-12)


def test_table_path_matches_sealed_slow_path():
    data = synthetic()
    pool = sorted(data)
    frame = af.Frame(data, pool)
    rows = frame.evaluate(frame.tables(5), pool, af.source_rule("primary", pool))
    for r in rows:
        slow = ts.zero_label_target(data, r["target"], [s for s in pool if s != r["target"]], K=5)
        for m in ("strat", "unstrat"):
            assert abs(r[m]["estimate"] - slow[m]["estimate"]) < 1e-12
            assert abs(r[m]["between_t"]["lo"] - slow[m]["intervals"]["between_t"]["lo"]) < 1e-12
            assert abs(r[m]["rank_max"]["hi"] - slow[m]["intervals"]["rank_max"]["hi"]) < 1e-12


def test_family_blocked_rule_has_no_siblings():
    pool = sorted(NAMES)
    src, calib, inner = af.source_rule("family_blocked", pool)
    assert all(not s.startswith("Post") for s in src("Post-1"))
    assert "Post-1" not in calib("Post-1") and len(calib("Post-1")) == len(pool) - 1
    assert all(not s.startswith("RTR") and s != "Post-1" for s in inner("RTR-2", "Post-1"))
