"""Aggregate research evidence regressions. No private inputs required."""

import json
from pathlib import Path

import pytest
from scripts.v170_stats import summary
from scripts.v170_dataset_exposure import build_registry
from scripts.v167_policy import assess


def read(name):
    path = Path(__file__).resolve().parents[2] / "ai/evaluation/v170"
    return json.loads((path / (name + ".json")).read_text())


def test_tied_scores_and_cluster_resampling():
    result = summary([0, 1, 0, 1], [0.5] * 4, 0.5, [1, 1, 2, 2], 50)
    assert result["units"] == 2
    assert result["confusion_tn_fp_fn_tp"] == [0, 2, 0, 2]
    assert result["auprc"] == result["auroc"] == 0.5
    assert result["ci95"]["auroc"]["interval"] == [0.5, 0.5]
    assert result["brier"] == 0.25 and result["ece_10_bins"] == 0


@pytest.mark.parametrize(
    "y,p,t",
    [
        ([0, 0.5, 1], [0, 0.5, 1], 0.5),
        ([0, 1], [0, float("nan")], 0.5),
        ([0, 1], [0, 1], 1.1),
    ],
)
def test_invalid_panels(y, p, t):
    with pytest.raises(ValueError):
        summary(y, p, t)


def test_all_loaded_without_promotion():
    replay = read("replay")
    gate = read("baseline")
    assert len(replay) == len(gate["models"]) == 28
    assert gate["counts"] == {"BLOCKED": 14, "FAIL": 14}
    for model in gate["models"]:
        row = replay[str(model["id"])]
        assert (
            row["loaded"]
            and row["sha256"] == row["expected"] == model["original_sha256"]
        )


def test_replications_are_exposed_and_failed():
    records = {r["dataset"]: r for r in build_registry({}, {})["datasets"]}
    for source in ["PTB-XL 1.0.3 fold 10", "NHANES 2003-04"]:
        assert records[source]["previously_scored"]
        assert not records[source]["untouched_confirmation_eligible"]
    for key, m in read("replication_statistics").items():
        assert sum(m["confusion_tn_fp_fn_tp"]) == m["n"]
        assert assess(21 if key.startswith("survey") else 26, m)
    for key in ("cnn", "gru"):
        r = read(key)
        assert r["exposed"] and assess(r["parent"], r["test"])
