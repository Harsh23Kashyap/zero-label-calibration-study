"""AMENDMENT-1: the nearest-stratum merge removes the empty-stratum NaN and leaves dense draws unchanged."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import ppi_amend1 as pa  # noqa: E402
import ppi_core as pc  # noqa: E402


def test_dense_draw_matches_sealed_estimator():
    rng = np.random.default_rng(7)
    f_unl = rng.random(2000)
    f_lab = rng.random(300)
    y = (rng.random(300) < f_lab).astype(float)
    a = pc.stratppi(y, f_lab, f_unl, K=5)
    b = pa.stratppi_nearest(y, f_lab, f_unl, K=5)
    assert b[3] == 0
    assert np.allclose(a, b[:3], rtol=0, atol=0)


def test_empty_merged_stratum_is_finite():
    rng = np.random.default_rng(3)
    f_unl = rng.random(2000)
    f_lab = np.concatenate([rng.uniform(0.0, 0.15, 10), rng.uniform(0.25, 0.35, 10), rng.uniform(0.45, 0.55, 10)])
    y = (rng.random(30) < f_lab).astype(float)
    with np.errstate(all="ignore"):
        _, lo0, hi0 = pc.stratppi(y, f_lab, f_unl, K=5)
    _, lo, hi, moved = pa.stratppi_nearest(y, f_lab, f_unl, K=5)
    assert math.isnan(lo0) and math.isnan(hi0)
    assert moved == 2 and math.isfinite(lo) and math.isfinite(hi) and lo < hi
