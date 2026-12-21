"""Independent validator for the AMENDMENT-1 run (the n = 50 within-system control with the nearest-bin merge).

Written from AMENDMENT-1.md, PROTOCOL.md (Control; strata) and the StratPPI paper (section 4), not from the producer
code. It imports nothing from src/ or scripts/; ratings.csv loading comes from validate/validate_extension.py.
- Identities: 17 evaluation targets x 5,000 trials; the sealed arm equals the sealed extension-run1 control at n = 50
  and the NaN counts of the diag-control50 replay; only the NaN trials changed; the repaired-and-covered count is an
  integer between 0 and the NaN count; aggregates are the means and sums of the per-target values; progress.jsonl
  repeats the per-target records; input, receipt and seal hashes.
- Monte Carlo (version 2): this validator's own StratPPI, lambda clipped to [0, 1], with the AMENDMENT-1 merge rule on
  fresh draws (seed 21), compared with
  the fixed arm's coverage, width and sparse-bin rate within tolerances fixed before the comparison.
Then plants corruptions (reorder, score change, membership change, label flip, count change) and requires each to
fail a check that passes on the clean outputs.

Usage: <venv python> validate/validate_amendment1.py <ratings.csv> <run_dir> <out.json> [--draws 2000]
"""
import argparse
import copy
import gzip
import json
import math
import os
import sys

import numpy as np
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from validate_extension import RATINGS_SHA, load_ratings, sha  # noqa: E402

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
R = os.path.join(PKG, "results")
NONRANDOM = ("RTR-1", "RTR-3", "RTR-5", "RTR-7")
DEV = ("RTR-10", "Post-6")
K, N_LAB, TRIALS = 5, 50, 5000
Z = stats.norm.ppf(0.975)
TOL = 1e-9


def stratppi_nearest(y, fl, fu, bl, bu, clip=True):
    """StratPPI, PPI++ lambda per stratum clipped to [0, 1] (BASELINE_FIDELITY.md Methods: "clipped to [0, 1], as in
    ppi_py"; clip=False gives GLIDE's unclipped lambda), weights from the population. A bin with fewer than 2 labeled
    or 2 unlabeled rows joins the nearest kept bin by index, the lower one on a tie (AMENDMENT-1.md, Run)."""
    nl, nu = np.bincount(bl, minlength=K), np.bincount(bu, minlength=K)
    kept = [k for k in range(K) if nl[k] >= 2 and nu[k] >= 2]
    to = np.array([k if k in kept else min(kept, key=lambda j: (abs(j - k), j)) for k in range(K)])
    gl, gu = to[bl], to[bu]
    N = len(y) + len(fu)
    est = var = 0.0
    for k in kept:
        yk, fk, uk = y[gl == k], fl[gl == k], fu[gu == k]
        nk, Nk = len(yk), len(uk)
        w = (nk + Nk) / N
        vf = np.concatenate([fk, uk]).var(ddof=1)
        lam = 0.0 if vf == 0 else float(np.cov(yk, fk, ddof=1)[0, 1] / ((1 + nk / Nk) * vf))
        if clip:
            lam = min(1.0, max(0.0, lam))
        rk = yk - lam * fk
        est += w * (lam * uk.mean() + rk.mean())
        var += w * w * (lam * lam * uk.var(ddof=1) / Nk + rk.var(ddof=1) / nk)
    h = Z * math.sqrt(var)
    return est - h, est + h, len(kept) < K


