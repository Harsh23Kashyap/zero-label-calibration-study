"""Run the sealed extension once with a gzip receipt, then write results/extension-run.json.

Usage: python scripts/run_extension.py <ratings.csv> <run_name>
The run directory is results/<run_name>; an existing directory or a broken seal stops the run.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.abspath(os.path.join(PKG, "..", "..", "toolkit")))
from prt import integrity  # noqa: E402


def main():
    ratings, name = sys.argv[1], sys.argv[2]
    if not os.path.exists(os.path.join(PKG, "results", "freeze.json")) or integrity.check_seal(PKG):
        raise SystemExit("seal missing or broken; not running")
    out = os.path.join(PKG, "results", name)
    if os.path.exists(out):
        raise SystemExit(f"{out} exists; results are never overwritten")
    cmd = [sys.executable, os.path.join(HERE, "extension.py"), ratings, out]
    receipt = integrity.run_with_receipt(cmd, os.path.join(PKG, "results", f"{name}.receipt.json.gz"),
                                         cwd=PKG, timeout=3600, inputs=(ratings,))
    outputs = [os.path.relpath(os.path.join(out, f), PKG) for f in
               ("summary.json", "zero_label_per_target.json", "labeled_per_target.json", "progress.jsonl")]
    record = {"ran": True, "run": name, "exit_code": receipt["returncode"], "seconds": receipt["seconds"],
              "failure_kept": receipt["returncode"] != 0,
              "outputs": [o for o in outputs if os.path.exists(os.path.join(PKG, o))],
              "receipt": f"results/{name}.receipt.json.gz", "stdout_tail": receipt["stdout"][-2000:]}
    target = os.path.join(PKG, "results", "extension-run.json")
    if os.path.exists(target):
        target = os.path.join(PKG, "results", f"extension-run-{name}.json")
    with integrity.open_new(target) as f:
        json.dump(record, f, indent=1)
    print(json.dumps(record, indent=1))


if __name__ == "__main__":
    main()
