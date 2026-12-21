"""Exact comparison of the AMENDMENT-3 clean rerun with the sealed run, and the combined rerun record.

Usage: python3 validate/compare_rerun_a3.py [attempt]
Compares results/amendment-3-run1/ with results/amendment-3-rerun<A>/ leaf by leaf (exact; NaN equals NaN; types
must match; elapsed_s excluded), plus the receipts' input hashes and return codes and the run records' outputs.
Version 2: progress.jsonl lines written from imap_unordered (ladder and nested) arrive in completion order, which
is not deterministic, so they are compared as a sorted multiset; the sequence of stages is compared exactly.
Version 1 (validate/superseded/compare_rerun_a3.v1.py) compared them in line order and reported 17 order-only
differences (results/rerun-amendment-3.json, kept unchanged).
Writes results/rerun-amendment-3.v2.json and a new combined results/rerun.json that lists results/rerun.v2.json
(the combined record before this round, copied byte for byte by version 1) and both comparison records.
"""
import gzip
import hashlib
import json
import math
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
R = os.path.join(PKG, "results")
A = sys.argv[1] if len(sys.argv) > 1 else "1"
FILES = ("summary.json", "factor_ladder.json", "nested_audit.json", "bootstrap_recompute.json", "progress.jsonl")
EXCLUDED = ("elapsed_s",)


