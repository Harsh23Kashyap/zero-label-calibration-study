"""Write public/data.json from validated results only. Fails if a validation did not pass or its input hash changed."""
import hashlib
import json
import os

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "data.json")
RUN = "results/extension-run1"
A2 = "results/amendment-2-run1"
A3 = "results/amendment-3-run1"
A5 = "results/amendment-5-run1"
# A local dataset path can be supplied without copying raw ratings into the source release.
DEFAULT_DATASET = os.path.join(PKG, "..", "..", "cache", "datasets", "attributed-qa", "ratings.csv")
DATASET = os.path.abspath(os.environ.get("AQA_RATINGS_CSV", DEFAULT_DATASET))
if "AQA_RATINGS_CSV" in os.environ and not os.path.isfile(DATASET):
    raise FileNotFoundError("AQA_RATINGS_CSV must name an existing ratings.csv file")
# Each record that the projected data rests on, with the run it validates.
REQUIRED = {"extension-validation.json": RUN, "amendment-2-v2-validation.json": A2, "amendment-3-v2-validation.json": A3,
            "amendment-5-run1-v2-validation.json": A5}
# Source rules: the first three from the sealed run, the two family-blocked ones from AMENDMENT-2.
RULES = {
    "primary_all_sources_K5": "all 18 other systems, five NLI-score bins",
    "no_judge_reranked_sources_K5": "sources without the two judge-reranked systems, five bins",
    "family_blocked": "family-blocked: no Post source for a Post target, no RTR source for an RTR target, five bins",
    "family_blocked_no_reranked": "family-blocked and without the two judge-reranked systems, five bins",
    "all_sources_K10": "all 18 other systems, ten bins",
}
FAMILY_RULES = {"family_blocked": "family_blocked", "family_blocked_no_reranked": "family_blocked_no_reranked"}
SUMMARY_RULES = {"primary": "primary_all_sources_K5", "no_reranked": "no_judge_reranked_sources_K5",
                 "family_blocked": "family_blocked", "family_blocked_no_reranked": "family_blocked_no_reranked"}
DESIGNS = ("v1_prod", "v1_indep", "v2_prod", "v2_indep")
PAPER_SYSTEMS = ("RTR-10", "Post-6")
# AMENDMENT-3: the paired nested audit has two configurations and three implementations; the reference is GLIDE.
NESTED_CONFIGS = ("matched_fractions", "n300")
IMPLS = ("first", "second", "reference_glide")
TOGGLES = ("weights", "clip", "edges")
# AMENDMENT-5: the budget-matched comparison (check sizes 50 and 100) and the matched-truth coverage sweep.
CHECK_SIZES = ("50", "100")
SWEEP_ESTIMATORS = ("first", "paper", "glide")
AGG_KEYS = ("mean_coverage_fallback", "mean_coverage_budget_mean", "mean_coverage_budget_target", "paired_diff_mean",
            "paired_diff_interval_trial_randomness", "mean_width_fallback", "mean_width_budget_mean",
            "width_ratio_fallback_over_budget", "worst_fallback", "worst_budget_mean", "verdict")


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def load(rel):
    with open(os.path.join(PKG, rel)) as f:
        return json.load(f)


def check_input(rel, digest):
    actual = sha256(os.path.join(PKG, rel))
    if actual == digest:
        return
    # Publication receipts have relative paths. They are copies, not original execution seals.
    provenance = load("RECEIPT_COPY_PROVENANCE.json")
    assert provenance["schema"] == 1 and provenance["scope"] == "publication-receipt-path-substitutions"
    assert rel.startswith("results/") and rel.endswith(".receipt.json.gz"), f"unexpected changed input: {rel}"
    pair = provenance["files"][rel]
    assert pair["original_sha256"] == digest and pair["release_sha256"] == actual, f"receipt publication copy changed: {rel}"
    print(f"verified path-redacted receipt copy: {rel}; original execution bytes remain private")