def control_mc(data, targets, draws, seed):
    rng = np.random.default_rng(seed)
    out = {}
    for t in targets:
        f, y = data[t]["f"], data[t]["y"]
        lab = np.flatnonzero(~np.isnan(y))
        theta = float(y[lab].mean())
        edges = np.quantile(f, np.linspace(0, 1, K + 1)[1:-1])
        b = np.searchsorted(edges, f, side="right")
        cov = wsum = sparse = 0
        for _ in range(draws):
            pick = lab[rng.choice(len(lab), N_LAB, replace=False)]
            rest = np.ones(len(f), bool)
            rest[pick] = False
            lo, hi, sp = stratppi_nearest(y[pick], f[pick], f[rest], b[pick], b[rest])
            cov += int(lo <= theta <= hi)
            wsum += hi - lo
            sparse += int(sp)
        out[t] = {"draws": draws, "coverage": cov / draws, "mean_width": wsum / draws, "sparse_trials": sparse}
    return out


def check(checks, name, ok, detail=""):
    checks.append({"name": name, "ok": bool(ok), "detail": str(detail)[:600]})


def validate(ctx, out, mc):
    checks, ref = [], ctx
    pt, ag = out["fixed"]["per_target"], out["fixed"]["aggregate"]
    check(checks, "ratings.csv sha256 equals the environment/README value", ref["ratings_sha"] == RATINGS_SHA, ref["ratings_sha"])
    check(checks, "receipt input sha256 equals ratings.csv", out["receipt_sha"] == ref["ratings_sha"], out["receipt_sha"])
    check(checks, "per_target holds exactly the 17 evaluation targets", sorted(pt) == ref["targets"], sorted(pt))
    check(checks, "5,000 trials per target; aggregate 17 targets and 85,000 trials",
          all(pt[t]["trials"] == TRIALS for t in pt) and ag["targets"] == 17 and ag["trials"] == 85000)
    sealed = ref["sealed_control"]
    bad = [t for t in pt if t in sealed and (abs(pt[t]["sealed_coverage_nan_as_miss"] - sealed[t]["50"]["coverage"]) > TOL or
           abs(np.mean([p["coverage"] for p in sealed[t]["50"]["per_seed"]]) - sealed[t]["50"]["coverage"]) > TOL)]
    check(checks, "sealed arm equals the sealed extension-run1 n = 50 control coverage on every target", not bad and
          set(pt) <= set(sealed), bad)
    diag = ref["diag"]
    bad = [t for t in pt if t not in diag or pt[t]["sealed_nan_trials"] != diag[t]["nan_trials"] or
           abs(pt[t]["sealed_coverage_nan_as_miss"] - diag[t]["coverage_nan_as_miss"]) > TOL]
    check(checks, "sealed NaN counts and coverage equal the diag-control50 replay", not bad, bad)
    check(checks, "sealed NaN trials sum to the aggregate (98)", sum(pt[t]["sealed_nan_trials"] for t in pt) == ag["sealed_nan_trials"] == 98,
          ag["sealed_nan_trials"])
    check(checks, "fixed arm has 0 NaN trials on every target and in the aggregate",
          all(pt[t]["fixed_nan_trials"] == 0 for t in pt) and ag["fixed_nan_trials"] == 0)
    bad = [t for t in pt if not (pt[t]["trials_whose_interval_changed"] == pt[t]["sealed_nan_trials"] == pt[t]["trials_with_a_sparse_bin"])]
    check(checks, "only the NaN trials changed (changed = sparse-bin = sealed NaN trials per target)",
          not bad and ag["trials_whose_interval_changed"] == ag["sealed_nan_trials"], bad)
    rep, bad = {}, []
    for t in pt:
        d = (pt[t]["fixed_coverage"] - pt[t]["sealed_coverage_nan_as_miss"]) * TRIALS
        rep[t] = int(round(d))
        if abs(d - round(d)) > 1e-6 or not 0 <= round(d) <= pt[t]["sealed_nan_trials"]:
            bad.append(f"{t}: {d}")
    check(checks, "repaired trials that cover: an integer between 0 and the NaN count on every target", not bad, bad)
    check(checks, "repaired trials that cover sum to 85 of 98 (AMENDMENT-1.md)", sum(rep.values()) == 85, sum(rep.values()))
    means = {"sealed_mean_coverage_nan_as_miss": "sealed_coverage_nan_as_miss", "fixed_mean_coverage": "fixed_coverage",
             "fixed_mean_width": "fixed_mean_width"}
    bad = [k for k, v in means.items() if abs(np.mean([pt[t][v] for t in pt]) - ag[k]) > TOL]
    check(checks, "aggregate coverage and width are the means of the per-target values", not bad, bad)
    bad = []
    for t in pt:
        n = pt[t]["sealed_nan_trials"]
        if t not in diag:
            bad.append(f"{t}: not in the diag replay")
        elif n:
            implied = (pt[t]["fixed_mean_width"] * TRIALS - diag[t]["mean_width_finite"] * (TRIALS - n)) / n
            if not 0 < implied <= 1:
                bad.append(f"{t}: {implied:.4f}")
        elif abs(pt[t]["fixed_mean_width"] - diag[t]["mean_width_finite"]) > TOL:
            bad.append(f"{t}: no NaN trial but widths differ")
    check(checks, "implied mean width of the repaired trials lies in (0, 1] given the finite-only replay width", not bad, bad)
    prog = {r["target"]: {k: v for k, v in r.items() if k != "target"} for r in out["progress"]}
    check(checks, "progress.jsonl repeats every per-target record", prog == pt)
    bad = []
    covs, ws = [], []
    for t in pt:
        if t not in mc:
            bad.append(f"{t}: not an evaluation target, no fresh draws")
            continue
        m, p = mc[t], pt[t]["fixed_coverage"]
        tol = 4 * math.sqrt(p * (1 - p) * (1 / m["draws"] + 1 / TRIALS)) + 0.02
        if abs(m["coverage"] - p) > tol:
            bad.append(f"{t} coverage: validator {m['coverage']:.4f} vs run {p:.4f} (tol {tol:.4f})")
        if abs(m["mean_width"] / pt[t]["fixed_mean_width"] - 1) > 0.10:
            bad.append(f"{t} width: validator {m['mean_width']:.4f} vs run {pt[t]['fixed_mean_width']:.4f}")
        covs.append(m["coverage"])
        ws.append(m["mean_width"])
    check(checks, "per target: fresh-draw coverage within 4 SE + 0.02 and mean width within 10% of the fixed arm", not bad, bad[:6])
    nd = sum(mc[t]["draws"] for t in pt if t in mc)
    p = ag["fixed_mean_coverage"]
    tol = 4 * math.sqrt(p * (1 - p) * (1 / nd + 1 / ag["trials"])) + 0.01
    check(checks, "aggregate: fresh-draw coverage within 4 SE + 0.01 and mean width within 5% of the fixed arm",
          abs(np.mean(covs) - p) <= tol and abs(np.mean(ws) / ag["fixed_mean_width"] - 1) <= 0.05,
          f"coverage {np.mean(covs):.4f} vs {p:.4f} (tol {tol:.4f}); width {np.mean(ws):.4f} vs {ag['fixed_mean_width']:.4f}")
    q_run = ag["trials_whose_interval_changed"] / ag["trials"]
    q_mine = sum(mc[t]["sparse_trials"] for t in pt if t in mc) / nd
    tol = 4 * math.sqrt(max(q_run, 1 / nd) * (1 / nd + 1 / ag["trials"]))
    check(checks, "sparse-bin trial rate of the fresh draws within 4 SE of the run's", abs(q_mine - q_run) <= tol,
          f"validator {q_mine:.5f} vs run {q_run:.5f} (tol {tol:.5f})")
    return checks, rep


