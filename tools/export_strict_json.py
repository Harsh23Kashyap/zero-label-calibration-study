"""Export strict JSON companions for archived non-finite numeric values.

Original evidence is never changed. Non-finite values become null, with their
original spelling and JSON Pointer recorded in the companion manifest.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = json.loads((ROOT / "strict-json-sources.json").read_text())

def sha(data):
    return hashlib.sha256(data).hexdigest()

def convert(value, pointer="", changes=None):
    if isinstance(value, float) and not math.isfinite(value):
        changes.append({"pointer": pointer, "original": "NaN" if math.isnan(value) else ("Infinity" if value > 0 else "-Infinity")})
        return None
    if isinstance(value, dict):
        return {k: convert(v, pointer + "/" + k.replace("~", "~0").replace("/", "~1"), changes) for k, v in value.items()}
    if isinstance(value, list):
        return [convert(v, pointer + "/" + str(i), changes) for i, v in enumerate(value)]
    return value

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    files = {}
    for rel in SOURCES:
        raw = (ROOT / rel).read_bytes()
        changes = []
        result = convert(json.loads(raw), changes=changes)
        if not changes:
            raise ValueError("source has no non-finite values: " + rel)
        data = (json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()
        dest = "interop/" + rel
        files[dest] = data
    manifest = {"policy": "Non-finite numeric values are represented as null. Original evidence remains unchanged.", "files": []}
    for rel in SOURCES:
        raw = (ROOT / rel).read_bytes()
        changes = []
        convert(json.loads(raw), changes=changes)
        dest = "interop/" + rel
        manifest["files"].append({"source": rel, "source_sha256": sha(raw), "export": dest,
                                  "export_sha256": sha(files[dest]), "replacements": changes})
    files["interop/manifest.json"] = (json.dumps(manifest, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()
    for rel, data in files.items():
        dest = ROOT / rel
        if args.write:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        elif not dest.is_file() or dest.read_bytes() != data:
            raise SystemExit("export mismatch: " + rel)
        json.loads(data, parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))
    print(f"Verified {len(SOURCES)} strict JSON companions")

if __name__ == "__main__":
    main()
