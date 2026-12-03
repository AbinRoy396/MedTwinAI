from dataclasses import replace
from hashlib import sha256
import json

import pytest

from app import model_evaluation as evaluation
from app.disease_risk_readiness import artifact_integrity, model_contract
from app.evaluate_release import historical_reports
from test_disease_risk_readiness import VECTORS


def dataset(tmp_path, model_id="diabetes", *, rows=None, **override):
    contract = model_contract(model_id)
    features = list(VECTORS[model_id])
    data = {"feature_order": list(contract.feature_order), "units": evaluation.MODEL_UNITS[model_id],
            "rows": [{"features": features, "label": 0}] if rows is None else rows, **override}
    raw = json.dumps(data).encode()
    path = tmp_path / "fixture.json"
    path.write_bytes(raw)
    approval = evaluation.DatasetApproval(
        "synthetic-evaluation", sha256(raw).hexdigest(), model_id, contract.version,
        artifact_integrity(contract)[0], "synthetic", "synthetic-test-fixture",
    )
    return path, approval


@pytest.mark.parametrize("model_id", VECTORS)
def test_synthetic_fixtures_execute_approved_releases_without_metrics(tmp_path, model_id):
    contract = model_contract(model_id)
    path, approval = dataset(tmp_path, model_id)
    result = evaluation.evaluate_release(path, replace(approval, calibration_approved=True))
    assert result == evaluation.evaluate_release(path, replace(approval, calibration_approved=True))
    assert result["sample_count"] == 1 and result["evidence_category"] == "synthetic"
    assert result["calibration_status"] == "technical_fixture_only"
    assert "roc_auc" not in result["metrics"] and "predictions" not in result
    assert list(tmp_path.iterdir()) == [path]
    assert artifact_integrity(contract)[0] == approval.artifact_sha256


def test_known_metric_counts_and_calibration(tmp_path):
    metrics = evaluation.classification_metrics([0, 0, 1, 1], [0, 1, 0, 1],
                                                 [0.0, 0.6, 0.4, 1.0], calibration=True)
    assert metrics["confusion_matrix"] == [[1, 1], [1, 1]]
    for key in ("sensitivity", "specificity", "precision_ppv", "npv", "f1", "prevalence"):
        assert metrics[key] == 0.5
    assert metrics["roc_auc"] == 0.75
    assert metrics["average_precision_auprc"] == pytest.approx(5 / 6)
    assert metrics["calibration"]["brier"] == pytest.approx(0.18)
    assert sum(bin["n"] for bin in metrics["calibration"]["reliability_bins"]) == 4
    target = tmp_path / "metric-fixture.png"
    evaluation.reliability_figure({"metrics": metrics}, target)
    assert target.read_bytes().startswith(b"\x89PNG")


def test_single_class_and_empty_metrics():
    result = evaluation.classification_metrics([0, 0], [0, 0], [0.1, 0.2], calibration=True)
    assert result["sensitivity"] is None and result["specificity"] == 1
    assert result["average_precision_auprc"] is None and result["roc_auc"] is None
    assert result["calibration"]["brier"] is None
    with pytest.raises(evaluation.EvaluationError, match="invalid_metric_dimensions"):
        evaluation.classification_metrics([], [], [])


@pytest.mark.parametrize(("overrides", "code"), [
    ({"rows": []}, "empty_or_invalid_dataset"),
    ({"rows": [{"features": []}]}, "invalid_row_or_missing_label"),
    ({"rows": [{"features": [], "label": True}]}, "invalid_row_or_missing_label"),
    ({"rows": [{"features": [3], "label": 1}]}, "invalid_input_dimensions"),
    ({"rows": [{"features": ["3", *VECTORS["diabetes"][1:]], "label": 1}]}, "invalid_feature_values"),
    ({"rows": [{"features": [100, *VECTORS["diabetes"][1:]], "label": 1}]}, "invalid_feature_values"),
    ({"units": {"glucose": "mmol/L"}}, "unit_contract_mismatch"),
    ({"feature_order": ["age", "glucose"]}, "feature_order_mismatch"),
])
def test_invalid_dataset_does_not_score(tmp_path, monkeypatch, overrides, code):
    path, approval = dataset(tmp_path, **overrides)
    monkeypatch.setattr(evaluation, "_score", lambda *args: pytest.fail("invalid dataset reached estimator"))
    with pytest.raises(evaluation.EvaluationError, match=code):
        evaluation.evaluate_release(path, approval)


