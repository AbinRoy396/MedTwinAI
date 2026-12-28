"""Union statement execution across runs of the same source tree.

Inputs are coverage.py JSON reports from separate synthetic test environments.
Each file must have identical executable statement and exclusion sets.
"""
import argparse
import json
from pathlib import Path


def union(reports):
    if not reports or not reports[0]["files"]:
        raise ValueError("coverage reports required")
    sources = reports[0]["files"]
    if any(set(r["files"]) != set(sources) for r in reports):
        raise ValueError("source inventory mismatch")
    files = {}
    for path, source in sources.items():
        statements = set(source["executed_lines"]) | set(source["missing_lines"])
        excluded = set(source["excluded_lines"])
        covered = set()
        for report in reports:
            record = report["files"][path]
            executed, missing = set(record["executed_lines"]), set(record["missing_lines"])
            if executed & missing or executed | missing != statements or set(record["excluded_lines"]) != excluded:
                raise ValueError(f"statement inventory mismatch: {path}")
            covered |= executed
        count = len(statements)
        files[path] = dict(covered_lines=len(covered), num_statements=count,
                           missing_lines=sorted(statements-covered),
                           percent_covered=100*len(covered)/count if count else 100.)
    covered = sum(r["covered_lines"] for r in files.values())
    total = sum(r["num_statements"] for r in files.values())
    if not total:
        raise ValueError("no executable statements")
    return dict(runs=len(reports), totals=dict(covered_lines=covered, num_statements=total,
                                               percent_covered=100*covered/total),
                files=files)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", type=Path, nargs="+")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = union([json.loads(p.read_text(encoding="utf8")) for p in args.reports])
    with args.out.open("x", encoding="utf8") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")
    print(json.dumps(result["totals"]))
