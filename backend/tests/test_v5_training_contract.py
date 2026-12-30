"""Only synthetic rows and private temporary candidate bytes."""

from dataclasses import replace
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import shutil

import pytest

from scripts.v5_candidate_stage import CandidateStage, original_row
from scripts.v5_partition_audit import Record
from scripts.v5_training_contract import Plan, compare_evaluations, evaluate_frozen, fit_candidate


START = datetime(2025, 1, 1, tzinfo=timezone.utc)


def fixture(model_id):
    features = tuple(original_row(model_id)["features"])
    categorical = tuple(name for name in features if name in {
        "sex", "cp", "fbs", "restecg", "exang", "slope", "ca", "thal",
        "RIAGENDR", "BPQ020",
    })
    numeric = tuple(name for name in features if name not in categorical)
    limits = {name: (0, 100) for name in features}
    plan = Plan(model_id, features, numeric, categorical, limits, "synthetic-v1", folds=3, seed=29)
    partitions = {}
    for partition, count in (("train", 24), ("calibration", 10), ("evaluation", 10)):
        rows = []
        for index in range(count):
            name = f"synthetic-{partition}-{index}"
            values = {feature: (index % 2 + 1 if feature in categorical else
                                20 + index % 2 * 10 + index % 5) for feature in features}
            stamp = START + timedelta(days=index)
            rows.append(Record(name, name + "-encounter", sha256(name.encode()).hexdigest(),
                               stamp, stamp, index % 2, values, acquisition=name + "-acquisition"))
        partitions[partition] = rows
    return plan, partitions, {name: START + timedelta(days=40) for name in partitions}


@pytest.mark.parametrize("model_id", [19, 28])
def test_configured_training_beyond_four_endpoints_is_private_and_relocatable(model_id, tmp_path):
    plan, partitions, cutoffs = fixture(model_id)
    raw, receipt = fit_candidate(partitions, cutoffs, plan)
    assert sha256(raw).hexdigest() == receipt["artifact_sha256"]
    assert receipt["original_sha256"] == original_row(model_id)["sha256"]
    assert receipt["dataset_version"] == "synthetic-v1" and len(receipt["experiment_id"]) == 64
    assert len(receipt["source_commit"]) == 40 and receipt["code_sha256"]
    assert receipt["fitted_classes"] == [0, 1]
    assert receipt["train_count"] == 24 and receipt["calibration_count"] == 10
    assert receipt["evaluation_count"] == 10
    assert receipt["decision"] == "candidate_hold"
    assert receipt["clinical"] is receipt["runtime_available"] is receipt["independent_validation"] is False
    assert not any("synthetic-train-" in str(value) for value in receipt.values())
    result = evaluate_frozen(raw, receipt, partitions["evaluation"], plan)
    assert result["metrics"]["n"] == 10
    assert result["artifact_sha256"] == receipt["artifact_sha256"]
    assert result["candidate_promoted"] is result["clinical"] is result["independent_validation"] is False
    comparison = compare_evaluations(result, result)
    assert comparison["delta"]["brier"] == 0 and not comparison["paired_inference_available"]
    with pytest.raises(ValueError, match="Incomparable"):
        compare_evaluations(result, dict(result, evaluation_manifest_sha256="0"*64))
    tampered = list(partitions["evaluation"])
    tampered[0] = replace(tampered[0], label=1-tampered[0].label)
    with pytest.raises(ValueError, match="manifest"):
        evaluate_frozen(raw, receipt, tampered, plan)
    with pytest.raises(ValueError, match="manifest"):
        evaluate_frozen(raw+b"tampered", receipt, partitions["evaluation"], plan)
    with pytest.raises(ValueError, match="manifest"):
        evaluate_frozen(raw, receipt, partitions["evaluation"],
                        replace(plan, seed=plan.seed+1))
    changed = dict(receipt, environment={**receipt["environment"], "scikit_learn": "0.0"})
    with pytest.raises(ValueError, match="manifest"):
        evaluate_frozen(raw, changed, partitions["evaluation"], plan)

    source = tmp_path / "private-candidate.bin"
    source.write_bytes(raw)
    stage = CandidateStage(tmp_path / "private-stage")
    stage.register(f"synthetic-{model_id}", source, model_id=model_id,
                   features=list(plan.features), threshold=receipt["threshold"],
                   preprocessing="fold-local-v1")
    stage.select(f"synthetic-{model_id}")
    copied = tmp_path / "relocated-stage"
    shutil.copytree(stage.root, copied)
    assert CandidateStage(copied).selected_bytes() == raw


def test_pre_fit_partition_audit_blocks_identity_alias_content_and_image_overlap(monkeypatch):
    plan, partitions, cutoffs = fixture(28)
    called = False
    from scripts import v5_training_contract as training
    original = training.cross_val_predict

    def observed(*args, **kwargs):
        nonlocal called
        called = True
        return original(*args, **kwargs)

    monkeypatch.setattr(training, "cross_val_predict", observed)
    base = partitions["evaluation"][0]
    for change, options in (
        ({"subject": partitions["train"][0].subject}, {}),
        ({"subject": "hidden-alias"}, {"aliases": {"hidden-alias": partitions["train"][0].subject}}),
        ({"acquisition": partitions["train"][0].acquisition}, {}),
        ({"source_sha256": partitions["train"][0].source_sha256}, {}),
        ({"image_signature": 5}, {}),
        ({"available": START + timedelta(days=50)}, {}),
    ):
        affected = {key: list(value) for key, value in partitions.items()}
        affected["evaluation"][0] = replace(base, **change)
        if change == {"image_signature": 5}:
            affected["train"][0] = replace(affected["train"][0], image_signature=5)
        with pytest.raises(ValueError):
            fit_candidate(affected, cutoffs, plan, **options)
        assert called is False
