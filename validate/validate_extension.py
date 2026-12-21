"""Independent validator for the sealed extension run.

Recomputes, from ratings.csv and PROTOCOL.md definitions only, every zero-label estimate, interval and count,
the summary aggregates, the check-then-act identities and accept rates (fresh Monte Carlo draws), and the
input and seal hashes. Then plants corruptions and requires each one to be rejected.
It imports nothing from src/ or scripts/.

Usage: <venv python> validate/validate_extension.py <ratings.csv> <run_dir> <out.json>
"""
import copy
import csv
import hashlib
import gzip
import json
import math
import os
import sys

import numpy as np
from scipy import stats

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
RATINGS_SHA = "fc534f1c812ed11b689550714cf5f1481d2a5f4179e6960882a7aee02e9f6d56"  # environment/README.md
DEV = ("RTR-10", "Post-6")
RERANKED = ("Post+auto_ais_reranking", "RTR+auto_ais_reranking")
NONRANDOM = ("RTR-1", "RTR-3", "RTR-5", "RTR-7")
CONFIGS = {"primary_all_sources_K5": (5, False), "no_judge_reranked_sources_K5": (5, True), "all_sources_K10": (10, False)}
TOL = 1e-9
Z = stats.norm.ppf(0.975)


def sha(path_or_bytes):
    h = hashlib.sha256()
    if isinstance(path_or_bytes, bytes):
        h.update(path_or_bytes)
    else:
        with open(path_or_bytes, "rb") as fh:
            for block in iter(lambda: fh.read(1 << 20), b""):
                h.update(block)
    return h.hexdigest()


def load_ratings(raw):
    csv.field_size_limit(10 ** 9)
    systems = {}
    for r in csv.DictReader(raw.decode("utf-8").splitlines(keepends=True)):
        d = systems.setdefault(r["system_name"], {"q": [], "f": [], "y": [], "a": []})
        d["q"].append(r["question"])
        d["f"].append(float(r["nli_score"]))
        d["a"].append(r["auto_ais"])
        d["y"].append({"Y": 1.0, "N": 0.0, "-": np.nan}[r["human_rating"]])
    return {k: {"q": v["q"], "f": np.array(v["f"]), "y": np.array(v["y"]), "a": v["a"]} for k, v in systems.items()}


def wilson(k, n):
    p = k / n
    den = 1 + Z ** 2 / n
    c = (p + Z ** 2 / (2 * n)) / den
    h = Z * math.sqrt(p * (1 - p) / n + Z ** 2 / (4 * n * n)) / den
    return c - h, c + h


class Recompute:
    """Zero-label transfer estimates written from the PROTOCOL.md Methods section."""

    def __init__(self, data):
        self.data = data
        self.lab = {s: ~np.isnan(d["y"]) for s, d in data.items()}

    def edges(self, t, K):
        return np.quantile(self.data[t]["f"], np.linspace(0, 1, K + 1)[1:-1])

    def deltas(self, edges, sources, K):
        num, den, sq = np.zeros(K), np.zeros(K), np.zeros(K)
        for s in sources:
            m = self.lab[s]
            r = self.data[s]["y"][m] - self.data[s]["f"][m]
            b = np.searchsorted(edges, self.data[s]["f"][m], side="right")
            np.add.at(num, b, r)
            np.add.at(den, b, 1)
            np.add.at(sq, b, r * r)
        delta = np.where(den > 0, num / np.maximum(den, 1), 0.0)
        var = np.where(den > 1, (sq - den * delta ** 2) / np.maximum(den - 1, 1), 0.0)
        return delta, den, var

    def strat(self, t, sources, K):
        e = self.edges(t, K)
        m = self.lab[t]
        fl = self.data[t]["f"][m]
        b = np.searchsorted(e, fl, side="right")
        w = np.array([np.mean(b == k) for k in range(K)])
        delta, den, var = self.deltas(e, sources, K)
        est = fl.mean() + float(w @ delta)
        se = math.sqrt(float(np.sum(np.where(den > 0, w ** 2 * var / np.maximum(den, 1), 0.0))))
        return est, se, int(np.sum(den == 0))

    def unstrat(self, t, sources):
        r = np.concatenate([self.data[s]["y"][self.lab[s]] - self.data[s]["f"][self.lab[s]] for s in sources])
        est = self.data[t]["f"][self.lab[t]].mean() + r.mean()
        return est, r.std(ddof=1) / math.sqrt(len(r))

    def truth(self, t):
        return float(self.data[t]["y"][self.lab[t]].mean())

    def target(self, t, sources, K):
        S = len(sources)
        out = {}
        for kind in ("strat", "unstrat"):
            f = (lambda x, src: self.strat(x, src, K)[:2]) if kind == "strat" else self.unstrat
            est, se = f(t, sources)
            inner = np.array([f(s, [u for u in sources if u != s])[0] - self.truth(s) for s in sources])
            rms = float(np.sqrt(np.mean(inner ** 2)))
            h_t = stats.t.ppf(0.975, S) * rms
            h_r = float(np.max(np.abs(inner)))
            out[kind] = {"estimate": est, "error": est - self.truth(t), "inner_rms": rms,
                         "intervals": {"naive": (est - Z * se, est + Z * se), "between_t": (est - h_t, est + h_t),
                                       "rank_max": (est - h_r, est + h_r)}}
        return out


