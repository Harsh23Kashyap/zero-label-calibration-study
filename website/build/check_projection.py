"""Compare every field in dist/data.json back to claims.json and results/. Exit 1 on any difference."""
import hashlib
import json
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DIST = os.path.join(os.path.dirname(__file__), "..", "dist", "data.json")
RUN = os.path.join(PKG, "results", "extension-run1")
A2 = os.path.join(PKG, "results", "amendment-2-run1")
A3 = os.path.join(PKG, "results", "amendment-3-run1")
A5 = os.path.join(PKG, "results", "amendment-5-run1")
NESTED_CONFIGS = ("matched_fractions", "n300")
IMPLS = ("first", "second", "reference_glide")
SEALED_RULES = ("primary_all_sources_K5", "no_judge_reranked_sources_K5", "all_sources_K10")
FAMILY_RULES = ("family_blocked", "family_blocked_no_reranked")
SUMMARY_KEYS = {"primary_all_sources_K5": "primary", "no_judge_reranked_sources_K5": "no_reranked",
                "family_blocked": "family_blocked", "family_blocked_no_reranked": "family_blocked_no_reranked"}
DESIGNS = ("v1_prod", "v1_indep", "v2_prod", "v2_indep")


def load(path):
    with open(path) as f:
        return json.load(f)


def want_interval(block, b):
    return {"estimate": block["estimate"], "lo": b["lo"], "hi": b["hi"], "width": b["width"], "covers": b["covers"]}


def want_audit(audit, name):
    draws, sim = audit["new_draws"][name], audit["simultaneous_95"]["new_draws_19_systems"][name]
    return {d: {"covered": draws[d]["covered"], "trials": draws[d]["trials"], "coverage": draws[d]["coverage"],
                "lo": sim[d]["lo"], "hi": sim[d]["hi"], "below_nominal": sim[d]["below_nominal"]} for d in DESIGNS}


def want_cell(c):
    return {"covered": c["covered"], "scored": c["scored"], "coverage": c["coverage"], "lo": c["coverage_cp"][0],
            "hi": c["coverage_cp"][1], "mean_width": c["mean_width"]}


def check_amendment5(data, problems):
    """AMENDMENT-5: per-target budget-matched cells, the P2 aggregates and the P3 sweep, against the run's own files."""
    budget = load(os.path.join(A5, "budget_matched.json"))
    sweep = load(os.path.join(A5, "coverage_sweep.json"))
    s5 = load(os.path.join(A5, "summary.json"))
    for t in data["targets"]:
        for m in ("50", "100"):
            pt = budget["by_m"][m]["per_target"][t["name"]]
            want = {"fallback": want_cell(pt["fallback"]["first"]), "budget_matched": want_cell(pt["budget_matched"]["budget_mean"]["first"])}
            if t["budget"][m] != want:
                problems.append(f"{t['name']} m={m}: budget-matched cells differ")
            for k in want:
                c = t["budget"][m][k]
                if abs(c["covered"] / c["scored"] - c["coverage"]) > 1e-12 or not c["lo"] <= c["coverage"] <= c["hi"]:
                    problems.append(f"{t['name']} m={m} {k}: coverage disagrees with its tally or interval")
    for m in ("50", "100"):
        got = data["budget"][m]
        if got["budget_labels"] != budget["by_m"][m]["budget_mean_labels"]:
            problems.append(f"budget m={m}: label budget differs")
        for e in ("first", "paper"):
            src = s5["p2_budget_matched"][m][e]
            if any(got["aggregate"][e][k] != src[k] for k in got["aggregate"][e]) or set(got["aggregate"][e]) - set(src):
                problems.append(f"budget m={m} {e}: aggregate differs")
        # The first implementation's mean coverages are the means of the per-target cells shown on the page.
        fb = sum(t["budget"][m]["fallback"]["coverage"] for t in data["targets"]) / len(data["targets"])
        bm = sum(t["budget"][m]["budget_matched"]["coverage"] for t in data["targets"]) / len(data["targets"])
        agg = got["aggregate"]["first"]
        if abs(fb - agg["mean_coverage_fallback"]) > 1e-9 or abs(bm - agg["mean_coverage_budget_mean"]) > 1e-9:
            problems.append(f"budget m={m}: per-target cells do not average to the sealed aggregate")
    if data["sweep"]["grid"] != sweep["grid"] or data["sweep"]["trials_per_system"] != sweep["trials_per_system"]:
        problems.append("sweep grid or trials differ")
    for e, got in data["sweep"]["estimators"].items():
        src = sweep["by_estimator"][e]
        for row in got["by_n"]:
            p = src["by_n"][str(row["n"])]["pooled"]
            want = {"n": row["n"], **want_cell(p), "nan_intervals": p["nan_intervals"], "glide_skipped_sparse": p["glide_skipped_sparse"], "glide_failed": p["glide_failed"]}
            if row != want:
                problems.append(f"sweep {e} n={row['n']} differs")
        for k in ("smallest_n_pooled_upper_ge_095", "smallest_n_pooled_point_ge_095", "smallest_n_every_system_upper_ge_095"):
            if got[k] != s5["p3_coverage_sweep"][e][k] or got[k] != src[k]:
                problems.append(f"sweep {e} {k} differs")
    if set(data["sweep"]["estimators"]) != {"first", "paper", "glide"}:
        problems.append("sweep estimator set differs")


