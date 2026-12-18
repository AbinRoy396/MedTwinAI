import json

import pytest

from scripts.v170_external_binary import REQUIRED, membership, preflight, review
from scripts.v169_report import load


@pytest.fixture
def example():
    original = load("decisions")["2"]
    rows = [dict(site=site, key=f"{j:064x}", label=j % 2, score=.48 if j % 2 else .1)
            for j, site in enumerate("AAAABBBB")]
    plan = dict(original=2, sha256=original["sha256"], threshold=original["threshold"],
                source="synthetic unit test", site_counts={"A": 4, "B": 4},
                protocol_sha256="a" * 64, membership_sha256=membership(rows),
                **dict.fromkeys(REQUIRED, True))
    return plan, ["f" * 64], rows


def test_no_automatic_pass_or_patient_output(example):
    result = review(*example, draws=5)
    assert result["status"] == "REVIEW_REQUIRED"
    assert result["sites"]["A"]["confusion_tn_fp_fn_tp"] == [2, 0, 0, 2]
    assert example[2][0]["key"] not in json.dumps(result)


def test_single_site_failure_blocks(example):
    example[2][-1]["score"] = .2
    result = review(*example, draws=5)
    assert result["status"] == "NUMERICAL_FAILURE"
    assert result["sites"]["A"]["failures"] == []
    assert "sensitivity" in result["sites"]["B"]["failures"]


@pytest.mark.parametrize("field", REQUIRED)
def test_missing_attestation(example, field):
    example[0][field] = "true"
    with pytest.raises(ValueError, match="attestation"):
        preflight(*example)


@pytest.mark.parametrize("field,value", [
    ("original", 6), ("threshold", .47), ("sha256", "0" * 64),
    ("source", " UCI Chronic Kidney Disease "), ("membership_sha256", "0" * 64),
    ("site_counts", {"A": 4, "B": 5}),
])
def test_reject_drift(example, field, value):
    example[0][field] = value
    with pytest.raises(ValueError):
        preflight(*example)


@pytest.mark.parametrize("index", [0, -1])
def test_patient_overlap(example, index):
    _, prior, rows = example
    rows[-1]["key"] = rows[0]["key"] if index == 0 else prior[0]
    with pytest.raises(ValueError, match="exposed"):
        preflight(*example)


@pytest.mark.parametrize("field,value", [("score", float("nan")), ("label", True)])
def test_bad_measurements(example, field, value):
    example[2][0][field] = value
    with pytest.raises(ValueError, match="invalid label"):
        review(*example, draws=5)