def accept_rates(data, rc, targets, m, draws, seed):
    """Fresh draws (own RNG): share of m-row samples whose residual z-test against g = f + Delta(bin) accepts."""
    rng = np.random.default_rng(seed)
    pool = sorted(rc.data)
    out = {}
    for t in targets:
        srcs = [s for s in pool if s != t]
        e = rc.edges(t, 5)
        delta, _, _ = rc.deltas(e, srcs, 5)
        msk = rc.lab[t]
        f = data[t]["f"][msk]
        g = f + delta[np.searchsorted(e, f, side="right")]
        r = data[t]["y"][msk] - g
        idx = np.argsort(rng.random((draws, len(r))), axis=1)[:, :m]
        rs = r[idx]
        z = rs.mean(1) / (rs.std(1, ddof=1) / math.sqrt(m))
        out[t] = float(np.mean(np.abs(z) <= 1.96))
    return out


def boot_ratio(se, ue, seed, B=10000):
    rng = np.random.default_rng(seed)
    i = rng.integers(0, len(se), (B, len(se)))
    r = np.sqrt((se[i] ** 2).mean(1)) / np.sqrt((ue[i] ** 2).mean(1))
    return np.quantile(r, [0.025, 0.975])


def boot_mean(x, seed, B=10000):
    rng = np.random.default_rng(seed)
    i = rng.integers(0, len(x), (B, len(x)))
    return np.quantile(x[i].mean(1), [0.025, 0.975])


def close(a, b, tol=TOL):
    if a is None or b is None:
        return False
    if isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b):
        return True
    return abs(a - b) <= tol


