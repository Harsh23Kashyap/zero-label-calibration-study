"""Clean rerun of AMENDMENT-1 and AMENDMENT-2 from a fresh venv, then the comparison and the validator.

Usage: python3 validate/clean_rerun_a2.py <ratings.csv> [attempt]
Writes rerun-env-a2-<A>/ (a new venv from environment/uv.lock with caches off), results/rerun-logs-a2-<A>/ and
results/rerun-driver-a2-<A>.json. Runs go to results/rerun-amendment-1-run<A>/ and results/amendment-2-rerun<A>/.
Stops if any of these exists, so a failed attempt stays on disk. It starts the package's scripts as subprocesses
and imports none of them. scripts/run_amendment1.py always writes amendment-1-run1, so the driver checks that seal
itself and starts the AMENDMENT-1 worker with a new output directory and its own receipt.
After the runs it waits for the sealed run's record (results/extension-run-amendment-2-run1.json), then runs
validate/compare_rerun_a2.py and validate/validate_amendment2.py on both runs, skipping any record that exists.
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
ENV_DIR = os.path.join(PKG, f"rerun-env-a2-{A}")
R = os.path.join(PKG, "results")
LOGS = os.path.join(R, f"rerun-logs-a2-{A}")
DRIVER = os.path.join(R, f"rerun-driver-a2-{A}.json")
POST = os.path.join(R, f"rerun-driver-a2-{A}.post.json")
A1_OUT = os.path.join(R, f"rerun-amendment-1-run{A}")
A2_NAME = f"amendment-2-rerun{A}"
SEALED_RECORD = os.path.join(R, "extension-run-amendment-2-run1.json")
SEALED_PID = 16915


def run(cmd, log, env, cwd):
    t0 = time.time()
    with open(log, "x") as fh:
        rc = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT, env=env, cwd=cwd).returncode
    return {"cmd": cmd, "cwd": cwd, "log": os.path.relpath(log, PKG), "exit_code": rc, "seconds": round(time.time() - t0, 1)}


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except (ProcessLookupError, PermissionError):
        return False


def main():
    ratings = os.path.abspath(sys.argv[1])
    for p in (ENV_DIR, LOGS, DRIVER, POST, A1_OUT, os.path.join(R, A2_NAME)):
        if os.path.exists(p):
            raise SystemExit(f"{p} exists; a clean rerun never reuses a previous one")
    seals = {s: integrity.check_seal(PKG, s) for s in
             ("results/freeze.json", "results/amendment-1-freeze.json", "results/amendment-2-freeze.json")}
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
    steps = [run(["uv", "sync", "--frozen", "--no-cache", "-p", "3.13"], os.path.join(LOGS, "uv-sync.log"), env, ENV_DIR)]
    py = os.path.join(ENV_DIR, ".venv", "bin", "python")
    s = os.path.join(PKG, "scripts")
    if steps[0]["exit_code"] == 0:
        steps.append({"step": "tests", **run([py, "-m", "pytest", "-q", "-p", "no:cacheprovider", os.path.join(PKG, "tests")],
                                             os.path.join(LOGS, "tests.log"), env, PKG)})
        t0 = time.time()
        rec = integrity.run_with_receipt([py, os.path.join(s, "amendment1.py"), ratings, A1_OUT],
                                         os.path.join(R, f"rerun-amendment-1-run{A}.receipt.json.gz"),
                                         cwd=PKG, timeout=3600, env=env, inputs=(ratings,))
        steps.append({"step": "amendment-1", "cmd": rec["cmd"], "cwd": PKG, "exit_code": rec["returncode"],
                      "seconds": round(time.time() - t0, 1), "log": f"results/rerun-amendment-1-run{A}.receipt.json.gz"})
        steps.append({"step": "amendment-2", **run([py, os.path.join(s, "run_amendment2.py"), ratings, A2_NAME],
                                                   os.path.join(LOGS, "amendment-2.log"), env, PKG)})
    freeze = subprocess.run(["uv", "pip", "freeze", "--python", py], capture_output=True, text=True, env=env).stdout
    with open(DRIVER, "x") as fh:
        json.dump({"attempt": A, "environment": "fresh uv venv from environment/uv.lock (uv sync --frozen --no-cache), "
                                             "UV_NO_CACHE=1, PYTHONDONTWRITEBYTECODE=1, PYTHONPYCACHEPREFIX in the new env dir",
                   "python": py, "packages": freeze.split(), "seal_problems": seals, "steps": steps}, fh, indent=1)
    print(json.dumps(steps, indent=1), flush=True)
    post = []
    waited = time.time()
    while not os.path.exists(SEALED_RECORD) and alive(SEALED_PID) and time.time() - waited < 4 * 3600:
        time.sleep(30)
    post.append({"step": "wait for sealed run record", "found": os.path.exists(SEALED_RECORD),
                 "seconds": round(time.time() - waited, 1)})
    v = os.path.join(PKG, "validate")
    if os.path.exists(SEALED_RECORD):
        if not os.path.exists(os.path.join(R, "rerun-amendment-2.json")):
            post.append({"step": "compare", **run([sys.executable, os.path.join(v, "compare_rerun_a2.py"), A],
                                                  os.path.join(LOGS, "compare.log"), env, PKG)})
        for run_dir, out in (("amendment-2-run1", "amendment-2-validation.json"),
                             (A2_NAME, f"{A2_NAME}-validation.json")):
            if not os.path.exists(os.path.join(R, out)):
                post.append({"step": f"validate {run_dir}", **run(
                    [py, os.path.join(v, "validate_amendment2.py"), ratings, os.path.join(R, run_dir), os.path.join(R, out)],
                    os.path.join(LOGS, f"validate-{run_dir}.log"), env, PKG)})
    with open(POST, "x") as fh:
        json.dump(post, fh, indent=1)
    print(json.dumps(post, indent=1))
    if any(st.get("exit_code", 0) != 0 for st in steps + post):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