def sha(p):
    with open(p, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def diff(a, b, path, out, n):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k in EXCLUDED:
                continue
            if k not in a or k not in b:
                out.append(f"{path}.{k}: present on one side only")
            else:
                diff(a[k], b[k], f"{path}.{k}", out, n)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append(f"{path}: length {len(a)} vs {len(b)}")
        for i, (x, y) in enumerate(zip(a, b)):
            diff(x, y, f"{path}[{i}]", out, n)
    else:
        n[0] += 1
        if type(a) is not type(b):
            out.append(f"{path}: type {type(a).__name__} vs {type(b).__name__}")
        elif isinstance(a, float) and math.isnan(a) and math.isnan(b):
            pass
        elif a != b:
            out.append(f"{path}: {a!r} vs {b!r}")


def load(p):
    with open(p) as fh:
        if not p.endswith(".jsonl"):
            return json.load(fh)
        rows = [json.loads(x) for x in fh if x.strip()]
    stages = [r["stage"] for r in rows]
    fixed = [{k: v for k, v in r.items() if k not in EXCLUDED} for r in rows if r["stage"] not in ("ladder", "nested")]
    loose = sorted(json.dumps({k: v for k, v in r.items() if k not in EXCLUDED}, sort_keys=True) for r in rows
                   if r["stage"] in ("ladder", "nested"))
    return {"stage_sequence": stages, "ordered_records": fixed, "unordered_records_sorted": loose}


def main():
    orig, new = os.path.join(R, "amendment-3-run1"), os.path.join(R, f"amendment-3-rerun{A}")
    out_a3, out_all, keep = os.path.join(R, "rerun-amendment-3.v2.json"), os.path.join(R, "rerun.json"), os.path.join(R, "rerun.v2.json")
    first = os.path.join(R, "rerun-amendment-3.json")
    if os.path.exists(out_a3) or not os.path.exists(keep) or not os.path.exists(first):
        raise SystemExit("expects rerun.v2.json and the version 1 record to exist and no version 2 record")
    differences, n = [], [0]
    for f in FILES:
        diff(load(os.path.join(orig, f)), load(os.path.join(new, f)), f, differences, n)
    rc = {}
    for name in ("amendment-3-run1", f"amendment-3-rerun{A}"):
        with gzip.open(os.path.join(R, f"{name}.receipt.json.gz")) as fh:
            r = json.load(fh)
        rc[name] = {"returncode": r["returncode"], "input_sha256": list(r["input_sha256"].values())}
    if rc["amendment-3-run1"] != rc[f"amendment-3-rerun{A}"]:
        differences.append(f"receipts: {rc}")
    rec1, rec2 = (load(os.path.join(R, f"extension-run-{x}.json")) for x in ("amendment-3-run1", f"amendment-3-rerun{A}"))
    if [os.path.basename(o) for o in rec1["outputs"]] != [os.path.basename(o) for o in rec2["outputs"]] or rec2["exit_code"] != 0:
        differences.append("run records: outputs or exit code differ")
    with open(os.path.join(R, f"rerun-driver-a3-{A}.json")) as fh:
        drv = json.load(fh)
    a3 = {"label": "clean rerun of AMENDMENT-3", "environment": drv["environment"], "python": os.path.relpath(drv["python"], PKG),
          "commands": [{"step": s["step"], "cmd": " ".join(os.path.relpath(c, PKG) if c.startswith(PKG) else c for c in s["cmd"]),
                        "exit_code": s["exit_code"], "seconds": s["seconds"], "log": s["log"]} for s in drv["steps"]],
          "launched_with": "cd ../../toolkit && PRT_HEAVY_GB=2 python3 -m prt heavy -- "
                           "python3 ./validate/clean_rerun_a3.py "
                           f"../../cache/datasets/attributed-qa/ratings.csv {A}",
          "compared": [f"results/amendment-3-rerun{A}/{f}" for f in FILES] + ["receipt return code and input hash", "run record outputs"],
          "against": "results/amendment-3-run1/", "leaf_values_compared": n[0], "excluded_fields": list(EXCLUDED) + [
              "receipt seconds, stdout and stderr", "run record started, finished, command, seconds"],
          "tolerances": {"all compared values": "exact (same lockfile, fixed seeds, AMENDMENT-3.md Failure handling); NaN equals NaN; types must match"},
          "matched": not differences and all(s["exit_code"] == 0 for s in drv["steps"]), "differences": differences[:50]}
    with open(out_a3, "x") as fh:
        json.dump(a3, fh, indent=1)
    with open(keep) as fh:
        prev = json.load(fh)
    combined = {**a3, "label": "clean rerun",
                "leaf_values_compared": a3["leaf_values_compared"] + prev["leaf_values_compared"],
                "matched": a3["matched"] and prev["matched"], "differences": a3["differences"] + prev["differences"],
                "scope": "this round reran tests and AMENDMENT-3 in a fresh venv; the extension, baseline, diagnostics, "
                         "AMENDMENT-1 and AMENDMENT-2 were rerun cleanly on 9 and 10 Dec and are listed under records, not rerun again",
                "records": [{"record": "results/rerun-amendment-3.v2.json", "sha256": sha(out_a3), "matched": a3["matched"],
                             "leaf_values_compared": a3["leaf_values_compared"],
                             "covers": f"AMENDMENT-3 (amendment-3-run1), rerun on 11 Dec in rerun-env-a3-{A}/"},
                            {"record": "results/rerun-amendment-3.json", "sha256": sha(first), "matched": False,
                             "covers": "the same rerun compared by version 1 of this script",
                             "reason_superseded": "comparison defect, not a run difference: version 1 compared progress.jsonl in line "
                                                  "order, and the ladder and nested progress lines arrive in worker completion order "
                                                  "(imap_unordered). All 17 differences are progress.jsonl target or config fields "
                                                  "in those lines; the five result files matched on every other leaf value."},
                            {"record": "results/rerun.v2.json", "sha256": sha(keep), "matched": prev["matched"],
                             "leaf_values_compared": prev["leaf_values_compared"],
                             "covers": "the previous combined record: AMENDMENT-1, AMENDMENT-2 and the first delivery's runs"}]}
    tmp = out_all + ".new"
    with open(tmp, "x") as fh:
        json.dump(combined, fh, indent=1)
    os.replace(tmp, out_all)
    print(f"AMENDMENT-3 rerun: matched {a3['matched']}, {n[0]} leaf values, {len(differences)} differences")
    for d in differences[:10]:
        print(" ", d)


if __name__ == "__main__":
    main()