def main():
    data = load(DIST)
    claims = {c["id"]: c for c in load(os.path.join(PKG, "claims.json"))["claims"]}
    zero = load(os.path.join(RUN, "zero_label_per_target.json"))
    labeled = load(os.path.join(RUN, "labeled_per_target.json"))
    fb = load(os.path.join(A2, "family_blocked.json"))
    audit = load(os.path.join(A2, "stratppi_audit.json"))
    summary = load(os.path.join(A2, "summary.json"))
    nested = load(os.path.join(A3, "nested_audit.json"))
    s3 = load(os.path.join(A3, "summary.json"))
    problems = []

    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data["data_sha256"]:
        problems.append("data_sha256 does not match the data")
    if len(data["claims"]) != len(claims):
        problems.append(f"{len(data['claims'])} claims projected, {len(claims)} in claims.json")
    projected_ids = [c["id"] for c in data["claims"]]
    if len(set(projected_ids)) != len(projected_ids) or set(projected_ids) != set(claims):
        problems.append("projected claim IDs must contain every source claim exactly once")
    for c in data["claims"]:
        src = claims.get(c["id"])
        if not src:
            problems.append(f"claim {c['id']} not in claims.json")
        elif any(src[k] != c[k] for k in ("text", "label", "display_values")):
            problems.append(f"claim {c['id']} differs from claims.json")

    index = {row["target"]: i for i, row in enumerate(zero["primary_all_sources_K5"])}
    cohort = [r["target"] for r in zero["primary_all_sources_K5"] if r["in_evaluation_cohort"]]
    if [t["name"] for t in data["targets"]] != cohort:
        problems.append("target list differs from the evaluation cohort")
    if set(data["rules"]) != set(SEALED_RULES) | set(FAMILY_RULES):
        problems.append("rule set differs")
    for t in data["targets"]:
        i = index[t["name"]]
        if t["truth"] != zero["primary_all_sources_K5"][i]["truth"]:
            problems.append(f"{t['name']}: truth differs")
        if t["judge_reranked"] != ("auto_ais_reranking" in t["name"]):
            problems.append(f"{t['name']}: judge_reranked flag differs")
        if set(t["rules"]) != set(data["rules"]):
            problems.append(f"{t['name']}: rule set differs")
        for rule, got in t["rules"].items():
            if rule in SEALED_RULES:
                src = zero[rule][i]
                n_sources = src["n_sources"]
                want = {m: want_interval(src[m], src[m]["intervals"]["between_t"]) for m in ("strat", "unstrat")}
            else:
                src = next(x for x in fb[rule]["per_target"] if x["target"] == t["name"])
                n_sources = len(src["sources"])
                want = {m: want_interval(src[m], src[m]["between_t"]) for m in ("strat", "unstrat")}
                if src["truth"] != t["truth"]:
                    problems.append(f"{t['name']} {rule}: truth differs between runs")
            if got["n_sources"] != n_sources:
                problems.append(f"{t['name']} {rule}: n_sources differs")
            for method in ("strat", "unstrat"):
                if got[method] != want[method]:
                    problems.append(f"{t['name']} {rule} {method}: interval differs")
                if got[method]["covers"] != (got[method]["lo"] <= t["truth"] <= got[method]["hi"]):
                    problems.append(f"{t['name']} {rule} {method}: covers flag disagrees with the interval")
        c = labeled["control"][t["name"]]["300"]
        if t["control_300"] != {"coverage": c["coverage"], "mean_width": c["mean_width"]}:
            problems.append(f"{t['name']}: control differs")
        for m, got in t["check"].items():
            src = labeled["check_then_act"][t["name"]][m]
            if got != {k: src[k] for k in ("accept_rate", "coverage", "mean_labels")}:
                problems.append(f"{t['name']} m={m}: check-then-act differs")
        if t["audit"] != want_audit(audit, t["name"]):
            problems.append(f"{t['name']}: audit differs")
        for cfg in NESTED_CONFIGS:
            ps = nested[cfg]["implementations"]["reference_glide"]["per_system"][t["name"]]
            if t["nested"][cfg] != {"cov_subset_truth": ps["cov_subset_truth"]["mean"], "cov_population_truth": ps["cov_population_truth"]["mean"]}:
                problems.append(f"{t['name']} {cfg}: nested audit differs")

    if [s["name"] for s in data["audit_systems"]] != list(audit["new_draws"]):
        problems.append("audit system list differs")
    for s in data["audit_systems"]:
        if s["designs"] != want_audit(audit, s["name"]):
            problems.append(f"audit {s['name']}: designs differ")
        if s["in_cohort"] != (s["name"] in summary["evaluation_cohort"]) or s["paper_system"] != (s["name"] in ("RTR-10", "Post-6")):
            problems.append(f"audit {s['name']}: flags differ")
    for rule, key in SUMMARY_KEYS.items():
        for group in ("evaluation_17", "non_reranked_15"):
            src = summary["family_blocked"][key][group]
            if data["pools"][rule][group] != {f: src[f] for f in ("of", "strat_covered", "strat_mean_width", "rms_ratio")}:
                problems.append(f"pool {rule} {group} differs")
    for rule, key in (("primary_all_sources_K5", "primary"), ("no_judge_reranked_sources_K5", "no_reranked"), ("family_blocked", "family_blocked")):
        src = summary["cluster_bootstrap"]
        if data["bootstrap"][rule] != {"B": src["B"], "count17": src[key]["count17_distribution"]}:
            problems.append(f"bootstrap {rule} differs")
        if sum(data["bootstrap"][rule]["count17"].values()) != src["B"]:
            problems.append(f"bootstrap {rule}: counts do not sum to B")
    if data["audit_verdict"] != summary["audit_verdict"]["code"]:
        problems.append("audit verdict differs")
    # AMENDMENT-3: pooled nested coverage, verdicts, score-gap bins and the Post-3 ladder, each against the run's own files.
    if (data["nested"]["subsets"], data["nested"]["draws"]) != (s3["subsets"], s3["draws"]):
        problems.append("nested subsets or draws differ")
    for cfg in NESTED_CONFIGS:
        got = data["nested"]["configs"][cfg]
        for key in ("population_rows", "subset_rows", "n_labels"):
            if got[key] != nested[cfg][key]:
                problems.append(f"nested {cfg} {key} differs")
        for impl in IMPLS:
            p, g = s3["nested_pooled"][cfg][impl], got["implementations"][impl]
            want = {"cov_subset_truth": p["cov_subset_truth"], "cov_population_truth": p["cov_population_truth"],
                    "paired_diff": p["paired_diff_subset_minus_population"], "mean_width": p["mean_width"], "verdict": s3["nested_verdict"][cfg][impl]}
            if g != want:
                problems.append(f"nested {cfg} {impl} differs")
            # The pooled summary and the per-implementation block of nested_audit.json must agree.
            if p["cov_subset_truth"] != nested[cfg]["implementations"][impl]["pooled_19"]["cov_subset_truth"]:
                problems.append(f"nested {cfg} {impl}: summary and nested_audit disagree")
        bins = nested[cfg]["implementations"]["reference_glide"]["by_gap_z_all_systems"]
        want_bins = [{"bin": b, "pairs": v["system_subset_pairs"], "cov_subset_truth": v["cov_subset_truth"], "cov_population_truth": v["cov_population_truth"]} for b, v in bins.items()]
        if got["gap_bins_reference"] != want_bins:
            problems.append(f"nested {cfg} gap bins differ")
        if sum(b["pairs"] for b in got["gap_bins_reference"]) != s3["subsets"] * len(nested[cfg]["implementations"]["reference_glide"]["per_system"]):
            problems.append(f"nested {cfg}: gap-bin pairs do not sum to subsets x systems")
    lad = s3["ladder_post3"]
    if data["ladder"]["trials"] != lad["trials"]:
        problems.append("ladder trials differ")
    for design in ("V1", "V2"):
        d, g = lad[design], data["ladder"]["designs"][design]
        if (g["first"], g["second"], g["gap"], g["discordant"], g["largest_single_toggle"]) != (d["coverage"]["first_impl"], d["coverage"]["second_impl"], d["gap_second_minus_first"], d["discordant_first_vs_second"], d["gap_attribution"]["largest_single_toggle"]):
            problems.append(f"ladder {design} differs")
        for t, tg in g["toggles"].items():
            src = d["single_toggles_from_first"][t]
            if tg != {"setting": src["setting"], "coverage": d["coverage"][src["setting"]], "delta": src["delta"], "discordant": src["discordant_draws"]}:
                problems.append(f"ladder {design} {t} differs")
            if abs(tg["coverage"] - g["first"] - tg["delta"]) > 1e-12:
                problems.append(f"ladder {design} {t}: delta is not the coverage change from the first implementation")
    check_amendment5(data, problems)
    for p in problems:
        print("FAIL", p)
    print("projection check", "FAIL" if problems else "PASS",
          f"({len(data['claims'])} claims, {len(data['targets'])} targets, {len(data['audit_systems'])} audit systems)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
