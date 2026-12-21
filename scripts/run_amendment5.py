"""Run the AMENDMENT-5 worker once with a gzip receipt, then write its run record.

Usage: python scripts/run_amendment5.py <ratings.csv> [run_name]   (default run name amendment-5-run1)
Stops if any seal is broken or results/<run_name> exists. The first run's results/extension-run.json
is never replaced: this record goes to results/extension-run-<run_name>.json.
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.abspath(os.path.join(PKG, "..", "..", "toolkit")))
from prt import integrity  # noqa: E402

SEALS = ("results/freeze.json", "results/amendment-2-freeze.json", "results/amendment-3-freeze.json",
         "results/amendment-4-freeze.json", "results/amendment-5-freeze.json")
OUTPUTS = ("summary.json", "prop_rerun.json", "budget_matched.json", "coverage_sweep.json", "width_scaling.json",
           "progress.jsonl")


def main():
    ratings = sys.argv[1]
    name = sys.argv[2] if len(sys.argv) > 2 else "amendment-5-run1"
    for s in SEALS:
        if not os.path.exists(os.path.join(PKG, s)) or integrity.check_seal(PKG, s):
            raise SystemExit(f"seal {s} missing or broken; not running")
    out = os.path.join(PKG, "results", name)
    if os.path.exists(out):
        raise SystemExit(f"{out} exists; results are never overwritten")
    cmd = [sys.executable, os.path.join(HERE, "amendment5.py"), ratings, out]
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    receipt = integrity.run_with_receipt(cmd, os.path.join(PKG, "results", f"{name}.receipt.json.gz"),
                                         cwd=PKG, timeout=7200, inputs=(ratings,))
    finished = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    outputs = [os.path.relpath(os.path.join(out, f), PKG) for f in OUTPUTS]
    record = {"ran": True, "run": name, "amendment": "AMENDMENT-5.md",
              "command": " ".join([sys.executable] + [os.path.abspath(sys.argv[0])] + sys.argv[1:]),
              "started": started, "finished": finished, "exit_code": receipt["returncode"],
              "seconds": receipt["seconds"], "failure_kept": receipt["returncode"] != 0,
              "outputs": [o for o in outputs if os.path.exists(os.path.join(PKG, o))],
              "receipts": 1, "receipt": f"results/{name}.receipt.json.gz", "stdout_tail": receipt["stdout"][-2000:]}
    with integrity.open_new(os.path.join(PKG, "results", f"extension-run-{name}.json")) as f:
        json.dump(record, f, indent=1)
    print(json.dumps(record, indent=1))


if __name__ == "__main__":
    main()
