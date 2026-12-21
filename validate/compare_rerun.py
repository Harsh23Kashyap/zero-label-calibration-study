"""Compare the clean rerun with the original runs under PROTOCOL.md "Rerun tolerance" (exact on the same lockfile).

Usage: python3 validate/compare_rerun.py [attempt]
       python3 validate/compare_rerun.py <attempt> partial
Reads results/rerun-driver[-<attempt>].json and the paired run directories; writes results/rerun.json (never overwrites).
The partial mode compares whatever outputs an interrupted attempt left, needs no driver record, and writes
results/rerun-attempt-<attempt>-partial.json instead; it never writes results/rerun.json.
"""
import gzip
import hashlib
import json
import math
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
R = os.path.join(PKG, "results")
TIMING = {"elapsed_s", "seconds"}
ATTEMPT = sys.argv[1] if len(sys.argv) > 1 else "1"
SFX = "" if ATTEMPT == "1" else f"-{ATTEMPT}"
PAIRS = [
    ("extension-run1/summary.json", "rerun-extension-run{A}/summary.json"),
    ("extension-run1/zero_label_per_target.json", "rerun-extension-run{A}/zero_label_per_target.json"),
    ("extension-run1/labeled_per_target.json", "rerun-extension-run{A}/labeled_per_target.json"),
    ("extension-run1/progress.jsonl", "rerun-extension-run{A}/progress.jsonl"),
    ("baseline-dev-run1/summary.json", "rerun-baseline-dev-run{A}/summary.json"),
    ("baseline-dev-run1/progress.jsonl", "rerun-baseline-dev-run{A}/progress.jsonl"),
    ("baseline-diag-run1/diag.json", "rerun-baseline-diag-run{A}/diag.json"),
    ("dev-check-run1/dev_check.json", "rerun-dev-check-run{A}/dev_check.json"),
    ("diag-control50-run1/control50_nan.json", "rerun-diag-control50-run{A}/control50_nan.json"),
]


def load(path):
    if path.endswith(".jsonl"):
        with open(path) as fh:
            return [json.loads(line) for line in fh if line.strip()]
    with open(path) as fh:
        return json.load(fh)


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
        same = a == b or (isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b))
        if not same:
            out.append(f"{path}: {a!r} vs {b!r}")


def sha(p):
    with open(p, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


PRIOR = [
    {"attempt": "1", "outcome": "stopped during uv sync (exit -15, SIGTERM, after 457.7 s); no run executed",
     "record": "results/rerun-driver.json"},
    {"attempt": "2", "outcome": "fresh venv built and tests, extension, baseline, baseline-diag and dev-check ran with exit 0; "
     "diag-control50 failed writing its output with ENOSPC (disk full on 9 Dec) and the driver record was never written",
     "record": "results/rerun-attempt-2-partial.json", "logs": "results/rerun-logs-2/"},
    {"attempt": "3 (two earlier launches)", "outcome": "queued in prt heavy on 9 Dec and never admitted (swap gate); the second was "
     "stopped by SIGTERM at about 08:04 before it started; neither wrote any file", "record": "CONTINUATION.md"},
]


def compare_pairs(attempt):
    differences, compared, leaves = [], [], [0]
    for a, b in PAIRS:
        b = b.replace("{A}", attempt)
        pa, pb = os.path.join(R, a), os.path.join(R, b)
        if not os.path.exists(pb):
            differences.append(f"{b}: missing from the rerun")
            continue
        before = len(differences)
        diff(load(pa), load(pb), b, differences, leaves)
        compared.append({"original": f"results/{a}", "rerun": f"results/{b}", "original_sha256": sha(pa), "rerun_sha256": sha(pb),
                         "byte_identical": sha(pa) == sha(pb), "value_differences": len(differences) - before})
    return differences, compared, leaves[0]


def partial(attempt):
    dest = os.path.join(R, f"rerun-attempt-{attempt}-partial.json")
    if os.path.exists(dest):
        raise SystemExit(f"{dest} exists")
    differences, compared, leaves = compare_pairs(attempt)
    rec = {"label": "partial comparison of an interrupted clean rerun attempt; not the rerun record", "attempt": attempt,
           "compared": compared, "leaf_values_compared": leaves,
           "differences": differences[:200], "excluded_fields": sorted(TIMING)}
    with open(dest, "x") as fh:
        json.dump(rec, fh, indent=1)
    print(json.dumps({"leaf_values_compared": leaves, "differences": differences[:20]}, indent=1))


def main():
    if len(sys.argv) > 2 and sys.argv[2] == "partial":
        return partial(ATTEMPT)
    dest = os.path.join(R, "rerun.json")
    if os.path.exists(dest):
        raise SystemExit("results/rerun.json exists; the first rerun record is never edited")
    drv = load(os.path.join(R, f"rerun-driver{SFX}.json"))
    differences, compared, nleaves = compare_pairs(ATTEMPT)
    leaves = [nleaves]
    ra = json.load(gzip.open(os.path.join(R, "extension-run1.receipt.json.gz")))
    rb = json.load(gzip.open(os.path.join(R, f"rerun-extension-run{ATTEMPT}.receipt.json.gz")))
    if ra["stdout"] != rb["stdout"]:
        differences.append(f"extension stdout: {ra['stdout']!r} vs {rb['stdout']!r}")
    if ra["input_sha256"] != rb["input_sha256"]:
        differences.append("extension input hash differs")
    failed_steps = [s for s in drv["steps"] if s["exit_code"] != 0]
    differences += [f"step {s.get('step', 'uv sync')} exited {s['exit_code']}" for s in failed_steps]
    rec = {
        "label": "clean rerun", "attempt": ATTEMPT,
        "environment": drv["environment"],
        "python": os.path.relpath(drv["python"], PKG),
        "packages": drv["packages"],
        "commands": [{"step": s.get("step", "uv sync"), "cmd": " ".join(os.path.relpath(c, PKG) if c.startswith(PKG) else c for c in s["cmd"]),
                      "exit_code": s["exit_code"], "seconds": s["seconds"], "log": s["log"]} for s in drv["steps"]],
        "launched_with": "cd ../../toolkit && python3 -m prt heavy -- python3 "
                         "./validate/clean_rerun.py "
                         "../../cache/datasets/attributed-qa/ratings.csv" + (f" {ATTEMPT}" if ATTEMPT != "1" else ""),
        "prior_attempts": [p for p in PRIOR if p["attempt"] != ATTEMPT],
        "compared": compared,
        "leaf_values_compared": leaves[0],
        "excluded_fields": sorted(TIMING) + ["receipt timings", "log file warnings"],
        "tolerances": {"all compared values": "exact (PROTOCOL.md Rerun tolerance: same lockfile, fixed seeds); NaN equals NaN"},
        "matched": not differences,
        "differences": differences[:200],
    }
    with open(dest, "x") as fh:
        json.dump(rec, fh, indent=1)
    print(json.dumps({"matched": rec["matched"], "leaf_values_compared": leaves[0], "differences": differences[:20],
                      "byte_identical": [c["rerun"] for c in compared if c["byte_identical"]]}, indent=1))


if __name__ == "__main__":
    main()
