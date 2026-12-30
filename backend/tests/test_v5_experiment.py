"""Synthetic-only experiment receipt and relocation regression."""
from hashlib import sha256
import json
import shutil

import pytest

from scripts import v5_candidate, v5_experiment


def synthetic_arff(path):
    features = ["pregnancies", "glucose", "blood_pressure", "skin_thickness",
                "insulin", "bmi", "diabetes_pedigree", "age"]
    lines = ["@relation synthetic_diabetes", *[f"@attribute {c} numeric" for c in features],
             "@attribute class {tested_negative,tested_positive}", "@data"]
    for i in range(160):
        label = "tested_positive" if i % 3 == 0 else "tested_negative"
        lines.append(",".join(map(str, [1 + i % 10, 75 + i % 80, 60 + i % 35,
                                      15 + i % 25, 30 + i % 170, 21 + i % 19,
                                      round(.1 + (i % 20) / 100, 3), 25 + i % 55,
                                      label])))
    path.write_text("\n".join(lines) + "\n", encoding="ascii")
    return features


def test_refit_manifest_relocates_and_rejects_corruption(tmp_path):
    source = tmp_path / "synthetic.arff"
    features = synthetic_arff(source)
    study = tmp_path / "study.json"
    study.write_text(json.dumps({"source": sha256(source.read_bytes()).hexdigest(),
                                 "features": features, "failures": []}), encoding="utf8")
    first = tmp_path / "first"
    first.mkdir()
    artifact, receipt, manifest = (first / name for name in
                                   ("candidate.joblib", "receipt.json", "experiment.json"))
    v5_candidate.run(artifact, receipt, study, source, manifest)
    paths = dict(artifact=artifact, receipt=receipt, study=study, source=source)
    verified = v5_experiment.verify(manifest, paths, v5_candidate.ROOT)
    assert verified["dataset"]["source_sha256"] == sha256(source.read_bytes()).hexdigest()
    assert verified["acceptance"]["clinical_use"] == "WITHHELD"
    assert verified["performance"]["independent_evaluation"] is None
    assert str(tmp_path) not in manifest.read_text()

    moved = tmp_path / "moved"
    shutil.copytree(first, moved)
    moved_source, moved_study = moved / source.name, moved / study.name
    shutil.copy2(source, moved_source)
    shutil.copy2(study, moved_study)
    relocated = dict(artifact=moved / artifact.name, receipt=moved / receipt.name,
                     study=moved_study, source=moved_source)
    assert v5_experiment.verify(moved / manifest.name, relocated,
                                v5_candidate.ROOT)["experiment_id"] == verified["experiment_id"]

    for role in ("receipt", "study", "source"):
        saved = relocated[role].read_bytes()
        relocated[role].unlink()
        with pytest.raises(ValueError, match=f"{role} digest"):
            v5_experiment.verify(moved / manifest.name, relocated,
                                 v5_candidate.ROOT, replay=False)
        relocated[role].write_bytes(saved)

    relocated["artifact"].write_bytes(b"corrupted")
    with pytest.raises(ValueError, match="artifact digest"):
        v5_experiment.verify(moved / manifest.name, relocated, v5_candidate.ROOT, replay=False)
    relocated["artifact"].unlink()
    with pytest.raises(ValueError, match="artifact digest"):
        v5_experiment.verify(moved / manifest.name, relocated, v5_candidate.ROOT, replay=False)
    shutil.copy2(artifact, relocated["artifact"])
    relocated["receipt"].write_text("{}", encoding="utf8")
    with pytest.raises(ValueError, match="receipt digest"):
        v5_experiment.verify(moved / manifest.name, relocated, v5_candidate.ROOT, replay=False)
    shutil.copy2(receipt, relocated["receipt"])

    changed = json.loads((moved / manifest.name).read_text())
    changed["config"]["selection"]["seed"] = 999
    changed["experiment_id"] = sha256(v5_experiment.canonical(
        {k: v for k, v in changed.items() if k != "experiment_id"})).hexdigest()
    (moved / manifest.name).write_text(json.dumps(changed), encoding="utf8")
    with pytest.raises(ValueError, match="incompatible training configuration"):
        v5_experiment.verify(moved / manifest.name, relocated, v5_candidate.ROOT, replay=False)

    changed.pop("dataset")
    changed["experiment_id"] = sha256(v5_experiment.canonical(
        {k: v for k, v in changed.items() if k != "experiment_id"})).hexdigest()
    (moved / manifest.name).write_text(json.dumps(changed), encoding="utf8")
    with pytest.raises(ValueError, match="experiment schema"):
        v5_experiment.verify(moved / manifest.name, relocated, v5_candidate.ROOT, replay=False)


def test_manifest_is_private_and_exclusive(tmp_path):
    artifact, receipt, manifest = [tmp_path / name for name in
                                   ("artifact", "receipt", "manifest")]
    with pytest.raises(ValueError, match="outside the repository"):
        v5_candidate.destination_check(artifact, receipt,
                                       v5_candidate.ROOT / "ai/evaluation/v5/secret.json")
    assert v5_candidate.destination_check(artifact, receipt, manifest)[0] == artifact
    manifest.write_text("preserve", encoding="utf8")
    with pytest.raises(FileExistsError):
        v5_candidate.destination_check(artifact, receipt, manifest)
    with pytest.raises(FileExistsError):
        v5_candidate.write_candidate(artifact, receipt, b"bytes", "{}", manifest, "{}")
    assert not artifact.exists() and not receipt.exists() and manifest.read_text() == "preserve"


def test_container_commit_identity_does_not_require_git(tmp_path, monkeypatch):
    monkeypatch.setenv("MEDTWIN_SOURCE_COMMIT", "a" * 40)
    monkeypatch.setattr(v5_experiment.subprocess, "check_output",
                        lambda *_a, **_kw: pytest.fail("git unavailable in container"))
    assert v5_experiment.git_revision(tmp_path) == "a" * 40
    monkeypatch.setenv("MEDTWIN_SOURCE_COMMIT", "invalid")
    with pytest.raises(ValueError, match="source commit"):
        v5_experiment.git_revision(tmp_path)
