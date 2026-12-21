"""Run AMENDMENT-1 once under its own seal (results/amendment-1-freeze.json) with a gzip receipt.

Usage: python scripts/run_amendment1.py <ratings.csv>
Writes results/amendment-1-run1/ and results/amendment-1-run1.receipt.json.gz; an existing directory or a broken seal stops it.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.abspath(os.path.join(PKG, "..", "..", "toolkit")))
from prt import integrity  # noqa: E402

SEAL = "results/amendment-1-freeze.json"


def main():
    ratings = sys.argv[1]
    if not os.path.exists(os.path.join(PKG, SEAL)) or integrity.check_seal(PKG, SEAL) or integrity.check_seal(PKG):
        raise SystemExit("amendment or protocol seal missing or broken; not running")
    out = os.path.join(PKG, "results", "amendment-1-run1")
    if os.path.exists(out):
        raise SystemExit(f"{out} exists; results are never overwritten")
    cmd = [sys.executable, os.path.join(HERE, "amendment1.py"), ratings, out]
    receipt = integrity.run_with_receipt(cmd, os.path.join(PKG, "results", "amendment-1-run1.receipt.json.gz"),
                                         cwd=PKG, timeout=3600, inputs=(ratings,))
    print(json.dumps({"exit_code": receipt["returncode"], "seconds": receipt["seconds"],
                      "stdout_tail": receipt["stdout"][-1500:], "stderr_tail": receipt["stderr"][-1500:]}, indent=1))


if __name__ == "__main__":
    main()