def validate(raw, data, out, mc):
    checks = []

    def ck(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    summ, zl, lab = out["summary.json"], out["zero_label_per_target.json"], out["labeled_per_target.json"]
    h = sha(raw)
    ck("ratings.csv sha256 equals environment/README.md", h == RATINGS_SHA, h)
    rec_sha = out.get("_receipt_input_sha")
    ck("receipt input hash equals ratings.csv", rec_sha == h, str(rec_sha))

    # data identities
    ck("23 systems x 3,610 rows", len(data) == 23 and all(len(d["f"]) == 3610 for d in data.values()))
    nlab = {s: int((~np.isnan(d["y"])).sum()) for s, d in data.items()}
    ck("21,189 human labels in total", sum(nlab.values()) == 21189, str(sum(nlab.values())))
    pool = sorted(s for s in data if s not in NONRANDOM)
    ck("19 randomly labeled systems have exactly 1,000 labels", len(pool) == 19 and all(nlab[s] == 1000 for s in pool))
    ck("4 excluded systems are the ones with other label counts",
       sorted(nlab[s] for s in NONRANDOM) == [301, 573, 606, 709], str({s: nlab[s] for s in NONRANDOM}))
    qsets = {s: frozenset(q for q, y in zip(data[s]["q"], data[s]["y"]) if not np.isnan(y)) for s in pool}
    ck("19 systems share one labeled question set", len(set(qsets.values())) == 1)
    ck("AutoAIS equals nli_score > 0.5 on every row of the 19 systems",
       all(all((a == "Y") == (f > 0.5) for a, f in zip(data[s]["a"], data[s]["f"])) for s in pool))

    # cohorts
    evaluation = [s for s in pool if s not in DEV]
    ck("summary pool is the 19 systems", sorted(summ["pool"]) == pool)
    ck("evaluation cohort is the pool minus RTR-10 and Post-6", sorted(summ["evaluation_cohort"]) == evaluation and len(evaluation) == 17)
    ck("trials, seeds, bootstrap size as sealed", summ["trials"] == 1000 and summ["seeds"] == [0, 1, 2, 3, 4] and summ["boot"] == 10000)

    rc = Recompute(data)
    recomputed = {}
    for cfg, (K, drop) in CONFIGS.items():
        recs = zl[cfg]
        by = {r["target"]: r for r in recs}
        ck(f"{cfg}: one record per pool system", sorted(by) == pool and len(recs) == 19)
        bad, empty_bins = [], 0
        mine = {}
        for t in pool:
            r = by.get(t)
            if r is None:
                bad.append(f"{t}: missing")
                continue
            srcs = sorted(s for s in pool if s != t and not (drop and s in RERANKED))
            if sorted(r["sources"]) != srcs or r["n_sources"] != len(srcs):
                bad.append(f"{t}: sources")
            if not close(r["truth"], rc.truth(t)):
                bad.append(f"{t}: truth {r['truth']} vs {rc.truth(t)}")
            if r["in_evaluation_cohort"] != (t in evaluation):
                bad.append(f"{t}: cohort flag")
            empty_bins += rc.strat(t, srcs, K)[2]
            m = rc.target(t, srcs, K)
            mine[t] = m
            for kind in ("strat", "unstrat"):
                for fld in ("estimate", "error", "inner_rms"):
                    if not close(r[kind][fld], m[kind][fld]):
                        bad.append(f"{t} {kind} {fld}: {r[kind][fld]} vs {m[kind][fld]}")
                if not close(r[kind]["error"], r[kind]["estimate"] - r["truth"]):
                    bad.append(f"{t} {kind}: error != estimate - truth")
                for iv, (lo, hi) in m[kind]["intervals"].items():
                    g = r[kind]["intervals"][iv]
                    if not (close(g["lo"], lo) and close(g["hi"], hi) and close(g["width"], g["hi"] - g["lo"])):
                        bad.append(f"{t} {kind} {iv}: [{g['lo']}, {g['hi']}] vs [{lo}, {hi}]")
                    if g["covers"] != (g["lo"] <= r["truth"] <= g["hi"]):
                        bad.append(f"{t} {kind} {iv}: covers flag")
                    if not g["lo"] <= r[kind]["estimate"] <= g["hi"]:
                        bad.append(f"{t} {kind} {iv}: estimate outside interval")
        ck(f"{cfg}: every estimate, error, inner RMS and interval recomputed exactly", not bad, "; ".join(bad[:6]))
        ck(f"{cfg}: no source bin without labeled rows", empty_bins == 0, str(empty_bins))

        s = summ[cfg]
        agg_bad = []
        rec_cfg = {}
        for kind in ("strat", "unstrat"):
            for iv in ("naive", "between_t", "rank_max"):
                cov = [lo <= rc.truth(t) <= hi for t in evaluation for lo, hi in [mine[t][kind]["intervals"][iv]]]
                wid = [hi - lo for t in evaluation for lo, hi in [mine[t][kind]["intervals"][iv]]]
                k = int(sum(cov))
                wl, wh = wilson(k, 17)
                g = s[f"{kind}_{iv}"]
                rec_cfg[f"{kind}_{iv}"] = {"covered": k, "of": 17, "mean_width": float(np.mean(wid))}
                if not (g["covered"] == k and g["of"] == 17 and close(g["rate"], k / 17) and close(g["wilson_lo"], wl)
                        and close(g["wilson_hi"], wh) and close(g["mean_width"], float(np.mean(wid))) and close(g["max_width"], float(np.max(wid)))):
                    agg_bad.append(f"{kind}_{iv}: {g['covered']}/{g['of']} vs {k}/17")
        se = np.array([mine[t]["strat"]["error"] for t in evaluation])
        ue = np.array([mine[t]["unstrat"]["error"] for t in evaluation])
        rs, ru = float(np.sqrt(np.mean(se ** 2))), float(np.sqrt(np.mean(ue ** 2)))
        if not (close(s["rms_error"]["strat"], rs) and close(s["rms_error"]["unstrat"], ru)):
            agg_bad.append("rms_error")
        for seed in range(5):
            g = s["rms_ratio_strat_over_unstrat"][f"seed{seed}"]
            lo, hi = boot_ratio(se, ue, 1000 + seed)
            if not close(g["point"], rs / ru) or abs(g["lo"] - lo) > 0.02 or abs(g["hi"] - hi) > 0.02:
                agg_bad.append(f"ratio seed{seed}: [{g['lo']:.3f}, {g['hi']:.3f}] vs own bootstrap [{lo:.3f}, {hi:.3f}]")
        for t in pool:
            g = s["signed_error_all19"][t]
            if not (close(g["strat"], mine[t]["strat"]["error"]) and close(g["unstrat"], mine[t]["unstrat"]["error"])):
                agg_bad.append(f"signed error {t}")
        ck(f"{cfg}: coverage counts, Wilson bounds, widths, RMS and signed errors match", not agg_bad, "; ".join(agg_bad[:6]))
        rec_cfg["rms_ratio_point"] = rs / ru
        rec_cfg["rms_ratio_own_bootstrap_seed0"] = [float(x) for x in boot_ratio(se, ue, 1000)]
        recomputed[cfg] = rec_cfg
        if cfg == "primary_all_sources_K5":
            sig = sorted(pool, key=lambda t: -mine[t]["strat"]["error"])
            recomputed["h_goodhart_top2"] = sig[:2]
            recomputed["strat_errors_top3"] = {t: mine[t]["strat"]["error"] for t in sig[:3]}
            primary_widths = {t: mine[t]["strat"]["intervals"]["between_t"] for t in evaluation}
            zl_cover = {t: mine[t]["strat"]["intervals"]["between_t"][0] <= rc.truth(t) <= mine[t]["strat"]["intervals"]["between_t"][1] for t in evaluation}

    prim = recomputed["primary_all_sources_K5"]["strat_between_t"]["covered"]
    ck("primary endpoint: stratified between-system t interval covers 16 of 17", prim == 16 and summ["primary_all_sources_K5"]["strat_between_t"]["covered"] == prim, str(prim))
    ck("H-goodhart: the two judge-reranked systems have the two largest signed stratified errors, both positive",
       sorted(recomputed["h_goodhart_top2"]) == sorted(RERANKED) and min(recomputed["strat_errors_top3"][t] for t in RERANKED) > 0)

    # labeled part: control
    cbad = []
    for n in ("50", "300"):
        covs, wids = [], []
        for t in evaluation:
            g = lab["control"][t][n]
            ps = g["per_seed"]
            if len(ps) != 5 or any(p["n"] != int(n) or p["trials"] != 1000 for p in ps):
                cbad.append(f"{t} n={n}: per-seed shape")
            if not close(g["coverage"], float(np.mean([p["coverage"] for p in ps]))):
                cbad.append(f"{t} n={n}: coverage mean")
            if not close(g["mean_width"], float(np.mean([p["mean_width"] for p in ps]))):
                cbad.append(f"{t} n={n}: width mean")
            if any(abs(p["coverage"] * 1000 - round(p["coverage"] * 1000)) > 1e-6 for p in ps):
                cbad.append(f"{t} n={n}: coverage not k/1000")
            covs.append(g["coverage"])
            wids.append(g["mean_width"])
        sc = summ["control"][n]
        if not (close(sc["mean_coverage"], float(np.mean(covs))) and close(sc["min_coverage"], float(np.min(covs)))
                and close(sc["mean_width"], float(np.mean(wids)))):
            cbad.append(f"summary control n={n}")
    nan50 = sum(math.isnan(lab["control"][t]["50"]["mean_width"]) for t in evaluation)
    nan300 = sum(math.isnan(lab["control"][t]["300"]["mean_width"]) for t in evaluation)
    ck("control aggregates match their per-seed values", not cbad, "; ".join(cbad[:6]))
    ck("control NaN widths only at n = 50 (AMENDMENT-1)", nan300 == 0 and math.isnan(summ["control"]["50"]["mean_width"]), f"n=50 targets with NaN mean width: {nan50}; n=300: {nan300}")

    # labeled part: check-then-act
    tbad = []
    for m in ("50", "100"):
        mi = int(m)
        covs, labs, wids = [], [], []
        for t in evaluation:
            g = lab["check_then_act"][t][m]
            ps = g["per_seed"]
            for p in ps:
                if p["m"] != mi or p["trials"] != 1000:
                    tbad.append(f"{t} m={m}: shape")
                if not close(p["mean_labels"], mi + (1 - p["accept_rate"]) * (300 - mi), 1e-6):
                    tbad.append(f"{t} m={m}: labels != m + (1 - accept) x (300 - m)")
                if zl_cover[t] and p["coverage"] < p["accept_rate"] - 1e-9:
                    tbad.append(f"{t} m={m}: coverage below accept rate although the zero-label interval covers")
                if not zl_cover[t] and p["coverage"] > 1 - p["accept_rate"] + 1e-9:
                    tbad.append(f"{t} m={m}: coverage above fallback share although the zero-label interval misses")
            for fld in ("coverage", "accept_rate", "mean_width", "mean_labels"):
                if not close(g[fld], float(np.mean([p[fld] for p in ps]))):
                    tbad.append(f"{t} m={m}: {fld} mean")
            k = round(g["coverage"] * 5000)
            wl, wh = wilson(k, 5000)
            if not (close(g["coverage_wilson"][0], wl) and close(g["coverage_wilson"][1], wh)):
                tbad.append(f"{t} m={m}: Wilson")
            if not close(summ["check_then_act"][m]["accept_rate"][t], g["accept_rate"]):
                tbad.append(f"{t} m={m}: summary accept rate")
            covs.append(g["coverage"])
            labs.append(g["mean_labels"])
            wids.append(g["mean_width"])
        sc = summ["check_then_act"][m]
        imin = int(np.argmin(covs))
        lo, hi = boot_mean(np.array(covs), 2000)
        if not (close(sc["mean_coverage"]["point"], float(np.mean(covs))) and sc["min_coverage"]["target"] == evaluation[imin]
                and close(sc["min_coverage"]["coverage"], covs[imin]) and close(sc["mean_labels"], float(np.mean(labs)))
                and close(sc["mean_width"], float(np.mean(wids)))):
            tbad.append(f"summary check-then-act m={m}")
        if abs(sc["mean_coverage"]["lo"] - lo) > 0.01 or abs(sc["mean_coverage"]["hi"] - hi) > 0.01:
            tbad.append(f"m={m}: mean coverage bootstrap [{sc['mean_coverage']['lo']:.4f}, {sc['mean_coverage']['hi']:.4f}] vs own [{lo:.4f}, {hi:.4f}]")
        recomputed[f"check_then_act_{m}"] = {"mean_coverage": float(np.mean(covs)), "min_target": evaluation[imin],
                                             "min_coverage": covs[imin], "own_bootstrap": [float(lo), float(hi)]}
    ck("check-then-act per-seed identities, aggregates and summary match", not tbad, "; ".join(tbad[:6]))

    mcbad = []
    for m in ("50", "100"):
        for t in evaluation:
            p = lab["check_then_act"][t][m]["accept_rate"]
            q = mc[m][t]
            tol = 4 * math.sqrt(max(p * (1 - p), 1e-4) * (1 / 5000 + 1 / mc["draws"]))
            if abs(p - q) > tol:
                mcbad.append(f"{t} m={m}: reported {p:.4f}, fresh draws {q:.4f}, tolerance {tol:.4f}")
    key = "Post+auto_ais_reranking"
    ck("accept rates reproduced from fresh raw draws (all 17 targets, m = 50 and 100, 4-sigma tolerance)", not mcbad, "; ".join(mcbad[:6]))
    ck("Post+auto_ais_reranking m = 50 accept rate from raw draws", abs(lab["check_then_act"][key]["50"]["accept_rate"] - mc["50"][key]) <= 0.03,
       f"reported {lab['check_then_act'][key]['50']['accept_rate']:.4f}, fresh {mc['50'][key]:.4f}")
    recomputed["accept_rate_fresh_draws"] = {"Post+auto_ais_reranking_m50": mc["50"][key], "Post+auto_ais_reranking_m100": mc["100"][key]}

    # labels-equivalent
    le = summ["labels_equivalent_stratppi"]
    nq = {t: 300 * (lab["control"][t]["300"]["mean_width"] / (primary_widths[t][1] - primary_widths[t][0])) ** 2 for t in evaluation}
    lb = [t for t in evaluation if not close(le["per_target"][t], nq[t], 1e-6)]
    lo, hi = boot_mean(np.array([nq[t] for t in evaluation]), 3000)
    ck("labels-equivalent per target and mean recomputed", not lb and close(le["mean"], float(np.mean(list(nq.values()))), 1e-6)
       and abs(le["bootstrap"]["lo"] - lo) < 5 and abs(le["bootstrap"]["hi"] - hi) < 8,
       f"mean {np.mean(list(nq.values())):.2f}; own bootstrap {lo:.1f} to {hi:.1f}; mismatched {lb}")
    recomputed["labels_equivalent_mean"] = float(np.mean(list(nq.values())))
    recomputed["primary_endpoint"] = prim
    return checks, recomputed


def seal_checks():
    out = []
    seal = json.load(open(os.path.join(PKG, "results", "freeze.json")))
    for f, h in seal["files"].items():
        got = sha(os.path.join(PKG, f))
        out.append({"name": f"seal hash {f}", "ok": got == h, "detail": got})
    return out


def corrupt_tests(raw, data, out, mc):
    tests = []

    def run(name, raw2=None, data2=None, out2=None):
        ch, _ = validate(raw2 if raw2 is not None else raw, data2 if data2 is not None else data, out2 if out2 is not None else out, mc)
        failed = [c["name"] for c in ch if not c["ok"]]
        tests.append({"name": name, "rejected": bool(failed), "failed_checks": failed[:4]})

    o = copy.deepcopy(out)
    recs = o["zero_label_per_target.json"]["primary_all_sources_K5"]
    recs[0]["target"], recs[1]["target"] = recs[1]["target"], recs[0]["target"]
    run("reorder: swap the target names of two primary records", out2=o)

    lines = raw.decode("utf-8")
    header, body = lines.split("\n", 1)
    rows = list(csv.reader(body.splitlines(keepends=True)))
    import io
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(next(csv.reader([header])))
    w.writerows(rows[::-1])
    run("reorder: ratings.csv rows reversed", raw2=buf.getvalue().encode("utf-8"))

    d2 = {k: dict(v) for k, v in data.items()}
    d2["Post-3"] = dict(d2["Post-3"])
    lab = np.flatnonzero(~np.isnan(d2["Post-3"]["y"]))
    yy = d2["Post-3"]["y"].copy()
    yy[lab] = np.roll(yy[lab], 1)
    ff = d2["Post-3"]["f"].copy()
    d2["Post-3"]["y"] = yy
    run("reorder: Post-3 human labels shifted by one labeled row against their scores", data2=d2)

    o = copy.deepcopy(out)
    o["zero_label_per_target.json"]["primary_all_sources_K5"][3]["strat"]["estimate"] += 1e-4
    run("score change: one stratified estimate +0.0001", out2=o)

    d2 = {k: dict(v) for k, v in data.items()}
    ff = d2["RTR-4"]["f"].copy()
    i = int(np.flatnonzero(~np.isnan(d2["RTR-4"]["y"]))[0])
    ff[i] = min(1.0, ff[i] + 0.3)
    d2["RTR-4"]["f"] = ff
    run("score change: one RTR-4 nli_score +0.3 in the data", data2=d2)

    o = copy.deepcopy(out)
    o["labeled_per_target.json"]["check_then_act"]["Post+auto_ais_reranking"]["50"]["accept_rate"] = 0.30
    run("score change: Post+auto_ais_reranking m = 50 accept rate 0.3468 to 0.30", out2=o)

    o = copy.deepcopy(out)
    o["summary.json"]["evaluation_cohort"] = sorted(o["summary.json"]["evaluation_cohort"] + ["RTR-10"])
    run("membership change: RTR-10 added to the evaluation cohort", out2=o)

    o = copy.deepcopy(out)
    o["zero_label_per_target.json"]["primary_all_sources_K5"][5]["sources"].pop()
    run("membership change: one source dropped from a target's source list", out2=o)

    d2 = {k: dict(v) for k, v in data.items()}
    yy = d2["Post-7"]["y"].copy()
    j = int(np.flatnonzero(~np.isnan(yy))[0])
    yy[j] = 1.0 - yy[j]
    d2["Post-7"]["y"] = yy
    run("label flip: one Post-7 human label flipped in the data", data2=d2)

    o = copy.deepcopy(out)
    iv = o["zero_label_per_target.json"]["primary_all_sources_K5"][1]["strat"]["intervals"]["between_t"]
    iv["covers"] = not iv["covers"]
    run("label flip: covers flag of Post+auto_ais_reranking primary interval", out2=o)

    o = copy.deepcopy(out)
    o["summary.json"]["primary_all_sources_K5"]["strat_between_t"]["covered"] = 17
    run("count change: primary count 16 to 17 in summary.json", out2=o)
    return tests


def main():
    ratings, run_dir, dest = sys.argv[1], sys.argv[2], sys.argv[3]
    if os.path.exists(dest):
        raise SystemExit(f"{dest} exists; validation records are never overwritten")
    raw = open(ratings, "rb").read()
    data = load_ratings(raw)
    names = ("summary.json", "zero_label_per_target.json", "labeled_per_target.json")
    out = {n: json.load(open(os.path.join(run_dir, n))) for n in names}
    receipt = os.path.join(os.path.dirname(run_dir), os.path.basename(run_dir.rstrip("/")) + ".receipt.json.gz")
    out["_receipt_input_sha"] = list(json.load(gzip.open(receipt))["input_sha256"].values())[0]
    rc = Recompute(data)
    evaluation = [s for s in sorted(data) if s not in NONRANDOM + DEV]
    draws = 20000
    mc = {"draws": draws, "50": accept_rates(data, rc, evaluation, 50, draws, 7), "100": accept_rates(data, rc, evaluation, 100, draws, 8)}
    checks, recomputed = validate(raw, data, out, mc)
    checks += seal_checks()
    tests = corrupt_tests(raw, data, out, mc)
    rel = lambda p: os.path.relpath(os.path.abspath(p), PKG)
    record = {
        "validator": "validate/validate_extension.py",
        "run_dir": rel(run_dir),
        "inputs": {**{rel(os.path.join(run_dir, n)): sha(os.path.join(run_dir, n)) for n in names},
                   rel(receipt): sha(receipt), "ratings.csv (cache/datasets/attributed-qa)": sha(raw)},
        "definitions_used": [
            "f = nli_score; Y = 1 for human 'Y', 0 for 'N'; theta_t = mean Y over the target's 1,000 labeled rows (PROTOCOL Evaluation cohort)",
            "bin edges = numpy default (linear) quantiles at k/K of the target's nli_score over its 3,610 rows; a row goes to bin searchsorted(edges, f, side=right)",
            "mean f_t is taken over the target's labeled rows, matching the estimand; the protocol text does not name the rows, and the all-row reading misses by about 0.003",
            "naive interval: estimate +/- 1.96 x sqrt(sum_k w_k^2 var_k / n_k) (stratified) or 1.96 x sd/sqrt(N) of pooled source residuals (unstratified), ddof = 1",
            "between-system t: t(0.975, df = number of sources) x RMS of leave-one-out errors among the sources; rank: max absolute inner error",
            "accept rate: fresh draws with this validator's own RNG, m rows without replacement from the 1,000 labeled rows, |mean r / (sd r / sqrt m)| <= 1.96, ddof = 1",
            "bootstrap bounds (RMS ratio, mean coverage, labels-equivalent) are recomputed with this validator's own seeds and compared with a tolerance, not exactly",
        ],
        "passed": all(c["ok"] for c in checks) and all(t["rejected"] for t in tests),
        "checks": checks,
        "corruption_tests": tests,
        "recomputed": recomputed,
        "monte_carlo": {"draws_per_target": draws, "seeds": {"m50": 7, "m100": 8}},
        "not_validated": [
            "the within-system StratPPI fallback intervals and control coverage values themselves (only their aggregation, identities and k/1000 form)",
            "per-trial NaN counts of the n = 50 control (AMENDMENT-1 diagnostic); only the NaN pattern of the seed means is checked",
        ],
    }
    with open(dest, "x") as fh:
        json.dump(record, fh, indent=1)
    print(json.dumps({"passed": record["passed"], "failed": [c for c in checks if not c["ok"]],
                      "corruptions_rejected": sum(t["rejected"] for t in tests), "of": len(tests),
                      "recomputed": recomputed}, indent=1, default=str))


if __name__ == "__main__":
    main()
