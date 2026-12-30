from hashlib import sha256

import pytest

from scripts import v5_candidate, v5_source


def test_candidate_destinations_reject_existing_files_or_release_root(tmp_path):
    artifact = tmp_path / "new.joblib"
    receipt = tmp_path / "results.json"
    assert v5_candidate.destination_check(artifact, receipt) == (
        artifact.resolve(), receipt.resolve()
    )
    with pytest.raises(ValueError):
        v5_candidate.destination_check(v5_candidate.ROOT / "ai/models/new.joblib", receipt)
    with pytest.raises(ValueError):
        v5_candidate.destination_check(artifact, v5_candidate.ROOT / "ai/models/new.json")
    receipt.write_text("original")
    with pytest.raises(FileExistsError):
        v5_candidate.destination_check(artifact, receipt)
    assert receipt.read_text() == "original"
    assert not artifact.exists()


def test_exclusive_pair_write_cleans_up_if_receipt_already_reserved(tmp_path):
    artifact = tmp_path / "new.joblib"
    receipt = tmp_path / "results.json"
    receipt.write_text("original")
    with pytest.raises(FileExistsError):
        v5_candidate.write_candidate(artifact, receipt, b"fixture bytes", "{}")
    assert not artifact.exists()
    assert receipt.read_text() == "original"
    fresh_receipt = tmp_path / "fresh.json"
    v5_candidate.write_candidate(artifact, fresh_receipt, b"fixture bytes", "{}")
    assert artifact.read_bytes() == b"fixture bytes"
    assert fresh_receipt.read_text() == "{}"
    with pytest.raises(FileExistsError):
        v5_candidate.write_candidate(artifact, fresh_receipt, b"replacement", "{}")
    assert artifact.read_bytes() == b"fixture bytes"


def test_diabetes_source_mismatch_fails_before_parsing(tmp_path, monkeypatch):
    source = tmp_path / "synthetic.arff"
    source.write_bytes(b"invalid file")
    monkeypatch.setattr(v5_candidate, "diabetes", lambda **_: pytest.fail("parsed unpinned input"))
    with pytest.raises(ValueError, match="source digest"):
        v5_candidate.local_development(source, "0" * 64)


def test_explicit_uci_path_is_resolved_at_call_time(tmp_path, monkeypatch):
    monkeypatch.setenv("V163_UCI", str(tmp_path))
    assert v5_candidate.default_source() == tmp_path / "diabetes.arff"


def test_archive_pin_and_offline_missing_source(tmp_path, monkeypatch):
    monkeypatch.setattr(v5_source, "urlopen", lambda *_a, **_kw: pytest.fail("unexpected download"))
    archive = tmp_path / "source.zip"
    with pytest.raises(FileNotFoundError):
        v5_source.audit(archive, offline=True)
    archive.write_bytes(b"synthetic archive")
    with pytest.raises(ValueError, match="registered source"):
        v5_source.audit(archive, offline=True)
    monkeypatch.setattr(v5_source, "PIN", sha256(archive.read_bytes()).hexdigest())
    v5_source.verify(archive.read_bytes())
    monkeypatch.setattr(v5_source, "MAX_ARCHIVE_BYTES", 1)
    with pytest.raises(ValueError):
        v5_source.verify(archive.read_bytes())