def seal_checks():
    seal = json.load(open(os.path.join(R, "amendment-1-freeze.json")))
    return [{"name": f"seal amendment-1-freeze.json: {f}", "ok": sha(os.path.join(PKG, f)) == h, "detail": h[:12]}
            for f, h in seal["files"].items()]


def corrupt_tests(ctx, out, mc, data, draws):
    tests = []
    clean_failed = {c["name"] for c in validate(ctx, out, mc)[0] if not c["ok"]}

    def run(name, out2=None, mc2=None):
        ch, _ = validate(ctx, out2 if out2 is not None else out, mc2 if mc2 is not None else mc)
        failed = [c["name"] for c in ch if not c["ok"] and c["name"] not in clean_failed]
        tests.append({"name": name, "rejected": bool(failed), "failed_checks": failed[:4]})

    o = copy.deepcopy(out)
    pt = o["fixed"]["per_target"]
    pt["Post-2"], pt["Post-3"] = pt["Post-3"], pt["Post-2"]
    run("reorder: Post-2 and Post-3 records swapped", out2=o)
    o = copy.deepcopy(out)
    o["fixed"]["per_target"]["RTR-4"]["fixed_coverage"] += 0.002
    run("score change: RTR-4 fixed coverage +0.002", out2=o)
    d2 = {k: dict(v) for k, v in data.items()}
    f = d2["Post-3"]["f"].copy()
    unl = np.isnan(d2["Post-3"]["y"])
    f[unl] = np.minimum(1.0, f[unl] + 0.3)
    d2["Post-3"]["f"] = f
    mc2 = {**mc, **control_mc(d2, ["Post-3"], draws, 21)}
    run("score change: Post-3 unlabeled nli_score +0.3 in the data", mc2=mc2)
    o = copy.deepcopy(out)
    del o["fixed"]["per_target"]["Post-8"]
    run("membership change: Post-8 dropped", out2=o)
    o = copy.deepcopy(out)
    o["fixed"]["per_target"]["RTR-10"] = copy.deepcopy(o["fixed"]["per_target"]["RTR-9"])
    run("membership change: development system RTR-10 added", out2=o)
    o = copy.deepcopy(out)
    r = o["fixed"]["per_target"]["Post-1"]
    r["fixed_coverage"], r["sealed_coverage_nan_as_miss"] = r["sealed_coverage_nan_as_miss"], r["fixed_coverage"]
    run("label flip: Post-1 sealed and fixed coverage swapped", out2=o)
    o = copy.deepcopy(out)
    o["fixed"]["aggregate"]["fixed_nan_trials"] = 1
    run("count change: aggregate fixed NaN trials 0 to 1", out2=o)
    return tests


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ratings")
    ap.add_argument("run_dir")
    ap.add_argument("dest")
    ap.add_argument("--draws", type=int, default=2000)
    a = ap.parse_args()
    if os.path.exists(a.dest):
        raise SystemExit(f"{a.dest} exists; validation records are never overwritten")
    raw = open(a.ratings, "rb").read()
    data = load_ratings(raw)
    pool = sorted(s for s in data if s not in NONRANDOM)
    ctx = {"ratings_sha": sha(raw), "targets": [s for s in pool if s not in DEV],
           "sealed_control": json.load(open(os.path.join(R, "extension-run1", "labeled_per_target.json")))["control"],
           "diag": json.load(open(os.path.join(R, "diag-control50-run1", "control50_nan.json")))["per_target"]}
    run_dir = os.path.abspath(a.run_dir)
    receipt = run_dir.rstrip("/") + ".receipt.json.gz"
    fixed_p, prog_p = os.path.join(run_dir, "control50_fixed.json"), os.path.join(run_dir, "progress.jsonl")
    out = {"fixed": json.load(open(fixed_p)), "progress": [json.loads(x) for x in open(prog_p) if x.strip()],
           "receipt_sha": list(json.load(gzip.open(receipt))["input_sha256"].values())[0] if os.path.exists(receipt) else None}
    mc = control_mc(data, ctx["targets"], a.draws, 21)
    checks, rep = validate(ctx, out, mc)
    checks += seal_checks()
    tests = corrupt_tests(ctx, out, mc, data, a.draws)
    rel = lambda p: os.path.relpath(os.path.abspath(p), PKG)
    ag = out["fixed"]["aggregate"]
    record = {
        "validator": "validate/validate_amendment1.py", "validator_version": 2, "validator_sha256": sha(os.path.abspath(__file__)),
        "changes_from_version_1": ["version 1 (validate/superseded/validate_amendment1.v1.py) did not clip lambda_k; the package's "
                                   "documented estimator (BASELINE_FIDELITY.md Methods) clips it to [0, 1], and version 1 failed the "
                                   "aggregate fresh-draw check (0.8977 against 0.9237). Version 2 clips; nothing else changed."],
        "run_dir": rel(run_dir),
        "inputs": {rel(fixed_p): sha(fixed_p), rel(prog_p): sha(prog_p),
                   **({rel(receipt): sha(receipt)} if os.path.exists(receipt) else {}),
                   "results/extension-run1/labeled_per_target.json": sha(os.path.join(R, "extension-run1", "labeled_per_target.json")),
                   "results/diag-control50-run1/control50_nan.json": sha(os.path.join(R, "diag-control50-run1", "control50_nan.json")),
                   "ratings.csv (cache/datasets/attributed-qa)": ctx["ratings_sha"]},
        "definitions_used": [
            "control: simple random sample of 50 of the target's 1,000 labeled rows; unlabeled pool = the other 3,560 rows; "
            "truth = mean of the 1,000 human labels (PROTOCOL.md Control; AMENDMENT-2.md A1 V1 describes the same draw)",
            "strata: K = 5 equal-frequency bins on the target's nli_score over all 3,610 rows (numpy linear quantiles, "
            "searchsorted side=right)",
            "merge: a bin with fewer than 2 labeled or 2 unlabeled rows joins the nearest kept bin by index, the lower one "
            "on a tie (AMENDMENT-1.md, Run)",
            "estimator: per-stratum PPI++ with lambda_k = cov(Y, f) / ((1 + n_k / N_k) var(f over the stratum)), clipped to [0, 1] "
            "as BASELINE_FIDELITY.md Methods states (version 1 did not clip), "
            "weights (n_k + N_k) / N, normal 95% interval (StratPPI section 4)",
            "tolerances fixed before comparing: identities 1e-9; per-target coverage 4 SE + 0.02 and width 10%; aggregate "
            "coverage 4 SE + 0.01 and width 5%; sparse-bin rate 4 SE",
        ],
        "passed": all(c["ok"] for c in checks) and all(t["rejected"] for t in tests),
        "checks": checks, "corruption_tests": tests,
        "recomputed": {"repaired_trials_that_cover": rep, "repaired_trials_that_cover_total": sum(rep.values()),
                       "fresh_draw_mean_coverage": float(np.mean([mc[t]["coverage"] for t in mc])),
                       "fresh_draw_mean_width": float(np.mean([mc[t]["mean_width"] for t in mc])),
                       "fresh_draw_sparse_trials": int(sum(mc[t]["sparse_trials"] for t in mc)),
                       "run_fixed_mean_coverage": ag["fixed_mean_coverage"], "run_fixed_mean_width": ag["fixed_mean_width"],
                       "per_target_fresh_draws": mc},
        "monte_carlo": {"draws_per_target": a.draws, "seed": 21},
        "not_validated": ["the run's own draws (not recorded in the outputs); the fixed arm is checked through this "
                          "validator's own fresh draws and through identities against the sealed outputs"],
    }
    with open(a.dest, "x") as fh:
        json.dump(record, fh, indent=1)
    print(json.dumps({"passed": record["passed"], "failed": [c for c in checks if not c["ok"]],
                      "corruptions_rejected": sum(t["rejected"] for t in tests), "of": len(tests),
                      "recomputed": {k: v for k, v in record["recomputed"].items() if k != "per_target_fresh_draws"}}, indent=1))


if __name__ == "__main__":
    main()
