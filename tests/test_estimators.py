import json
import math
import os
import subprocess
import sys

import numpy as np
import pytest
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(PKG, "src"))
import ppi_core as pc  # noqa: E402
import transfer_study as ts  # noqa: E402


def synth_system(rng, n_rows=600, n_lab=200, shift=0.0):
    f = rng.uniform(0, 1, n_rows)
    p = np.clip(f + shift, 0, 1)
    y_all = (rng.uniform(0, 1, n_rows) < p).astype(float)
    y = np.full(n_rows, np.nan)
    lab = rng.choice(n_rows, n_lab, replace=False)
    y[lab] = y_all[lab]
    return {"question": np.arange(n_rows).astype(str).astype(object), "f": f, "auto": (f > 0.5).astype(float), "y": y}


def test_clopper_pearson_matches_scipy():
    y = np.array([1.0] * 37 + [0.0] * 63)
    _, lo, hi = pc.clopper_pearson(y)
    ci = stats.binomtest(37, 100).proportion_ci(confidence_level=0.95, method="exact")
    assert lo == pytest.approx(ci.low, abs=1e-9) and hi == pytest.approx(ci.high, abs=1e-9)


def test_difference_estimate_matches_ppi_py():
    from ppi_py import ppi_mean_ci
    rng = np.random.default_rng(0)
    fl, fu = rng.uniform(size=300), rng.uniform(size=3000)
    y = (rng.uniform(size=300) < fl).astype(float)
    _, lo, hi = pc.ppi_mean(y, fl, fu, lam=1.0)
    rlo, rhi = ppi_mean_ci(y, fl, fu, alpha=0.05, lam=1.0)
    assert (hi - lo) == pytest.approx(float(np.ravel(rhi - rlo)[0]), rel=2e-3)


def test_stratppi_single_stratum_equals_ppi_pp():
    rng = np.random.default_rng(1)
    fl, fu = rng.uniform(size=300), rng.uniform(size=3000)
    y = (rng.uniform(size=300) < fl).astype(float)
    a = pc.stratppi(y, fl, fu, edges=np.array([]))
    b = pc.ppi_mean(y, fl, fu, lam=None)
    assert a[0] == pytest.approx(b[0], abs=1e-12)
    assert (a[2] - a[1]) == pytest.approx(b[2] - b[1], rel=1e-3)


def test_bayes_strat_mc_close_to_gaussian():
    rng = np.random.default_rng(2)
    fl, fu = rng.uniform(size=300), rng.uniform(size=3000)
    y = (rng.uniform(size=300) < fl).astype(float)
    mc = pc.bayes_strat(y, fl, fu, K=5, rng=rng)
    ga = pc.bayes_strat(y, fl, fu, K=5, mc=False)
    assert mc[0] == pytest.approx(ga[0])
    assert (mc[2] - mc[1]) == pytest.approx(ga[2] - ga[1], rel=0.1)


def test_transfer_from_identical_source_is_exact():
    rng = np.random.default_rng(3)
    s = synth_system(rng)
    data = {"A": s, "B": {k: v.copy() for k, v in s.items()}}
    est, _ = pc.transfer_point(data, "A", ["B"], K=5, stratified=True)
    assert est == pytest.approx(pc.truth(data, "A"), abs=1e-12)


def test_stratified_transfer_absorbs_score_shift_but_unstratified_does_not():
    rng = np.random.default_rng(4)
    data = {}
    for i in range(8):
        s = synth_system(rng, n_rows=4000, n_lab=2000)
        if i == 0:
            s["f"] = s["f"] ** 3
            p = np.clip(s["f"], 0, 1)
            yall = (rng.uniform(size=4000) < p).astype(float)
            s["y"] = np.where(np.isnan(s["y"]), np.nan, yall)
        data[f"S{i}"] = s
    src = [f"S{i}" for i in range(1, 8)]
    e_strat = pc.transfer_point(data, "S0", src, K=10, stratified=True)[0] - pc.truth(data, "S0")
    e_un = pc.transfer_point(data, "S0", src, K=10, stratified=False)[0] - pc.truth(data, "S0")
    assert abs(e_strat) < 0.03
    assert abs(e_strat) <= abs(e_un) + 0.01


def test_between_system_interval_uses_t_with_S_df():
    errs = np.array([0.01, -0.02, 0.03, -0.01])
    lo, hi = pc.between_system_interval(0.5, errs)
    rms = math.sqrt(float((errs ** 2).mean()))
    assert hi - 0.5 == pytest.approx(stats.t.ppf(0.975, 4) * rms)


