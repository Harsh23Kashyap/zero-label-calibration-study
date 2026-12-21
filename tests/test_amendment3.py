"""AMENDMENT-3: the factor ladder's corners equal both implementations, GLIDE equals the second, and the
nested-audit verdict rule reads its intervals the way AMENDMENT-3.md says. Synthetic data only."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import ppi_core as pc  # noqa: E402
import stratppi_indep as si  # noqa: E402
import stratppi_ladder as sl  # noqa: E402


def _draws(n_draws=60, seed=3):
    rng = np.random.default_rng(seed)
    f = rng.random(3610)
    y = (rng.random(3610) < 0.1 + 0.8 * f).astype(float)
    L = np.arange(1000)
    for _ in range(n_draws):
        pick = rng.choice(L, 300, replace=False)
        unl = np.ones(3610, bool)
        unl[pick] = False
        yield y[pick], f[pick], f[unl], f[unl & (np.arange(3610) < 1000)]


def test_corners_and_glide():
    for y, fl, fu, fu2 in _draws():
        for pool in (fu, fu2):
            a = sl.stratppi(y, fl, pool, K=5, **sl.CORNERS["first"])[:3]
            b = sl.stratppi(y, fl, pool, K=5, **sl.CORNERS["second"])[:3]
            assert np.abs(np.array(a) - np.array(pc.stratppi(y, fl, pool, K=5))).max() < 1e-12
            assert np.abs(np.array(b) - np.array(si.stratppi_mean(y, fl, pool, K=5)[:3])).max() < 1e-12
            g = sl.glide_interval(y, fl, pool, K=5, edges="population")
            assert np.abs(np.array(g) - np.array(b)).max() < 1e-9


def test_clip_switch():
    rng = np.random.default_rng(5)
    f = rng.random(400)
    y = (rng.random(400) < 0.5).astype(float)   # labels unrelated to scores, so some lambda_k fall below 0
    on = sl.stratppi(y[:100], f[:100], f[100:], clip=True)
    off = sl.stratppi(y[:100], f[:100], f[100:], clip=False)
    assert on[:3] != off[:3]
    assert len(sl.ladder_settings()) == 8


def test_nested_verdict():
    import amendment3 as a3

    def ci(m, lo, hi):
        return {"mean": m, "lo": lo, "hi": hi}
    assert a3.nested_verdict({"paired_diff_subset_minus_population": ci(-.03, -.04, -.02),
                              "cov_population_truth": ci(.95, .948, .952)}) == "truth_mismatch_lowers_coverage"
    assert a3.nested_verdict({"paired_diff_subset_minus_population": ci(0, -.01, .01),
                              "cov_population_truth": ci(.95, .948, .952)}) == "no_resolvable_truth_effect"
    assert a3.nested_verdict({"paired_diff_subset_minus_population": ci(-.03, -.04, -.02),
                              "cov_population_truth": ci(.93, .92, .94)}) == "shortfall_with_matched_truth"
