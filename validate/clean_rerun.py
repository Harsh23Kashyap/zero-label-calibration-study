"""Clean rerun driver: fresh venv from the sealed uv.lock, caches off, every run re-executed into new directories.

Usage: python3 validate/clean_rerun.py <ratings.csv> [attempt]
Writes rerun-env<sfx>/ (new venv), results/rerun-logs<sfx>/ and results/rerun-driver<sfx>.json, where sfx is
"" for attempt 1 and "-<attempt>" otherwise. Stops if any of them exists, so a failed attempt stays on disk.
It only starts the package's own scripts as subprocesses; it imports none of them.
"""
import json
import os
import shutil
import subprocess
import sys
import time

PKG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ATTEMPT = sys.argv[2] if len(sys.argv) > 2 else "1"
SFX = "" if ATTEMPT == "1" else f"-{ATTEMPT}"
ENV_DIR = os.path.join(PKG, f"rerun-env{SFX}")
LOGS = os.path.join(PKG, "results", f"rerun-logs{SFX}")
DRIVER = os.path.join(PKG, "results", f"rerun-driver{SFX}.json")


def run(cmd, log, env, cwd):
    t0 = time.time()
    with open(log, "x") as fh:
        rc = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT, env=env, cwd=cwd).returncode
    return {"cmd": cmd, "cwd": cwd, "log": os.path.relpath(log, PKG), "exit_code": rc, "seconds": round(time.time() - t0, 1)}


def main():
    ratings = os.path.abspath(sys.argv[1])
    for p in (ENV_DIR, LOGS, DRIVER):
        if os.path.exists(p):
            raise SystemExit(f"{p} exists; a clean rerun never reuses a previous one")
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
    r = os.path.join(PKG, "results")
    plan = [
        ("tests", [py, "-m", "pytest", "-q", "-p", "no:cacheprovider", os.path.join(PKG, "tests")]),
        ("extension", [py, os.path.join(s, "run_extension.py"), ratings, f"rerun-extension-run{ATTEMPT}"]),
        ("baseline", [py, os.path.join(s, "baseline.py"), ratings, os.path.join(r, f"rerun-baseline-dev-run{ATTEMPT}")]),
        ("baseline-diag", [py, os.path.join(s, "baseline_diag.py"), ratings, os.path.join(r, f"rerun-baseline-diag-run{ATTEMPT}")]),
        ("dev-check", [py, os.path.join(s, "dev_check.py"), ratings, os.path.join(r, f"rerun-dev-check-run{ATTEMPT}")]),
        ("diag-control50", [py, os.path.join(s, "diag_control50.py"), ratings, os.path.join(r, f"rerun-diag-control50-run{ATTEMPT}")]),
    ]
    if steps[0]["exit_code"] == 0:
        for name, cmd in plan:
            steps.append({"step": name, **run(cmd, os.path.join(LOGS, f"{name}.log"), env, PKG)})
    freeze = subprocess.run(["uv", "pip", "freeze", "--python", py], capture_output=True, text=True, env=env).stdout
    with open(DRIVER, "x") as fh:
        json.dump({"attempt": ATTEMPT, "environment": "fresh uv venv from environment/uv.lock (uv sync --frozen --no-cache), "
                                  "UV_NO_CACHE=1, PYTHONDONTWRITEBYTECODE=1, PYTHONPYCACHEPREFIX in the new env dir",
                   "python": py, "packages": freeze.split(), "steps": steps}, fh, indent=1)
    print(json.dumps(steps, indent=1))
    if any(st["exit_code"] != 0 for st in steps):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