def test_rank_interval_is_max_abs_error():
    lo, hi = pc.rank_interval(0.5, np.array([0.01, -0.04, 0.02]))
    assert (lo, hi) == pytest.approx((0.46, 0.54))


def test_wilson_known_value():
    lo, hi = pc.wilson(15, 17)
    assert lo == pytest.approx(0.6566, abs=1e-3) and hi == pytest.approx(0.9671, abs=1e-3)


def test_inner_errors_never_touch_target():
    rng = np.random.default_rng(5)
    data = {f"S{i}": synth_system(rng) for i in range(5)}
    before = pc.inner_errors(data, ["S1", "S2", "S3", "S4"])
    data["S0"]["y"][:] = 1.0
    after = pc.inner_errors(data, ["S1", "S2", "S3", "S4"])
    assert np.allclose(before, after)


def test_check_then_act_accepts_good_transfer_and_rejects_bad():
    rng = np.random.default_rng(6)
    data = {f"S{i}": synth_system(rng, n_rows=3000, n_lab=1000) for i in range(6)}
    bad = synth_system(rng, n_rows=3000, n_lab=1000, shift=-0.35)
    data["BAD"] = bad
    src = [f"S{i}" for i in range(1, 6)]
    good = ts.check_then_act(data, "S0", src, (0.0, 1.0), 50, 300, 200, np.random.default_rng(0))
    poor = ts.check_then_act(data, "BAD", src, (0.0, 1.0), 50, 300, 200, np.random.default_rng(0))
    assert good["accept_rate"] > 0.85
    assert poor["accept_rate"] < 0.2
    assert poor["mean_labels"] > 250


def test_paired_bootstrap_ratio_point():
    r = ts.paired_bootstrap_ratio([0.01, 0.02, 0.03], [0.02, 0.04, 0.06], 500, np.random.default_rng(0))
    assert r["point"] == pytest.approx(0.5)


def test_extension_refuses_without_seal(tmp_path):
    cmd = [sys.executable, os.path.join(PKG, "scripts", "extension.py"), "unused.csv", str(tmp_path / "out"), "--pkg", str(tmp_path)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    assert proc.returncode != 0 and "no seal" in proc.stderr
    assert not (tmp_path / "out").exists()


def test_extension_refuses_broken_seal(tmp_path):
    (tmp_path / "results").mkdir()
    (tmp_path / "PROTOCOL.md").write_text("x")
    (tmp_path / "results" / "freeze.json").write_text(json.dumps({"files": {"PROTOCOL.md": "0" * 64}}))
    cmd = [sys.executable, os.path.join(PKG, "scripts", "extension.py"), "unused.csv", str(tmp_path / "out"), "--pkg", str(tmp_path)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    assert proc.returncode != 0 and "seal broken" in proc.stderr


def test_baseline_refuses_existing_output(tmp_path):
    out = tmp_path / "exists"
    out.mkdir()
    cmd = [sys.executable, os.path.join(PKG, "scripts", "baseline.py"), "unused.csv", str(out)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    assert proc.returncode != 0 and "FileExistsError" in proc.stderr


def test_extension_main_on_synthetic_data(tmp_path, monkeypatch):
    sys.path.insert(0, os.path.join(PKG, "scripts"))
    import extension
    rng = np.random.default_rng(7)
    names = ["RTR-10", "Post-6", "Post+auto_ais_reranking", "RTR+auto_ais_reranking", "A", "B", "C", "D"]
    q = rng.choice(3000, 1000, replace=False)
    fake = {}
    for i, s in enumerate(names):
        d = synth_system(rng, n_rows=3000, n_lab=1000, shift=0.05 * (i % 3) - 0.05)
        y_all = (rng.uniform(size=3000) < np.clip(d["f"], 0, 1)).astype(float)
        d["y"] = np.full(3000, np.nan)
        d["y"][q] = y_all[q]
        fake[s] = d
    monkeypatch.setattr(extension.pc, "load", lambda path: fake)
    monkeypatch.setattr(extension, "require_seal", lambda pkg: None)
    out = tmp_path / "run"
    monkeypatch.setattr(sys, "argv", ["extension.py", "x.csv", str(out), "--trials", "20", "--seeds", "0", "1", "--boot", "200"])
    extension.main()
    summary = json.loads((out / "summary.json").read_text())
    p = summary["primary_all_sources_K5"]["strat_between_t"]
    assert p["of"] == 6 and 0 <= p["covered"] <= 6
    assert set(summary["check_then_act"]) == {"50", "100"}
    with pytest.raises(FileExistsError):
        extension.main()
