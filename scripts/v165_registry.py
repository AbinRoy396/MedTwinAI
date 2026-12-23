"""Inventory verified artifacts, never register them for runtime use."""

import hashlib
import json
from importlib.metadata import version
from pathlib import Path
from platform import platform, python_version

from ai.evidence_gate import decision
from scripts.v165_fetch import PRIOR, ROOT

BASE = Path("ai/evaluation")
DEST = BASE / "v165"


def read(name):
    return json.loads((BASE / name).read_text(encoding="utf8"))


def check(file, expected):
    if hashlib.sha256(Path(file).read_bytes()).hexdigest() != expected:
        raise ValueError("Unregistered artifact bytes")


def registry():
    inventory = []
    candidates = []
    rows = read("v163_full_revalidation/fresh_evaluation_results.json")
    if len(rows) != 28 or len({r["model_id"] for r in rows.values()}) != 28:
        raise ValueError("Invalid inventory")
    for k, row in rows.items():
        check(row["artifact"], row["sha256"])
        task = {
            "19": "Cleveland coronary disease status",
            "6": "five diagnostic superclass ECG probe",
            "26": "binary ECG abnormality",
            "18": "synthetic score without verified endpoint",
            "17": "synthetic static label",
        }.get(k, row["task"])
        inventory.append(
            {
                "row": int(k),
                "id": row["model_id"],
                "artifact": row["sha256"],
                "status": row["status"],
                "use": f"Offline research only — {task}. No patient care.",
                "diagnostic_approval": False,
                "clinical_deployment": False,
            }
        )

    def add(root, item, parents, scope):
        check(root / item["artifact"], item["sha256"])
        if item["sha256"] in {r["artifact"] for r in inventory}:
            raise ValueError("Original reused")
        candidates.append(
            {
                "name": item["artifact"],
                "artifact": item["sha256"],
                "parents": parents,
                "scope": scope,
                **decision({"artifact": item["sha256"]}),
            }
        )

    for item in read("v164/recovery.json").values():
        add(
            PRIOR,
            item,
            [item["parent"]],
            "site replay" if item["independent"] else "development",
        )
        if "balanced_experiment" in item:
            add(PRIOR, item["balanced_experiment"], [item["parent"]], "development")
    for item in read("v17/experiments.json")["development"].values():
        add(ROOT, item, item["parent"], "nested development")
    for key, item in (("inventory", inventory), ("candidates", candidates)):
        (DEST / (key + ".json")).write_text(
            json.dumps(item, indent=2) + "\n", encoding="utf8"
        )

    paths = [
        "ai/evaluation/v165/inventory.json",
        "ai/evaluation/v165/candidates.json",
        "ai/evaluation/v17/experiments.json",
        "ai/evaluation/v18/ecg.json",
        "ai/evaluation/v18/sepsis.json",
        "ai/evaluation/v19/protocol.md",
        "ai/evaluation/v163_full_revalidation/fresh_evaluation_results.json",
        "ai/evaluation/v164/recovery.json",
        "scripts/v165_fetch.py",
        "scripts/v17_recovery.py",
        "scripts/v18_audit.py",
        "ai/ecg_quality.py",
        "ai/evidence_gate.py",
    ]
    manifest = {
        "baseline": "1506629",
        "seeds": {"ecg": 165, "nested_cv": 170, "bootstrap": 163},
        "python": python_version(),
        "platform": platform(),
        "packages": {
            k: version(k)
            for k in [
                "numpy",
                "scikit-learn",
                "torch",
                "pandas",
                "joblib",
                "threadpoolctl",
            ]
        },
        "sha256_lf": {
            k: hashlib.sha256(Path(k).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for k in paths
        },
    }
    (DEST / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf8"
    )


if __name__ == "__main__":
    registry()
