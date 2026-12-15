"""Independent artifact integrity and deserialization replay; not clinical model validation."""
import hashlib
import json
import os
import pathlib
import sys
import traceback
import zipfile
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[1]
MODELS = ROOT / "ai" / "models"
OUT = pathlib.Path(os.getenv("MEDTWIN_AUDIT_OUT", "audit-output"))
OUT.mkdir(parents=True, exist_ok=True)
manifest = json.loads((MODELS / "release_manifest.json").read_text())
research = json.loads((MODELS / "research_registry.json").read_text())["models"]
rows = []
for name, expected in sorted(manifest.items()):
    path = MODELS / name
    row = {"model_artifact": name, "kind": "release", "expected_sha256": expected, "exists": path.is_file()}
    try:
        if not path.is_file():
            raise FileNotFoundError(str(path))
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        row["actual_sha256"] = actual
        if actual != expected:
            raise ValueError("SHA-256 mismatch")
        row["integrity"] = "PASS"
        if name.endswith(".joblib"):
            from ai.model_artifacts import load_verified_joblib
            model = load_verified_joblib(path)
            row["deserialization"] = "PASS"
            row["loaded_type"] = type(model).__name__
            if isinstance(model, dict):
                row["top_level_keys"] = sorted(map(str, model.keys()))[:35]
            row["heldout_prediction_replay"] = "NOT_RUN_DATASET_REQUIRED"
        elif name.endswith(".pt"):
            row["archive_format"] = "ZIP" if zipfile.is_zipfile(path) else "OTHER"
            row["deserialization"] = "NOT_RUN_PYTORCH_REQUIRED"
            row["heldout_prediction_replay"] = "NOT_RUN_DATASET_REQUIRED"
        else:
            row["deserialization"] = "NOT_APPLICABLE"
    except Exception as exc:
        row["integrity"] = row.get("integrity", "FAIL")
        row["deserialization"] = "FAIL" if row["integrity"] == "PASS" else "NOT_RUN"
        row["error"] = str(exc)
    rows.append(row)
for key, item in sorted(research.items()):
    art = item["artifact"]
    name = art["filename"]
    candidates = [MODELS / name]
    extra = os.getenv("MEDTWIN_RESEARCH_ARTIFACT_ROOT")
    if extra:
        candidates.insert(0, pathlib.Path(extra) / name)
    match = next((p for p in candidates if p.is_file()), None)
    row = {"model_artifact": name, "registry_id": key, "kind": "offline_research",
           "expected_sha256": art["sha256"], "exists": bool(match),
           "inference_enabled": item.get("inference_enabled")}
    if match:
        actual = hashlib.sha256(match.read_bytes()).hexdigest()
        row["actual_sha256"] = actual
        row["integrity"] = "PASS" if actual == art["sha256"] else "FAIL"
    else:
        row["integrity"] = "BLOCKED_ARTIFACT_NOT_AVAILABLE"
    row["heldout_prediction_replay"] = "NOT_RUN_DATASET_REQUIRED"
    rows.append(row)
report = {"timestamp_utc": datetime.now(timezone.utc).isoformat(),
          "audit_type": "independent_artifact_integrity_and_deserialization",
          "warning": "Integrity and deserialization are not independent held-out predictive validation.",
          "release_count": len(manifest), "research_count": len(research),
          "results": rows}
(OUT / "all_model_artifacts.json").write_text(json.dumps(report, indent=2))
print(json.dumps({"release": len(manifest), "research": len(research),
                  "release_integrity_pass": sum(r["integrity"] == "PASS" and r["kind"] == "release" for r in rows),
                  "release_load_pass": sum(r.get("deserialization") == "PASS" for r in rows),
                  "research_missing": sum(r["integrity"] == "BLOCKED_ARTIFACT_NOT_AVAILABLE" for r in rows)}, indent=2))
for r in rows:
    print(r["kind"], r["model_artifact"], r["integrity"], r.get("deserialization", ""))
if any(r["kind"] == "release" and r["integrity"] != "PASS" for r in rows):
    sys.exit(1)
if any(r["kind"] == "release" and r["model_artifact"].endswith(".joblib") and r.get("deserialization") != "PASS" for r in rows):
    sys.exit(2)