def check_record(name):
    rec = load(os.path.join("results", name))
    assert rec["passed"] is True, f"{name} did not pass"
    assert rec["corruption_tests"] and all(t["rejected"] for t in rec["corruption_tests"]), f"{name}: a planted corruption was accepted"
    # The AMENDMENT-3 records name the ratings and the validator by hash instead of an inputs map.
    inputs = rec.get("inputs") or {"ratings.csv": rec["ratings_sha256"], rec["validator"]: rec["validator_sha256"]}
    for rel, digest in inputs.items():
        if rel.startswith("ratings.csv"):
            if os.path.exists(DATASET):
                assert sha256(DATASET) == digest, f"ratings.csv changed after {name}"
            else:
                print(f"note: ratings.csv not on this machine, its hash for {name} was not rechecked")
            continue
        check_input(rel, digest)
    return rec


def check_validations():
    """Every validation record passed, except those the disposition file lists as superseded by one that passed."""
    superseded = {s["record"]: s["superseded_by"] for s in load("results/validation-disposition.json")["superseded"]}
    names = sorted(f for f in os.listdir(os.path.join(PKG, "results")) if f.endswith("-validation.json"))
    assert names, "no validation results"
    used = []
    for name in names:
        if name in superseded:
            assert superseded[name] in names, f"{name} is superseded by a missing record"
            continue
        check_record(name)
        used.append(name)
    for name, run in REQUIRED.items():
        assert name in used, f"{name} is missing or superseded"
        assert load(os.path.join("results", name))["run_dir"].rstrip("/").endswith(run.split("/")[-1]), f"{name} does not validate {run}"
    assert load("results/rerun.json")["matched"] is True, "clean rerun did not match"
    assert load("results/rerun-amendment-2.json")["matched"] is True, "AMENDMENT-2 clean rerun did not match"
    assert load("results/rerun-amendment-3.v2.json")["matched"] is True, "AMENDMENT-3 clean rerun did not match"
    assert load("results/rerun-amendment-5.json")["matched"] is True, "AMENDMENT-5 clean rerun did not match"
    return used


def interval(estimate, b):
    return {"estimate": estimate, "lo": b["lo"], "hi": b["hi"], "width": b["width"], "covers": b["covers"]}


def family(name):
    return "Post" if name.startswith("Post") else "RTR" if name.startswith("RTR") else "other"


def cell(c):
    """One tally from AMENDMENT-5: coverage with its Clopper-Pearson interval and the mean width."""
    return {"covered": c["covered"], "scored": c["scored"], "coverage": c["coverage"], "lo": c["coverage_cp"][0],
            "hi": c["coverage_cp"][1], "mean_width": c["mean_width"]}


def budget_row(budget, name):
    """The first implementation (control of record) for one target: the fallback and StratPPI at the mean budget."""
    out = {}
    for m in CHECK_SIZES:
        pt = budget["by_m"][m]["per_target"][name]
        out[m] = {"fallback": cell(pt["fallback"]["first"]), "budget_matched": cell(pt["budget_matched"]["budget_mean"]["first"])}
    return out


def budget_summary():
    """AMENDMENT-5 P2: the mean label budget per check size and the sealed aggregates for the first implementation and the paper corner."""
    s = load(f"{A5}/summary.json")["p2_budget_matched"]
    b = load(f"{A5}/budget_matched.json")
    return {m: {"budget_labels": b["by_m"][m]["budget_mean_labels"],
                "aggregate": {e: {k: s[m][e][k] for k in AGG_KEYS} for e in ("first", "paper")}} for m in CHECK_SIZES}


