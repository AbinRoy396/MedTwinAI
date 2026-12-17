"""v1.7.0 evidence gate invariants; no clinical acceptance inferred."""
import json
from pathlib import Path

import pytest

from scripts.v170_evidence_gate import ROOT, audit


def fixtures():
    folder = ROOT / "ai" / "evaluation" / "v169"
    return (
        json.loads((folder / "decisions.json").read_text(encoding="utf-8-sig")),
        json.loads((folder / "dataset_provenance.json").read_text(encoding="utf-8-sig")),
    )


def test_all_28_originals_reconciled_without_status_promotion():
    decisions, provenance = fixtures()
    report = audit(decisions, provenance)
    assert report["total"] == 28
    assert report["counts"] == {"BLOCKED": 14, "FAIL": 14}
    assert report["with_usable_benchmark"] == 20
    assert report["with_recorded_subject_separation"] == 6
    assert sum(r["priority"] == "recover_patient_identity" for r in report["models"]) == 6
    assert sum(r["priority"] == "recover_endpoint_and_inputs" for r in report["models"]) == 8


def test_duplicate_hash_rejected():
    decisions, provenance = fixtures()
    decisions["2"]["sha256"] = decisions["1"]["sha256"]
    with pytest.raises(ValueError, match="duplicate"):
        audit(decisions, provenance)


def test_unsupported_pass_rejected():
    decisions, provenance = fixtures()
    decisions["2"]["status"] = "PASS"
    decisions["2"]["accepted"] = True
    with pytest.raises(ValueError, match="PASS missing|lacks patient IDs"):
        audit(decisions, provenance)


def test_inventory_gap_rejected():
    decisions, provenance = fixtures()
    decisions.pop("28")
    with pytest.raises(ValueError, match="inventory"):
        audit(decisions, provenance)


@pytest.mark.parametrize("field,value", [
    ("sha256", "z" * 64),
    ("sha256", "a" * 64),
    ("failures", {}),
    ("panels", []),
    ("accepted", "false"),
])
def test_archive_drift_rejected(field, value):
    decisions, provenance = fixtures()
    decisions["26"][field] = value
    with pytest.raises(ValueError):
        audit(decisions, provenance)


def test_verified_exposed_panels_cannot_inherit_candidate_pass():
    decisions, provenance = fixtures()
    row = decisions["26"]
    assert all(p["verified"] for p in row["panels"])
    row.update(status="PASS", accepted=True, failures={})
    provenance["26"] = {"patient_ids": True}
    with pytest.raises(ValueError, match="untouched"):
        audit(decisions, provenance)


def test_provenance_drift_rejected():
    decisions, provenance = fixtures()
    provenance["2"]["patient_ids"] = True
    with pytest.raises(ValueError, match="provenance"):
        audit(decisions, provenance)
