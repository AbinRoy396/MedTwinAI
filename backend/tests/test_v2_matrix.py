"""Synthetic metric cases and aggregate-only invariants for the research audit."""

from collections import Counter
import json
from pathlib import Path

import numpy as np
import pytest
from scripts.v2_matrix import calibration, classify


def test_separate_performance_from_provenance():
    root = Path(__file__).resolve().parents[2] / "ai/evaluation"
    rows = json.loads((root / "v2/matrix.json").read_text())["originals"]
    previous = json.loads((root / "v169/decisions.json").read_text())
    assert len(rows) == 28
    for key, r in rows.items():
        assert r["sha256"] == previous[key]["sha256"]
        assert r["performance"] == classify(previous[key])
        assert r["independent"] == previous[key]["status"]
    assert {int(k) for k, v in rows.items() if v["performance"] == "PASS"} == {
        2,
        5,
        8,
        16,
        22,
        24,
    }
    assert Counter(r["technical"] for r in rows.values()) == {"PASS": 21, "BLOCKED": 7}


def test_incomplete_evidence_has_no_pass():
    with pytest.raises(ValueError):
        classify({"panels": [{}], "failures": {}})
    assert classify({"panels": []}) == "BLOCKED"


def test_calibration_extremes_and_finite_fit():
    y = np.array([0, 1, 0, 1])
    for scores in (y, 1 - y, np.full(4, 0.5)):
        assert calibration(y, scores, 0.5)["slope"] is None
    r = calibration(y, np.array([0.1, 0.3, 0.7, 0.9]), 0.5)
    assert r["intercept"] == pytest.approx(0, abs=1e-5)
    assert r["slope"] > 0
    assert r["weighted_f1"] == pytest.approx(0.5)
    with pytest.raises(ValueError):
        calibration(y, np.array([0, 1, np.nan, 0]), 0.5)


def test_research_explanations_have_measured_denominators():
    root = Path(__file__).resolve().parents[2] / "ai/evaluation/v2"
    r = json.loads((root / "study_image.json").read_text())
    assert 0 < r["map_nonzero"] <= r["n"]
    assert 0 <= r["mean_rim_mass"] <= 1
    assert 0 <= r["noisy_pairs"] <= r["n"]
    assert -1 <= r["noisy_cosine"] <= 1
