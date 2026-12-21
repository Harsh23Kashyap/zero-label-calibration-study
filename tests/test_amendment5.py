"""AMENDMENT-5: every worker job runs end to end and its tallies add up. Synthetic data only."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import amendment5 as a4  # noqa: E402
import transfer_study as ts  # noqa: E402


def _data():
    rng = np.random.default_rng(11)
    out = {}
    for s in ("RTR-10", "Post-6", "A", "B", "C"):
        f = rng.random(3610)
        y = (rng.random(3610) < 0.1 + 0.8 * f).astype(float)
        y[1000:] = np.nan
        out[s] = {"question": np.array([f"q{i:04d}" for i in range(3610)], dtype=object), "f": f,
                  "auto": (f > 0.5).astype(float), "y": y}
    return out


def test_jobs():
    a4.DATA = _data()
    r = a4.p1_job(("RTR-10", 0, 4, "prop"))
    assert r["paper"]["scored"] + r["paper"]["glide_skipped_sparse"] == 4
    assert a4.p1_job(("Post-6", 1, 3, "srs"))["first"]["scored"] == 3
    pool, ev = ts.cohorts(a4.DATA)
    r = a4.p2_job((ev[0], 0, 50, 5, (0.3, 0.7), 80))
    assert r["fallback"]["first"]["scored"] == 5 and r["budget_matched"]["budget_target"]["paper"]["scored"] == 5
    assert r["paired_diff_budget_mean"]["first"]["n"] == 5
    r3 = a4.p3_job(("A", 25, 4))
    r3b = a4.p3_job(("B", 25, 4))
    assert r3["first"]["scored"] == 4 and r3b["first"]["scored"] == 4
    r4 = a4.p4_job(("A", 300, 3))
    assert r4["paper"]["mean_width"] > 0


def test_cp_and_interp():
    lo, hi = a4.cp(95, 100)
    assert lo < 0.95 < hi
    n = a4.loglog_n_at_width([100, 400], [0.2, 0.1], 0.1414213562)
    assert abs(n - 200) < 1e-6
    assert a4.loglog_n_at_width([100, 400], [0.2, 0.1], 0.05) is None


def test_glide_failure_counted():
    t = a4.Tally()
    assert t.add("failed", 0.5) is None and t.add(None, 0.5) is None
    assert t.out()["glide_failed"] == 1 and t.out()["glide_skipped_sparse"] == 1 and t.out()["scored"] == 0
