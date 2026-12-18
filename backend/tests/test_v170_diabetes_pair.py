import copy
import json

import pytest

from scripts.v169_report import load
from scripts.v170_diabetes_pair import CANDIDATE, CUTOFF, compare
from scripts.v170_external_binary import REQUIRED, membership


@pytest.fixture
def inputs():
    parent = load("decisions")["23"]
    t = parent["threshold"]
    rows = [dict(key=f"{j:064x}", site="A", score=p, label=y)
            for j, (p, y) in enumerate([(t, 0), (.1, 0), (.2, 1), (CUTOFF, 1), (.9, 1)])]
    plan = dict(original=23, sha256=parent["sha256"], threshold=t, candidate=CANDIDATE,
                candidate_threshold=CUTOFF, membership_sha256=membership(rows),
                source="fixture", site_counts={"A": 5}, protocol_sha256="a" * 64,
                **dict.fromkeys(REQUIRED, True))
    return plan, ["f" * 64], rows


def test_paired_tradeoff_and_no_promotion(inputs):
    before = copy.deepcopy(inputs)
    result = compare(*inputs, draws=20)
    a = result["original_review"]["sites"]["A"]
    b = result["candidate_review"]["sites"]["A"]
    assert inputs == before
    assert a["confusion_tn_fp_fn_tp"] == [1, 1, 0, 3]
    assert b["confusion_tn_fp_fn_tp"] == [2, 0, 1, 2]
    assert b["additional_misses"] == b["false_alarms_avoided"] == 1
    assert "specificity" in a["failures"] and "sensitivity" in b["failures"]
    assert all(a[k] == b[k] for k in ("auroc", "auprc", "brier"))
    assert all(v["status"] == "NUMERICAL_FAILURE" for v in result.values())
    assert inputs[2][0]["key"] not in json.dumps(result)


@pytest.mark.parametrize("key,value", [("candidate", None), ("candidate_threshold", .21),
                                       ("threshold", .216), ("original", 25)])
def test_reject_unplanned_comparisons(inputs, key, value):
    inputs[0][key] = value
    with pytest.raises(ValueError):
        compare(*inputs, draws=5)


def test_candidate_cannot_change_parent_result(inputs):
    inputs[2][2]["score"] = .8
    result = compare(*inputs, draws=5)
    assert result["original_review"]["status"] == "NUMERICAL_FAILURE"
    assert result["candidate_review"]["status"] == "REVIEW_REQUIRED"
