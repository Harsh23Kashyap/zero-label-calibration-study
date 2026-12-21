"""Compare the clean rerun of AMENDMENT-1 and AMENDMENT-2 with the sealed runs.

Usage: python3 validate/compare_rerun_a2.py [attempt]            writes results/rerun-amendment-2.json (never overwrites)
       python3 validate/compare_rerun_a2.py <attempt> partial    prints a comparison of the files that exist; writes nothing
       python3 validate/compare_rerun_a2.py <attempt> record     copies results/rerun.json byte for byte to
                                                                 results/rerun.v1.json, then writes the package record
                                                                 results/rerun.json over both rerun records
Tolerance: exact on every value (same lockfile, fixed seeds), NaN equals NaN; timing fields are excluded.
Reads JSON outputs, receipts and the driver record only. Imports nothing from src/ or scripts/.
"""
import gzip
import hashlib
import json
import math
import os
import shutil
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
R = os.path.join(PKG, "results")
TIMING = {"elapsed_s", "seconds"}
ATTEMPT = sys.argv[1] if len(sys.argv) > 1 else "1"
MODE = sys.argv[2] if len(sys.argv) > 2 else "compare"
A2_FILES = ("summary.json", "exactness.json", "family_blocked.json", "question_split.json", "stratppi_audit.json",
            "cluster_bootstrap.json", "progress.jsonl")
PAIRS = [("amendment-1-run1/control50_fixed.json", "rerun-amendment-1-run{A}/control50_fixed.json"),
         ("amendment-1-run1/progress.jsonl", "rerun-amendment-1-run{A}/progress.jsonl")] + \
        [(f"amendment-2-run1/{f}", f"amendment-2-rerun{{A}}/{f}") for f in A2_FILES]
RECEIPTS = [("amendment-1-run1.receipt.json.gz", "rerun-amendment-1-run{A}.receipt.json.gz"),
            ("amendment-2-run1.receipt.json.gz", "amendment-2-rerun{A}.receipt.json.gz")]
LAUNCH = ("cd ../../toolkit && python3 -m prt heavy -- python3 "
          "./validate/clean_rerun_a2.py "
          "../../cache/datasets/attributed-qa/ratings.csv {A}")


def load(path):
    if path.endswith(".jsonl"):
        with open(path) as fh:
            return [json.loads(line) for line in fh if line.strip()]
    with open(path) as fh:
        return json.load(fh)


