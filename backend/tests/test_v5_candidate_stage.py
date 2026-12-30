"""Synthetic private research staging, immutable events and explicit rollback."""
from hashlib import sha256
from io import BytesIO
import json
import runpy
import sys

import joblib
import pytest

from scripts.v5_candidate_stage import CandidateStage, ROOT, canonical


FEATURES = ["pregnancies", "glucose", "blood_pressure", "skin_thickness",
            "insulin", "bmi", "diabetes_pedigree", "age"]


def artifact(path, value):
    buffer = BytesIO()
    joblib.dump({"synthetic_fixture": value}, buffer)
    path.write_bytes(buffer.getvalue())
    return buffer.getvalue()


def test_offline_selection_rollback_and_missing_candidate(tmp_path):
    source_a, source_b = tmp_path/"a.joblib", tmp_path/"b.joblib"
    raw_a, raw_b = artifact(source_a, 1), artifact(source_b, 2)
    stage = CandidateStage(tmp_path/"stage")
    args = dict(model_id=4, features=FEATURES, threshold=.5,
                preprocessing="median-robust-v1")
    stage.register("candidate-a", source_a, **args)
    stage.register("candidate-b", source_b, **args)
    assert stage.state()["selected"] is None
    with pytest.raises(ValueError, match="no research candidate"):
        stage.selected_bytes()
    stage.select("candidate-a")
    assert stage.selected_bytes() == raw_a
    stage.select("candidate-b")
    assert stage.selected_bytes() == raw_b
    current = stage.state()
    assert current["runtime_available"] is False and current["clinical_approval"] is False
    assert len(current["registered"]) == 2
    assert len(stage.events()) == 4
    assert stage.root.is_relative_to(ROOT) is False
    (stage.root/(sha256(raw_b).hexdigest()+".bin")).unlink()
    with pytest.raises(FileNotFoundError):
        stage.selected_bytes()
    stage.rollback()
    assert stage.state()["selected"] == "candidate-a"
    assert stage.selected_bytes() == raw_a
    assert len(stage.events()) == 5
    assert all("synthetic_fixture" not in p.read_text(encoding="utf8")
               for p in stage.root.glob("*.json"))


def test_stage_rejects_tampering_reuse_and_release_paths(tmp_path):
    source = tmp_path/"candidate.joblib"
    artifact(source, 3)
    stage = CandidateStage(tmp_path/"stage")
    args = dict(model_id=4, features=FEATURES, threshold=.5,
                preprocessing="median-robust-v1")
    with pytest.raises(ValueError, match="outside repository"):
        CandidateStage(ROOT/"ai/models/disallowed")
    with pytest.raises(ValueError, match="feature schema"):
        stage.register("bad", source, **dict(args, features=["glucose"]))
    with pytest.raises(ValueError, match="metadata"):
        stage.register("bad", source, **dict(args, preprocessing="patient name"))
    stage.register("candidate-a", source, **args)
    with pytest.raises(ValueError, match="reused"):
        stage.register("candidate-a", source, **args)
    with pytest.raises(ValueError, match="not registered"):
        stage.select("unregistered")
    event = stage.root/"00000001.json"
    recorded = json.loads(event.read_text(encoding="utf8"))
    recorded["metadata"]["runtime_available"] = True
    event.write_text(json.dumps(recorded), encoding="utf8")
    with pytest.raises(ValueError, match="event integrity"):
        stage.state()
    recorded["event_sha256"] = sha256(canonical(
        {key: value for key, value in recorded.items() if key != "event_sha256"})).hexdigest()
    event.write_text(json.dumps(recorded), encoding="utf8")
    with pytest.raises(ValueError, match="registration mismatch"):
        stage.state()


def test_stage_rejects_corrupt_artifact_before_selection(tmp_path):
    source = tmp_path/"candidate.joblib"
    raw = artifact(source, 4)
    stage = CandidateStage(tmp_path/"stage")
    stage.register("candidate-a", source, model_id=4, features=FEATURES,
                   threshold=.5, preprocessing="median-robust-v1")
    (stage.root/(sha256(raw).hexdigest()+".bin")).write_bytes(b"damaged")
    with pytest.raises(ValueError, match="integrity"):
        stage.select("candidate-a")
    assert stage.state()["selected"] is None


def test_private_stage_status_cli(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["v5_candidate_stage", "--stage", str(tmp_path/"stage"),
                                  "status"])
    runpy.run_module("scripts.v5_candidate_stage", run_name="__main__")
    result = json.loads(capsys.readouterr().out)
    assert result["registered_versions"] == []
    assert result["selected_for_offline_replay"] is None
    assert result["runtime_available"] is False and result["clinical_approval"] is False
