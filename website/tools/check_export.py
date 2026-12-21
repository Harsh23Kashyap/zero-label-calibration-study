"""Check an audit record exported by the site against the data it claims to come from.

Usage: python3 website/tools/check_export.py <record.json> [data.json]
Exit 0 and print PASS when every value, the data hash and the claim ids match; exit 1 otherwise.
"""
import hashlib
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATA = [os.path.join(HERE, "..", "dist", "data.json"), os.path.join(HERE, "..", "public", "data.json")]


def reject_nonfinite(value):
    raise ValueError(f"non-finite JSON number: {value}")


def finite_number(value):
    return type(value) is int or (type(value) is float and math.isfinite(value))


def same_value(actual, expected):
    """Compare JSON values without treating booleans as the numbers 0 and 1."""
    if isinstance(expected, dict):
        return (isinstance(actual, dict) and actual.keys() == expected.keys()
                and all(same_value(actual[k], v) for k, v in expected.items()))
    if isinstance(expected, list):
        return (isinstance(actual, list) and len(actual) == len(expected)
                and all(same_value(a, b) for a, b in zip(actual, expected)))
    if type(expected) in (int, float):
        return finite_number(actual) and actual == expected
    return type(actual) is type(expected) and actual == expected


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    data_path = argv[2] if len(argv) > 2 else next((p for p in DEFAULT_DATA if os.path.exists(p)), None)
    if data_path is None:
        print("FAIL no data.json found; build the site or supply its path")
        return 1
    try:
        with open(argv[1]) as f:
            rec = json.load(f, parse_constant=reject_nonfinite)
        with open(data_path) as f:
            data = json.load(f, parse_constant=reject_nonfinite)
    except (OSError, UnicodeError, ValueError) as error:
        print(f"FAIL unable to read JSON input ({type(error).__name__})")
        return 1
    if not isinstance(rec, dict) or not isinstance(data, dict):
        print("FAIL record and data must be JSON objects")
        return 1
    if type(rec.get("schema")) is not int or rec["schema"] != 1:
        print("FAIL record schema must be the integer 1")
        return 1
    required_target = {"name", "rules", "truth", "judge_reranked", "control_300", "check", "audit", "nested", "budget"}
    if (type(data.get("schema")) is not int or data["schema"] != 4
            or not isinstance(data.get("data_sha256"), str)
            or not isinstance(data.get("package_version"), str)
            or not isinstance(data.get("claims"), list)
            or not all(isinstance(c, dict) and isinstance(c.get("id"), str) for c in data["claims"])
            or not isinstance(data.get("targets"), list)
            or not data["targets"]
            or not all(isinstance(t, dict) and required_target <= t.keys()
                       and isinstance(t["rules"], dict) for t in data["targets"])):
        print("FAIL unexpected study data shape")
        return 1
    claim_ids = rec.get("claim_ids")
    if not isinstance(claim_ids, list) or not all(isinstance(x, str) for x in claim_ids):
        print("FAIL claim_ids must be an array of strings")
        return 1
    if not all(isinstance(rec.get(key), str) for key in ("system", "rule", "method")):
        print("FAIL system, rule and method must be strings")
        return 1
    interval = rec.get("interval")
    if not isinstance(interval, dict) or not all(finite_number(interval.get(key)) for key in ("lo", "hi")) or not finite_number(rec.get("truth")):
        print("FAIL interval bounds and truth must be finite numbers")
        return 1
    problems = []
    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data["data_sha256"]:
        problems.append("data.json does not match its own data_sha256")
    if rec.get("data_sha256") != data["data_sha256"]:
        problems.append("record data_sha256 differs from data.json")
    if rec.get("package_version") != data["package_version"]:
        problems.append("package_version differs")
    known = {c["id"] for c in data["claims"]}
    if not rec.get("claim_ids") or not set(rec["claim_ids"]) <= known:
        problems.append("claim ids missing or unknown")
    target = next((t for t in data["targets"] if t["name"] == rec.get("system")), None)
    if target is None:
        problems.append(f"unknown system {rec.get('system')!r}")
    else:
        rule = target["rules"].get(rec.get("rule"))
        if not isinstance(rule, dict) or rec.get("method") not in ("strat", "unstrat") or rec["method"] not in rule or "n_sources" not in rule:
            problems.append("unknown rule or method")
        else:
            want = {"truth": target["truth"], "judge_reranked": target["judge_reranked"], "n_sources": rule["n_sources"],
                    "interval": rule[rec["method"]], "control_300": target["control_300"], "check": target["check"],
                    "audit": target["audit"], "nested": target["nested"], "budget": target["budget"]}
            for key, value in want.items():
                if not same_value(rec.get(key), value):
                    problems.append(f"{key} differs from data.json")
            iv = rec.get("interval") or {}
            if iv and iv.get("covers") != (iv.get("lo", 1) <= rec.get("truth", -1) <= iv.get("hi", 0)):
                problems.append("covers flag disagrees with the interval and the true rate")
    for p in problems:
        print("FAIL", p)
    print("export check", "FAIL" if problems else "PASS", rec.get("system"), rec.get("method"), rec.get("rule"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
