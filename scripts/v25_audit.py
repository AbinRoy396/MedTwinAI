import collections
import json
import math
from pathlib import Path

from scripts import v164 as v
from scripts.v167_policy import LIMIT

root = Path("ai/evaluation")
d = json.loads((root / "v21/compatibility.json").read_text())
r = dict()
for name in ["v169", "v17", "v170", "v2", "v21", "v22", "v23", "v24"]:
    files = sorted((root / name).rglob("*.json"))
    for p in files:
        json.loads(p.read_text(encoding="utf-8-sig"))
    r[name] = len(files)
assert len(d) == len(v.ROWS) == 28
out = {}
for i, row in d.items():
    assert row["sha256"] == v.sha(v.ROWS[i]["artifact"]) == v.ROWS[i]["sha256"]
    out[i] = {
        k: row.get(k)
        for k in [
            "name",
            "sha256",
            "technical",
            "performance",
            "independent",
            "threshold",
            "training_source",
            "preprocessing",
        ]
    }
    if i in ("2", "5", "8", "16", "22", "24"):
        out[i]["precision_plan"] = [
            math.ceil(1.96**2 * p * (1 - p) / 0.05**2) for p in LIMIT[int(i)][:2]
        ]
        print(i, row["name"], row["threshold"], out[i]["precision_plan"])
print(r)
print(
    [
        collections.Counter(x[k] for x in d.values())
        for k in ["technical", "performance", "independent"]
    ]
)
(root / "v25/matrix.json").write_text(json.dumps(out, indent=2) + "\n")
