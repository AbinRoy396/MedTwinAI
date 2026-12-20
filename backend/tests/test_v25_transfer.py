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
