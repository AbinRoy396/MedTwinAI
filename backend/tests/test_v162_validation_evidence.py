"""Regression checks for the v1.6.2 complete model audit export."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.v16_validate_models import RELEASE_ALIASES


def test_v162_inventory_and_status_counts_are_fail_closed():
    report = json.loads((ROOT / "ai/evaluation/v162_all_model_results.json").read_text(encoding="utf-8"))
    manifest = json.loads((ROOT / "ai/models/release_manifest.json").read_text(encoding="utf-8"))
    assert report["denominator"] == len(report["models"]) == 28
    assert report["counts"] == {"PASS": 14, "FAIL": 5, "BLOCKED": 9}
    assert len({row["model_id"] for row in report["models"]}) == 28
    assert all(row["validation"] in {"PASS", "FAIL", "BLOCKED"} for row in report["models"])
    release = [row for row in report["models"] if row.get("provenance")]
    assert len(release) == 14
    for row in release:
        evidence = row["provenance"]
        assert row["artifact_sha256"] and row["artifact"]
        assert evidence["source_scripts"]
        assert evidence["target_definition"]
        assert evidence["preprocessing"]
        assert evidence["split"]
        assert evidence["provenance_completeness"]
        artifact_name = Path(row["artifact"]).name
        assert row["artifact_sha256"] == manifest[artifact_name]
        for source in evidence["source_scripts"]:
            assert source["sha256"]
            source_bytes = (ROOT / source["path"]).read_bytes().replace(b"\r\n", b"\n")
            assert hashlib.sha256(source_bytes).hexdigest() == source["sha256"]


def test_external_failures_are_exact_artifacts_and_reproducible_sources():
    report = json.loads((ROOT / "ai/evaluation/v162_all_model_results.json").read_text(encoding="utf-8"))
    expected = {"release:ckd_model.joblib", "release:diabetes_model.joblib", "release:liver_disease_model.joblib", "release:cxr_model_chexpert.pt"}
    rows = {row["model_id"]: row for row in report["models"]}
    for model_id in expected:
        row = rows[model_id]
        assert row["validation"] == "FAIL"
        assert row["evidence_route"] == "NEW INDEPENDENT EVALUATION"
        assert row["artifact_sha256"] and row["dataset_sha256"]
        assert row["test_samples"] and row["positive_cases"]
        assert row["confusion_matrix"]
        assert row["confidence_intervals"]
        artifact = ROOT / row["artifact"]
        assert hashlib.sha256(artifact.read_bytes()).hexdigest() == row["artifact_sha256"]


def test_cxr_evaluation_uses_official_patient_disjoint_validation_subset():
    report = json.loads((ROOT / "ai/evaluation/v162_all_model_results.json").read_text(encoding="utf-8"))
    row = next(r for r in report["models"] if r["model_id"] == "release:cxr_model_chexpert.pt")
    evidence = row["external_evaluation"]
    assert row["validation"] == "FAIL"
    assert evidence["images"] == row["test_samples"] == 234
    assert evidence["patients"] == 200
    assert evidence["train_csv_patient_overlap"] == 0
    assert evidence["checkpoint_metadata"]["version"] == "1.0-chexpert-dev-stub"
    assert len(evidence["class_metrics"]) == 7
    assert evidence["dataset_manifest_sha256"]


def test_heart_historical_replay_is_reproduced_but_fails_independence_checks():
    report = json.loads((ROOT / "ai/evaluation/v162_all_model_results.json").read_text(encoding="utf-8"))
    row = next(r for r in report["models"] if r["model_id"] == "release:heart_disease_model.joblib")
    replay = row["historical_replay"]["historical_replay"]
    assert row["validation"] == "FAIL"
    assert row["evidence_route"] == "HISTORICAL HOLDOUT REPRODUCED"
    assert replay["embedded_metrics_exactly_reproduced"]
    assert replay["exact_duplicate_test_feature_rows_also_in_train"] == 86
    assert replay["preprocessing_fit_before_split"]
    assert not replay["feature_contract_matches_preprocessor"]
    assert report["new_historical_holdouts_reproduced"] == 1


def test_unresolved_models_have_no_invented_test_metrics():
    report = json.loads((ROOT / "ai/evaluation/v162_all_model_results.json").read_text(encoding="utf-8"))
    for row in report["models"]:
        if row["validation"] == "BLOCKED":
            assert row["evidence_route"] == "NO VALID EVALUATION AVAILABLE"
            assert row.get("test_samples") is None
            assert row.get("accuracy") is None
            assert row.get("required_action")


def test_cli_release_aliases_resolve_to_one_inventory_artifact():
    report = json.loads((ROOT / "ai/evaluation/v162_all_model_results.json").read_text(encoding="utf-8"))
    ids = {row["model_id"] for row in report["models"]}
    assert set(RELEASE_ALIASES.values()) <= ids
    assert RELEASE_ALIASES["release_ecg"] == "release:ecg_model_ptbxl.pt"
    assert RELEASE_ALIASES["release_stroke"] == "release:stroke_model.joblib"
