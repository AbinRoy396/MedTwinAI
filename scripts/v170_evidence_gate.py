"""Read-only evidence gate for all 28 original models.

Run: python -m scripts.v170_evidence_gate
Does not execute inference, obtain patient data, or change acceptance decisions.
"""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "ai" / "evaluation" / "v169" / "decisions.json"
PROVENANCE = ROOT / "ai" / "evaluation" / "v169" / "dataset_provenance.json"
NEAR_PASS = {2, 5, 8, 16, 22, 24}
ENDPOINT_BLOCKED = {6, 7, 12, 13, 14, 15, 17, 18}


def audit(decisions, provenance):
    expected = {str(i) for i in range(1, 29)}
    if set(decisions) != expected:
        raise ValueError("Decision inventory must contain exactly original IDs 1..28")
    rows = []
    hashes = set()
    for key in sorted(decisions, key=int):
        item = decisions[key]
        digest = item.get("sha256")
        if not isinstance(digest, str) or len(digest) != 64 or digest in hashes:
            raise ValueError("Missing or duplicate artifact SHA256: " + key)
        hashes.add(digest)
        status = item.get("status")
        if status not in {"PASS", "FAIL", "BLOCKED", "NOT EVALUATED"}:
            raise ValueError("Unknown original status: " + key)
        panels = item.get("panels") or []
        numerical_failures = any(bool(v) for v in (item.get("failures") or {}).values())
        verified_panels = bool(panels) and all(p.get("verified") is True for p in panels)
        if item.get("accepted") and (status != "PASS" or numerical_failures or not verified_panels):
            raise ValueError("Unsupported acceptance: " + key)
        if status == "PASS" and (numerical_failures or not verified_panels or not item.get("accepted")):
            raise ValueError("PASS missing numerical or identity evidence: " + key)
        idx = int(key)
        if idx in NEAR_PASS:
            manifest = provenance.get(key) or {}
            identity = manifest.get("patient_ids") is True
            if not identity and status == "PASS":
                raise ValueError("Near-pass model lacks patient IDs: " + key)
            priority = "recover_patient_identity"
        elif idx in ENDPOINT_BLOCKED:
            priority = "recover_endpoint_and_inputs"
        elif status == "FAIL":
            priority = "numerical_recovery"
        else:
            priority = "verify_external_evidence"
        rows.append({
            "id": idx, "model": item["model"], "status": status,
            "inference_executed": bool(item.get("inference")),
            "usable_benchmark": bool(panels),
            "subject_separation_recorded": bool(item.get("verified")),
            "all_panels_verified": verified_panels,
            "numerical_failures_recorded": numerical_failures,
            "priority": priority,
            "next_action": item.get("next"),
            "original_sha256": digest,
        })
    counts = Counter(row["status"] for row in rows)
    return {
        "source": "v169 original-model evidence; read-only v170 audit",
        "counts": dict(sorted(counts.items())),
        "total": len(rows),
        "with_usable_benchmark": sum(row["usable_benchmark"] for row in rows),
        "with_recorded_subject_separation": sum(row["subject_separation_recorded"] for row in rows),
        "note": "No new inference or independent validation performed; status unchanged.",
        "models": rows,
    }


def main():
    decisions = json.loads(SOURCE.read_text(encoding="utf-8-sig"))
    provenance = json.loads(PROVENANCE.read_text(encoding="utf-8-sig"))
    print(json.dumps(audit(decisions, provenance), indent=2))


if __name__ == "__main__":
    main()