def test_duplicate_retention_overlap_and_conflicting_labels(tmp_path):
    values = list(VECTORS["diabetes"])
    row = {"features": values, "label": 1}
    path, approval = dataset(tmp_path, rows=[row, row])
    fingerprint = evaluation.feature_digest(values)
    result = evaluation.evaluate_release(path, replace(approval, training_feature_hashes=(fingerprint,)))
    assert result["sample_count"] == 2 and result["exact_duplicate_rows_retained"] == 1
    assert result["training_feature_matches"] == 2
    with pytest.raises(evaluation.EvaluationError, match="training_feature_overlap"):
        evaluation.evaluate_release(path, replace(approval, evidence_category="retrospective_benchmark",
                                                  training_feature_hashes=(fingerprint,)))
    path, approval = dataset(tmp_path, rows=[row, {**row, "label": 0}])
    with pytest.raises(evaluation.EvaluationError, match="conflicting_duplicate_labels"):
        evaluation.evaluate_release(path, approval)


@pytest.mark.parametrize(("artifact", "status"), [
    ((None, "artifact_or_manifest_missing"), "artifact_or_manifest_missing"),
    ((None, "artifact_integrity_unavailable"), "artifact_integrity_unavailable"),
    (("0" * 64, None), "artifact_digest_mismatch"),
])
def test_artifact_preflight(tmp_path, monkeypatch, artifact, status):
    path, approval = dataset(tmp_path)
    monkeypatch.setattr(evaluation, "artifact_integrity", lambda *args: artifact)
    with pytest.raises(evaluation.EvaluationError, match=status):
        evaluation.evaluate_release(path, approval)


def test_dataset_hash_and_sanitized_preprocessing_failure(tmp_path, monkeypatch):
    path, approval = dataset(tmp_path)
    with pytest.raises(evaluation.EvaluationError, match="dataset_integrity_failed"):
        evaluation.evaluate_release(path, replace(approval, dataset_sha256="0" * 64))

    def fail(*args):
        raise RuntimeError("private input")

    monkeypatch.setattr(evaluation, "_score", fail)
    with pytest.raises(evaluation.EvaluationError, match="^evaluation_runtime_failed$"):
        evaluation.evaluate_release(path, approval)


def test_missing_dependency(tmp_path, monkeypatch):
    path, approval = dataset(tmp_path)

    def missing(*args):
        raise ModuleNotFoundError("private location")

    monkeypatch.setattr(evaluation, "version", missing)
    with pytest.raises(evaluation.EvaluationError, match="^runtime_or_artifact_unavailable$"):
        evaluation.evaluate_release(path, approval)


def test_historical_reports_distinguish_site_holdout_and_synthetic():
    reports = {item["model_id"]: item for item in historical_reports()}
    assert set(reports) == set(VECTORS)
    assert reports["heart-disease"]["aggregates"][0]["evidence_category"] == "retrospective_benchmark"
    assert all(row["evidence_category"] == "external_site_holdout"
               for row in reports["heart-disease"]["aggregates"][1:])
    assert reports["stroke-risk"]["aggregates"] == reports["sepsis"]["aggregates"] == []
    assert not any(item["new_labeled_evaluation"] for item in reports.values())


def test_approved_calibration_path_with_controlled_scores(tmp_path, monkeypatch):
    first = list(VECTORS["diabetes"])
    second = [*first[:-1], first[-1] + 1]
    path, approval = dataset(tmp_path, rows=[{"features": first, "label": 0}, {"features": second, "label": 1}])
    monkeypatch.setattr(evaluation, "_score", lambda *args: ([0, 1], [0.2, 0.8]))
    approval = replace(approval, evidence_category="retrospective_benchmark", calibration_approved=True)
    assert evaluation.evaluate_release(path, approval)["calibration_status"] == "not_eligible"
    approved = replace(approval, training_feature_hashes=("0" * 64,))
    result = evaluation.evaluate_release(path, approved)
    assert result["calibration_status"] == "descriptive"
    assert result["metrics"]["calibration"]["brier"] == pytest.approx(0.04)
    assert result["training_feature_matches"] == 0


def test_reject_unexpected_category_and_imputation_sentinel(tmp_path):
    heart = list(VECTORS["heart-disease"])
    heart[2] = 99
    path, approval = dataset(tmp_path, "heart-disease", rows=[{"features": heart, "label": 0}])
    with pytest.raises(evaluation.EvaluationError, match="invalid_feature_values"):
        evaluation.evaluate_release(path, approval)
    diabetes = list(VECTORS["diabetes"])
    diabetes[4] = 0
    path, approval = dataset(tmp_path, rows=[{"features": diabetes, "label": 0}])
    with pytest.raises(evaluation.EvaluationError, match="preprocessing_would_impute"):
        evaluation.evaluate_release(path, approval)
    with pytest.raises(evaluation.EvaluationError, match="invalid_dataset_approval"):
        evaluation.evaluate_release(path, replace(approval, calibration_approved="true"))
