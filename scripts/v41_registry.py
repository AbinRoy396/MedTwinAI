"""Read-only reconciliation of the frozen V4 research edition."""
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def reconcile_table(records, table):
    rows = [[field.strip() for field in line.split("|")]
            for line in table.splitlines() if re.match(r"^\d+\s*\|", line)]
    if len(records) != 28 or len(rows) != 28:
        raise ValueError("expected all 28 originals")
    seen = set()
    for index, (model, row) in enumerate(zip(records, rows), 1):
        digest = model["sha256"]
        if not re.fullmatch("[0-9a-f]{64}", digest) or digest in seen:
            raise ValueError(f"invalid or repeated artifact digest at {index}")
        seen.add(digest)
        if type(model["id"]) is not int or model["id"] != index or model["clinical"] is not False:
            raise ValueError(f"invalid research record at {index}")
        fields = [str(index)] + [model[k] for k in (
            "name", "algorithm", "technical", "performance", "independent", "route")]
        fields[2] = fields[2].split("(", 1)[0]
        if len(row) != 11 or row[:3] + row[5:9] != fields:
            raise ValueError(f"V4 table mismatch at {index}")
    counts = {key: Counter(r[key] for r in records)
              for key in ("technical", "performance", "independent")}
    if counts != {"technical": {"PASS": 25, "BLOCKED": 3},
                  "performance": {"PASS": 6, "FAIL": 14, "BLOCKED": 8},
                  "independent": {"FAIL": 14, "BLOCKED": 14}}:
        raise ValueError("historical decision totals changed")
    return counts


def check():
    records = json.loads((ROOT / "ai/evaluation/v4/registry.json").read_text(encoding="utf8"))
    return reconcile_table(records, (ROOT / "docs/V4_MODEL_RESULTS.md").read_text(encoding="utf8"))


if __name__ == "__main__":
    print(json.dumps(check(), sort_keys=True))