def sha(p):
    with open(p, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def diff(a, b, path, out, counter):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k in TIMING:
                continue
            if k not in a or k not in b:
                out.append(f"{path}.{k}: present in one run only")
                continue
            diff(a[k], b[k], f"{path}.{k}", out, counter)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append(f"{path}: length {len(a)} vs {len(b)}")
            return
        for i, (x, y) in enumerate(zip(a, b)):
            diff(x, y, f"{path}[{i}]", out, counter)
    else:
        counter[0] += 1
        same = type(a) is type(b) and (a == b or (isinstance(a, float) and math.isnan(a) and math.isnan(b)))
        if not same:
            out.append(f"{path}: {a!r} vs {b!r}")


def compare(attempt, partial=False):
    differences, compared, leaves = [], [], [0]
    for a, b in PAIRS:
        b = b.replace("{A}", attempt)
        pa, pb = os.path.join(R, a), os.path.join(R, b)
        if not os.path.exists(pb):
            if not partial:
                differences.append(f"{b}: missing from the rerun")
            continue
        before = len(differences)
        diff(load(pa), load(pb), b, differences, leaves)
        compared.append({"original": f"results/{a}", "rerun": f"results/{b}", "original_sha256": sha(pa),
                         "rerun_sha256": sha(pb), "byte_identical": sha(pa) == sha(pb),
                         "value_differences": len(differences) - before})
    receipts = []
    for a, b in RECEIPTS:
        b = b.replace("{A}", attempt)
        pb = os.path.join(R, b)
        if not os.path.exists(pb):
            if not partial:
                differences.append(f"{b}: missing from the rerun")
            continue
        ra, rb = json.load(gzip.open(os.path.join(R, a))), json.load(gzip.open(pb))
        same = {k: ra[k] == rb[k] for k in ("returncode", "stdout", "input_sha256")}
        differences += [f"{b}: {k} differs" for k, ok in same.items() if not ok]
        receipts.append({"original": f"results/{a}", "rerun": f"results/{b}", **{f"{k}_equal": ok for k, ok in same.items()}})
    return differences, compared, receipts, leaves[0]


def write_new(path, rec):
    with open(path, "x") as fh:
        json.dump(rec, fh, indent=1)


def rel(c):
    return os.path.relpath(c, PKG) if isinstance(c, str) and c.startswith(PKG) else c


def main():
    if MODE == "partial":
        d, c, r, n = compare(ATTEMPT, partial=True)
        print(json.dumps({"leaf_values_compared": n, "files": [x["rerun"] for x in c], "receipts": r,
                          "differences": d[:20]}, indent=1))
        return
    if MODE == "record":
        return record()
    dest = os.path.join(R, "rerun-amendment-2.json")
    if os.path.exists(dest):
        raise SystemExit(f"{dest} exists; a rerun record is never edited")
    drv = load(os.path.join(R, f"rerun-driver-a2-{ATTEMPT}.json"))
    differences, compared, receipts, leaves = compare(ATTEMPT)
    differences += [f"step {s.get('step', 'uv sync')} exited {s['exit_code']}" for s in drv["steps"] if s["exit_code"] != 0]
    run_a = load(os.path.join(R, "extension-run-amendment-2-run1.json"))
    rb_path = os.path.join(R, f"extension-run-amendment-2-rerun{ATTEMPT}.json")
    if os.path.exists(rb_path):
        run_b = load(rb_path)
        if run_b.get("exit_code") != 0 or run_b.get("stdout_tail") != run_a.get("stdout_tail"):
            differences.append(f"{os.path.relpath(rb_path, PKG)}: exit code or stdout differs from the sealed run record")
    else:
        differences.append(f"{os.path.relpath(rb_path, PKG)}: missing")
    rec = {
        "label": "clean rerun of AMENDMENT-1 and AMENDMENT-2", "attempt": ATTEMPT,
        "environment": drv["environment"], "python": rel(drv["python"]), "packages": drv["packages"],
        "commands": [{"step": s.get("step", "uv sync"), "cmd": " ".join(rel(c) for c in s["cmd"]),
                      "exit_code": s["exit_code"], "seconds": s["seconds"], "log": s["log"]} for s in drv["steps"]],
        "launched_with": LAUNCH.format(A=ATTEMPT),
        "compared": compared, "receipts_compared": receipts, "leaf_values_compared": leaves,
        "excluded_fields": sorted(TIMING) + ["receipt seconds and stderr", "run record started, finished, command"],
        "tolerances": {"all compared values": "exact (same lockfile, fixed seeds); NaN equals NaN; types must match"},
        "matched": not differences, "differences": differences[:200],
    }
    write_new(dest, rec)
    print(json.dumps({"matched": rec["matched"], "leaf_values_compared": leaves, "differences": differences[:20],
                      "byte_identical": [c["rerun"] for c in compared if c["byte_identical"]]}, indent=1))


def record():
    """Keep the first delivery's rerun record byte for byte, then write results/rerun.json over both records."""
    cur, v1 = os.path.join(R, "rerun.json"), os.path.join(R, "rerun.v1.json")
    a2_path = os.path.join(R, "rerun-amendment-2.json")
    a2 = load(a2_path)
    if not os.path.exists(v1):
        if load(cur).get("label") != "clean rerun" or "records" in load(cur):
            raise SystemExit("results/rerun.json is not the first delivery's record; not copying it")
        shutil.copy2(cur, v1)
    if "records" in load(cur):
        raise SystemExit("results/rerun.json already holds the combined record; a rerun record is never edited twice")
    if sha(cur) != sha(v1):
        raise SystemExit("results/rerun.v1.json is not a byte copy of results/rerun.json")
    first = load(v1)
    rec = {
        "label": "clean rerun", "environment": a2["environment"], "python": a2["python"],
        "commands": a2["commands"], "launched_with": a2["launched_with"],
        "compared": [c["rerun"] for c in a2["compared"]] + [c["rerun"] for c in first["compared"]],
        "leaf_values_compared": a2["leaf_values_compared"] + first["leaf_values_compared"],
        "excluded_fields": sorted(set(a2["excluded_fields"]) | set(first["excluded_fields"])),
        "tolerances": a2["tolerances"],
        "matched": a2["matched"] is True and first["matched"] is True,
        "differences": a2["differences"] + first["differences"],
        "records": [
            {"record": "results/rerun-amendment-2.json", "sha256": sha(a2_path), "matched": a2["matched"],
             "leaf_values_compared": a2["leaf_values_compared"],
             "covers": "AMENDMENT-1 (amendment-1-run1) and AMENDMENT-2 (amendment-2-run1), rerun on 10 Dec in rerun-env-a2-"
                       f"{a2['attempt']}/"},
            {"record": "results/rerun.v1.json", "sha256": sha(v1), "matched": first["matched"],
             "leaf_values_compared": first["leaf_values_compared"],
             "covers": "the first delivery: extension-run1, baseline-dev-run1, baseline-diag-run1, dev-check-run1 and "
                       "diag-control50-run1, rerun on 9 Dec (attempt 3); its venv rerun-env-3/ was not copied when the "
                       "package was reopened, and its compared outputs, logs and receipts stay in results/"},
        ],
    }
    tmp = cur + ".new"
    write_new(tmp, rec)
    os.replace(tmp, cur)
    print(json.dumps({"matched": rec["matched"], "leaf_values_compared": rec["leaf_values_compared"],
                      "records": [(r["record"], r["matched"]) for r in rec["records"]]}, indent=1))


if __name__ == "__main__":
    main()