def sweep_summary():
    """AMENDMENT-5 P3: pooled coverage over 19 systems at each n against the matched truth, per estimator."""
    c = load(f"{A5}/coverage_sweep.json")
    s = load(f"{A5}/summary.json")["p3_coverage_sweep"]
    out = {"grid": c["grid"], "trials_per_system": c["trials_per_system"], "estimators": {}}
    for e in SWEEP_ESTIMATORS:
        by_n = c["by_estimator"][e]["by_n"]
        rows = []
        for n in c["grid"]:
            p = by_n[str(n)]["pooled"]
            rows.append({"n": n, **cell(p), "nan_intervals": p["nan_intervals"], "glide_skipped_sparse": p["glide_skipped_sparse"],
                         "glide_failed": p["glide_failed"]})
        out["estimators"][e] = {"by_n": rows, **{k: s[e][k] for k in ("smallest_n_pooled_upper_ge_095", "smallest_n_pooled_point_ge_095",
                                                                         "smallest_n_every_system_upper_ge_095")}}
    return out


def targets():
    budget = load(f"{A5}/budget_matched.json")
    zero = load(f"{RUN}/zero_label_per_target.json")
    labeled = load(f"{RUN}/labeled_per_target.json")
    fb = load(f"{A2}/family_blocked.json")
    audit = load(f"{A2}/stratppi_audit.json")
    nested = load(f"{A3}/nested_audit.json")
    rows = []
    for i, row in enumerate(zero["primary_all_sources_K5"]):
        if not row["in_evaluation_cohort"]:
            continue
        name = row["target"]
        out = {"name": name, "truth": row["truth"], "judge_reranked": "auto_ais_reranking" in name, "family": family(name), "rules": {}}
        for rule in RULES:
            if rule in FAMILY_RULES:
                r = next(x for x in fb[FAMILY_RULES[rule]]["per_target"] if x["target"] == name)
                assert r["truth"] == row["truth"]
                out["rules"][rule] = {"n_sources": len(r["sources"]),
                                      "strat": interval(r["strat"]["estimate"], r["strat"]["between_t"]),
                                      "unstrat": interval(r["unstrat"]["estimate"], r["unstrat"]["between_t"])}
            else:
                r = zero[rule][i]
                assert r["target"] == name
                out["rules"][rule] = {"n_sources": r["n_sources"],
                                      "strat": interval(r["strat"]["estimate"], r["strat"]["intervals"]["between_t"]),
                                      "unstrat": interval(r["unstrat"]["estimate"], r["unstrat"]["intervals"]["between_t"])}
        c = labeled["control"][name]["300"]
        out["control_300"] = {"coverage": c["coverage"], "mean_width": c["mean_width"]}
        out["check"] = {m: {k: labeled["check_then_act"][name][m][k] for k in ("accept_rate", "coverage", "mean_labels")} for m in ("50", "100")}
        out["audit"] = audit_row(audit, name)
        out["nested"] = nested_row(nested, name)
        out["budget"] = budget_row(budget, name)
        rows.append(out)
    return rows


def audit_row(audit, name):
    """Within-system StratPPI at n = 300 on 10,000 new draws: two evaluation designs, two implementations."""
    draws = audit["new_draws"][name]
    sim = audit["simultaneous_95"]["new_draws_19_systems"][name]
    return {d: {"covered": draws[d]["covered"], "trials": draws[d]["trials"], "coverage": draws[d]["coverage"],
                "lo": sim[d]["lo"], "hi": sim[d]["hi"], "below_nominal": sim[d]["below_nominal"]} for d in DESIGNS}


def nested_row(nested, name):
    """The reference implementation's paired coverage for one system: subset truth and population truth, both configurations."""
    out = {}
    for cfg in NESTED_CONFIGS:
        ps = nested[cfg]["implementations"]["reference_glide"]["per_system"][name]
        out[cfg] = {"cov_subset_truth": ps["cov_subset_truth"]["mean"], "cov_population_truth": ps["cov_population_truth"]["mean"]}
    return out


