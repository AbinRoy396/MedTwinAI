import json
from pathlib import Path
import pytest
from scripts.v25_transfer import LOCK, evaluate, oriented
from scripts.v24_vindr import manifest


def cohort():
    return dict(
        lock=LOCK,
        authorization=True,
        linkage_verified=True,
        reference_verified=True,
        transform_verified=True,
        duplicate_review=True,
        training_exclusion_verified=True,
        previous_subjects=["prior"],
        screened=500,
        eligible=[
            dict(
                subject=f"s{i}",
                image=f"i{i}",
                review=f"r{i}",
                reference="pneumonia" if i < 150 else "verified_absent",
                scores={k: (i % 10) / 10 for k in LOCK},
            )
            for i in range(500)
        ],
    )


@pytest.mark.parametrize(
    "change",
    [
        {"subject": "prior"},
        {"subject": "s2"},
        {"subject": "i0"},
        {"reference": "unmarked"},
        {"review": ""},
    ],
)
def test_transfer_fails_closed(change):
    b = cohort()
    b["eligible"][0].update(change)
    with pytest.raises(ValueError):
        evaluate(b)


def test_transfer_no_automatic_acceptance():
    result = evaluate(cohort())
    assert result["independent_decision"] == "REQUIRES_REVIEW"
    assert result["16"]["screen_failures"]
    assert "s123" not in json.dumps(result)


def test_orientation_and_manifest():
    with pytest.raises(ValueError):
        oriented(object())
    for key in ("con.txt", "test/AUX.dcm", "train/foo."):
        with pytest.raises(ValueError):
            manifest("a" * 64 + " " + key)


def test_dashboard_matches_audit():
    root = Path(__file__).resolve().parents[2]
    rows = json.loads((root / "frontend/app/research-inventory.json").read_text())
    matrix = json.loads((root / "ai/evaluation/v25/matrix.json").read_text())
    assert len(rows) == len(matrix) == len(set(r["id"] for r in rows)) == 28
    for row in rows:
        assert row["status"] == [
            matrix[row["id"]][k] for k in ("technical", "performance", "independent")
        ]


def test_interrupted_download_rejects_wrong_offset(monkeypatch, tmp_path):
    from scripts import v24_vindr as v
    from types import SimpleNamespace
    from unittest.mock import Mock
    import hashlib

    monkeypatch.setattr(v, "ROOT", tmp_path.resolve())
    monkeypatch.setattr(v.sys, "stdin", SimpleNamespace(isatty=lambda: True))
    monkeypatch.setattr("builtins.input", lambda prompt: "example")
    monkeypatch.setattr(v, "getpass", lambda prompt: "fixture")
    h = hashlib.sha256(b"xyz").hexdigest()
    (tmp_path / "SHA256SUMS.txt").write_text(
        "".join(f"{h}  test/{i}.dicom\n" for i in range(1397))
    )
    (tmp_path / "test").mkdir()
    part = tmp_path / "test/0.dicom.part"
    part.write_bytes(b"x")
    conn = Mock()
    conn.getresponse.return_value = SimpleNamespace(
        status=206, getheader=lambda k, default: "bytes 2-2/3"
    )
    monkeypatch.setattr(v, "HTTPSConnection", lambda *args, **kw: conn)
    with pytest.raises(ValueError, match="range"):
        v.acquire(tmp_path.resolve(), "test")
    assert conn.request.call_args.kwargs["headers"]["Range"] == "bytes=1-"
    assert part.read_bytes() == b"x"


@pytest.mark.parametrize(
    "roster",
    ["prior", {"prior": True}, [""], [" prior"], [None], [False], ["prior", "prior"]],
)
def test_malformed_prior_roster_is_never_accepted(roster):
    b = cohort()
    b["previous_subjects"] = roster
    b["eligible"][0]["subject"] = "prior"
    with pytest.raises(ValueError, match="roster"):
        evaluate(b)


def test_valid_roster_overlap_is_rejected():
    b = cohort()
    b["previous_subjects"] = ["other", "s499"]
    with pytest.raises(ValueError, match="overlap"):
        evaluate(b)


def test_duplicate_json_keys_cannot_override_evidence():
    from scripts.v25_transfer import read_bundle

    for raw in [
        '{"authorization":false,"authorization":true}',
        '{"eligible":[{"reference":"unmarked","reference":"pneumonia"}]}',
        '{"screened":NaN}',
    ]:
        with pytest.raises(ValueError):
            read_bundle(raw)


@pytest.mark.parametrize("screened", [500.5, "500", True, 499, 1398])
def test_invalid_screened_count(screened):
    b = cohort()
    b["screened"] = screened
    with pytest.raises(ValueError):
        evaluate(b)
