"""Local pre-outcome intake. Checks are necessary, never evidence of independence."""

import argparse, json, re
from pathlib import Path
from datetime import datetime, timezone
from math import isfinite

BASE = Path(__file__).resolve().parents[1] / "ai/evaluation"
ROLES = ("training", "development", "validation", "historical_test", "replication")


def read(rel):
    return json.loads((BASE / rel).read_text(encoding="utf8"))


def token(value):
    if not isinstance(value, str) or not re.fullmatch("[a-f0-9]{64}", value):
        raise ValueError("missing linkage digest")
    return value


def instant(value):
    t = datetime.fromisoformat(value)
    if t.tzinfo is None:
        raise ValueError("timezone required")
    return t.astimezone(timezone.utc)


def intake(plan):
    k = str(plan["model"])
    spec = read("v21/compatibility.json")[k]
    if plan["weights"] != spec["sha256"] or plan["threshold"] != spec["threshold"]:
        raise ValueError("changed operating rule")
    for ref in [
        "authorization",
        "cross_site_linkage",
        "endpoint_review",
        "protocol",
        "training_exclusions",
        "units_review",
        "near_duplicate_review",
    ]:
        token(plan[ref])
    old = read("v21/acquisition.json")
    known = set(
        re.findall(
            "[0-9a-f]{64}",
            json.dumps(
                [
                    old,
                    read("v2/data.json"),
                    read("v2/replay.json"),
                    read("v170/prior_stroke.json"),
                    read("v170/ecg.json"),
                ]
            ),
        )
    )
    source = token(plan["source_sha256"])
    if source in known:
        raise ValueError("previously inspected source")
    parts = plan["history"]
    if set(parts) != set(ROLES) or not parts["training"]:
        raise ValueError("history incomplete")
    fields = ["patient", "record"]
    if k in ("3", "7", "16", "25"):
        fields += ["image", "study"]
    if k in ("6", "7", "26"):
        fields += ["waveform"]
    if k in ("7", "12", "13", "14", "15", "17", "18", "20", "27"):
        fields += ["encounter"]
    seen = {f: set() for f in fields}

    def check(row, new):
        for f in fields:
            h = token(row[f])
            if new and h in seen[f]:
                raise ValueError("duplicate or prior exposure")
            seen[f].add(h)

    for rows in parts.values():
        for row in rows:
            if token(row["source_sha256"]) == source:
                raise ValueError("source reuse")
            check(row, False)
    if not plan["rows"]:
        raise ValueError("empty cohort")
    for r in plan["rows"]:
        if set(r) != set(fields) | {"index", "latest_available", "site"}:
            raise ValueError("unexpected fields or outcomes")
        if not r["site"] or instant(r["latest_available"]) > instant(r["index"]):
            raise ValueError("invalid site or future information")
        check(r, True)
    return dict(
        records=len(plan["rows"]),
        status="MANUAL REVIEW REQUIRED",
        confirmation_authorized=False,
    )


def close_profile(a, b, tolerances):
    if not a or len(a) != len(b) or len(a) != len(tolerances):
        raise ValueError("feature mismatch")
    comparable = False
    for x, y, t in zip(a, b, tolerances):
        if not isfinite(t) or t < 0:
            raise ValueError("invalid tolerance")
        if x is None or y is None:
            if x is not y:
                return False
            continue
        if not isfinite(x) or not isfinite(y):
            raise ValueError("nonfinite")
        if abs(x - y) > t:
            return False
        comparable = True
    return comparable


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(intake(json.loads(args.manifest.read_text(encoding="utf8")))))
    except (OSError, KeyError, ValueError, TypeError, AttributeError):
        raise SystemExit(
            "Intake blocked. Verify schema, exposure, permissions and timing locally."
        ) from None