def nested_summary():
    """AMENDMENT-3 N1: pooled coverage per implementation, the verdicts, and the reference's score-gap bins."""
    nested = load(f"{A3}/nested_audit.json")
    s = load(f"{A3}/summary.json")
    out = {"subsets": s["subsets"], "draws": s["draws"], "configs": {}}
    for cfg in NESTED_CONFIGS:
        block = nested[cfg]
        impls = {}
        for impl in IMPLS:
            p = s["nested_pooled"][cfg][impl]
            impls[impl] = {"cov_subset_truth": p["cov_subset_truth"], "cov_population_truth": p["cov_population_truth"],
                           "paired_diff": p["paired_diff_subset_minus_population"], "mean_width": p["mean_width"],
                           "verdict": s["nested_verdict"][cfg][impl]}
        bins = [{"bin": b, "pairs": v["system_subset_pairs"], "cov_subset_truth": v["cov_subset_truth"],
                 "cov_population_truth": v["cov_population_truth"]}
                for b, v in block["implementations"]["reference_glide"]["by_gap_z_all_systems"].items()]
        out["configs"][cfg] = {"population_rows": block["population_rows"], "subset_rows": block["subset_rows"],
                               "n_labels": block["n_labels"], "implementations": impls, "gap_bins_reference": bins}
    return out


def ladder_summary():
    """AMENDMENT-3 N2: the Post-3 factor ladder on the replayed n = 300 draws, one toggle at a time from the first implementation."""
    lad = load(f"{A3}/summary.json")["ladder_post3"]
    out = {"target": "Post-3", "trials": lad["trials"], "designs": {}}
    for design in ("V1", "V2"):
        d = lad[design]
        toggles = {t: {"setting": d["single_toggles_from_first"][t]["setting"],
                       "coverage": d["coverage"][d["single_toggles_from_first"][t]["setting"]],
                       "delta": d["single_toggles_from_first"][t]["delta"],
                       "discordant": d["single_toggles_from_first"][t]["discordant_draws"]} for t in TOGGLES}
        out["designs"][design] = {"first": d["coverage"]["first_impl"], "second": d["coverage"]["second_impl"],
                                  "gap": d["gap_second_minus_first"], "discordant": d["discordant_first_vs_second"],
                                  "largest_single_toggle": d["gap_attribution"]["largest_single_toggle"], "toggles": toggles}
    return out


def audit_systems():
    audit = load(f"{A2}/stratppi_audit.json")
    cohort = set(load(f"{A2}/summary.json")["evaluation_cohort"])
    return [{"name": n, "paper_system": n in PAPER_SYSTEMS, "in_cohort": n in cohort, "designs": audit_row(audit, n)}
            for n in audit["new_draws"]]


def summaries():
    s = load(f"{A2}/summary.json")
    keep = ("of", "strat_covered", "strat_mean_width", "rms_ratio")
    pools = {SUMMARY_RULES[k]: {group: {f: s["family_blocked"][k][group][f] for f in keep} for group in ("evaluation_17", "non_reranked_15")}
             for k in SUMMARY_RULES}
    boot = {SUMMARY_RULES[k]: {"B": s["cluster_bootstrap"]["B"], "count17": s["cluster_bootstrap"][k]["count17_distribution"]}
            for k in ("primary", "no_reranked", "family_blocked")}
    return {"pools": pools, "bootstrap": boot, "audit_verdict": s["audit_verdict"]["code"]}


def main():
    validations = check_validations()
    claims = load("claims.json")["claims"]
    data = {"schema": 4, "package_version": "4.0.0", "validations": validations, "rules": RULES,
            "claims": [{k: c[k] for k in ("id", "text", "label", "display_values")} for c in claims],
            "targets": targets(), "audit_systems": audit_systems(), "nested": nested_summary(), "ladder": ladder_summary(),
            "budget": budget_summary(), "sweep": sweep_summary(), **summaries()}
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1)
    print("wrote", os.path.relpath(OUT, PKG), len(data["targets"]), "targets,", len(data["audit_systems"]), "audit systems")


if __name__ == "__main__":
    main()
