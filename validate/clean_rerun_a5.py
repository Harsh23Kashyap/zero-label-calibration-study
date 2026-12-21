"""Clean rerun of AMENDMENT-5 from a fresh venv.

Usage: python3 validate/clean_rerun_a5.py <ratings.csv> [attempt]
Writes rerun-env-a5-<A>/ (a new venv from environment/uv.lock with caches off), results/rerun-logs-a5-<A>/ and
results/rerun-driver-a5-<A>.json. The run goes to results/amendment-5-rerun<A>/ through scripts/run_amendment5.py,
which checks the seals and writes its own receipt. Stops if any of these paths exists, so a failed attempt stays
on disk. It starts the package's scripts as subprocesses and imports none of them.
"""
import json
import os
import shutil
import subprocess
import sys
import time

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.abspath(os.path.join(PKG, "..", "..", "toolkit")))
from prt import integrity  # noqa: E402

A = sys.argv[2] if len(sys.argv) > 2 else "1"
ENV_DIR = os.path.join(PKG, f"rerun-env-a5-{A}")
R = os.path.join(PKG, "results")
LOGS = os.path.join(R, f"rerun-logs-a5-{A}")
DRIVER = os.path.join(R, f"rerun-driver-a5-{A}.json")
A5_NAME = f"amendment-5-rerun{A}"
SEALS = ("results/freeze.json", "results/amendment-1-freeze.json", "results/amendment-2-freeze.json",
         "results/amendment-3-freeze.json", "results/amendment-4-freeze.json", "results/amendment-5-freeze.json")


def run(cmd, log, env, cwd):
    t0 = time.time()
    with open(log, "x") as fh:
        rc = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT, env=env, cwd=cwd).returncode
    return {"cmd": cmd, "cwd": cwd, "log": os.path.relpath(log, PKG), "exit_code": rc, "seconds": round(time.time() - t0, 1)}


def main():
    ratings = os.path.abspath(sys.argv[1])
    for p in (ENV_DIR, LOGS, DRIVER, os.path.join(R, A5_NAME)):
        if os.path.exists(p):
            raise SystemExit(f"{p} exists; a clean rerun never reuses a previous one")
    seals = {s: integrity.check_seal(PKG, s) for s in SEALS}
    if any(seals.values()):
        raise SystemExit(f"seal problems: {seals}")
    os.makedirs(ENV_DIR)
    os.makedirs(LOGS)
    for f in ("pyproject.toml", "uv.lock"):
        shutil.copy2(os.path.join(PKG, "environment", f), os.path.join(ENV_DIR, f))
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "VIRTUAL_ENV", "UV_"))}
    env.update({"UV_NO_CACHE": "1", "UV_PROJECT_ENVIRONMENT": os.path.join(ENV_DIR, ".venv"),
                "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPYCACHEPREFIX": os.path.join(ENV_DIR, "pycache-unused"),
                "PYTHONHASHSEED": "0"})
    steps = [{"step": "uv sync", **run(["uv", "sync", "--frozen", "--no-cache", "-p", "3.13"],
                                       os.path.join(LOGS, "uv-sync.log"), env, ENV_DIR)}]
    py = os.path.join(ENV_DIR, ".venv", "bin", "python")
    if steps[0]["exit_code"] == 0:
        steps.append({"step": "tests", **run([py, "-m", "pytest", "-q", "-p", "no:cacheprovider", os.path.join(PKG, "tests")],
                                             os.path.join(LOGS, "tests.log"), env, PKG)})
        steps.append({"step": "amendment-5", **run([py, os.path.join(PKG, "scripts", "run_amendment5.py"), ratings, A5_NAME],
                                                   os.path.join(LOGS, "amendment-5.log"), env, PKG)})
    freeze = subprocess.run(["uv", "pip", "freeze", "--python", py], capture_output=True, text=True, env=env).stdout
    with open(DRIVER, "x") as fh:
        json.dump({"attempt": A, "environment": "fresh uv venv from environment/uv.lock (uv sync --frozen --no-cache), "
                                             "UV_NO_CACHE=1, PYTHONDONTWRITEBYTECODE=1, PYTHONPYCACHEPREFIX in the new env dir",
                   "python": py, "packages": freeze.split(), "seal_problems": seals, "steps": steps}, fh, indent=1)
    print(json.dumps(steps, indent=1), flush=True)
    if any(st.get("exit_code", 0) != 0 for st in steps):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
