import hashlib
import json
from collections import Counter
from pathlib import Path

import pytest

from ai.evidence_gate import decision, digest, preflight


def cohort():
    rows = []
    parts = {}
    for i, part in enumerate(("train", "development", "test")):
        patient = f"fixture-{i}"
        parts[patient] = part
        link = {"subject": patient, "encounter": "enc"}
        rows.append(
            {
                **link,
                "partition": part,
                "index": "2026-01-02T00:00:00Z",
                "outcome": {
                    **link,
                    "at": "2026-01-02T06:00:00Z",
                    "source": "independent",
                    "reference": "dummy",
                    "positive": False,
                    "adjudicated": True,
                },
                "observations": [
                    {
                        **link,
                        "modality": m,
                        "at": "2026-01-01T22:00:00Z",
                        "available": "2026-01-01T23:00:00Z",
                        "sha256": digest([part, m]),
                    }
                    for m in ("structured", "ecg", "image")
                ],
            }
        )
    return rows, {
        "access_receipt": digest(1),
        "source": digest(2),
        "protocol": digest(3),
        "split_manifest": digest(parts),
        "lookback_hours": 12,
        "horizon_hours": 6,
    }


def test_aligned_masks():
    rows, p = cohort()
    test = preflight("fusion", rows, p)[2]
    assert test["mask"]["ecg"] and not test["mask"]["lab"]
    assert "outcome" not in test
    with pytest.raises(ValueError):
        preflight("ddi", rows, p)


@pytest.mark.parametrize(
    "defect",
    ["future", "wrong_patient", "split", "short", "rule", "payload", "missing"],
)
def test_evidence_fails_closed(defect):
    rows, p = cohort()
    r = rows[2]
    obs = r["observations"][0]
    if defect == "future":
        obs["available"] = "2026-01-02T02:00:00Z"
    if defect == "wrong_patient":
        obs["subject"] = "other"
    if defect == "split":
        r["subject"] = rows[0]["subject"]
    if defect == "short":
        r["outcome"]["at"] = "2026-01-02T01:00:00Z"
    if defect == "rule":
        r["outcome"]["source"] = "rule"
    if defect == "payload":
        obs["sha256"] = rows[0]["observations"][0]["sha256"]
    if defect == "missing":
        r["observations"].pop()
    with pytest.raises(ValueError):
        preflight("fusion", rows, p)


def test_no_automatic_promotion():
    evidence = {"status": "PASS", "accuracy": 1}
    assert decision(evidence)["decision"] == "hold"
    for field in decision(evidence)["missing"]:
        evidence[field] = digest(field)
    assert decision(evidence)["decision"] == "manual_verification_only"
    assert not decision(evidence)["clinical_deployment"]
    folder = Path(__file__).resolve().parents[2] / "ai/evaluation/v165"
    rows = json.loads((folder / "inventory.json").read_text())
    candidates = json.loads((folder / "candidates.json").read_text())
    assert Counter(r["status"] for r in rows) == {"PASS": 14, "FAIL": 6, "BLOCKED": 8}
    assert len(candidates) == 11
    assert all(
        not r["diagnostic_approval"] and not r["clinical_deployment"]
        for r in rows + candidates
    )


def test_medication_concurrent_pair():
    rows, p = cohort()
    for row in rows:
        row["observations"] = [
            {
                **row["observations"][0],
                "modality": "medication",
                "drug": drug,
                "dose": 1,
                "unit": "fixture",
                "route": "fixture",
                "context": "fixture",
                "concurrent_review": True,
                "end": "2026-01-03T00:00:00Z",
                "sha256": digest([row["subject"], drug]),
            }
            for drug in ["A", "B"]
        ]
    assert len(preflight("ddi", rows, p)) == 3
    rows[0]["observations"][0]["dose"] = -1
    with pytest.raises(ValueError):
        preflight("ddi", rows, p)


def test_research_stress_evidence():
    folder = Path(__file__).resolve().parents[2] / "ai/evaluation/v18"
    ecg = json.loads((folder / "ecg.json").read_text())
    assert (
        ecg["subjects"] == 320
        and ecg["prior_subject_overlap"] == ecg["prior_signal_overlap"] == 0
    )
    for name, block in ecg["stress"].items():
        assert block["retained"] + sum(block["rejections"].values()) == 320
        for tag in ("original", "candidate"):
            assert sum(block[tag]["raw"]["confusion_tn_fp_fn_tp"]) == 320
            if name in ("lead_loss", "motion_proxy", "clipping"):
                assert block[tag]["accepted"] is None and block["retained"] == 0
    for site in json.loads((folder / "sepsis.json").read_text())["sites"].values():
        assert site["false_per_patient_day"] == pytest.approx(
            24 * site["false_alerts"] / site["hourly"]["sample_count"]
        )
        assert site["clinical_lead_time"] is None


def test_retention_migration_order():
    names = sorted(
        p.stem for p in (Path(__file__).parents[1] / "migrations").glob("*.sql")
    )
    assert (
        names.index("999_ecg_clinician_reviews")
        < names.index("999_review_integrity")
        < names.index("999_review_retention")
    )


def test_research_provenance_manifest():
    root = Path(__file__).resolve().parents[2]
    manifest = json.loads((root / "ai/evaluation/v165/manifest.json").read_text())
    assert len(manifest["sha256_lf"]) >= 13
    for name, expected in manifest["sha256_lf"].items():
        data = (root / name).read_bytes().replace(b"\r\n", b"\n")
        assert hashlib.sha256(data).hexdigest() == expected, name
