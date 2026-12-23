"""Checks for v1.6.1 evidence integrity and paired stroke statistics."""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.v16_stroke_compare import paired_comparison  # noqa: E402


def test_v161_inventory_records_each_blocker_without_fabricated_metrics():
    report = json.loads((ROOT / "ai/evaluation/v161_all_model_results.json").read_text(encoding="utf-8"))
    models = report["models"]
    assert len(models) == report["denominator"] == 28
    assert report["validation_counts"] == {"PASS": 14, "FAIL": 0, "BLOCKED": 14}
    for row in models:
        if row["validation"] == "BLOCKED":
            assert row["artifact_sha256"]
            assert row["test_samples"] is None and row["accuracy"] is None
            assert row["missing_evidence"] and row["required_action"]
            assert row["locally_resolvable"] is False
            assert row["requires_external_data_or_authorization"] is True


def test_paired_stroke_statistics_use_aligned_subjects_and_exact_discordance():
    y = np.array([0, 0, 0, 0, 1, 1, 1, 1])
    original = np.array([.1, .2, .8, .1, .1, .8, .2, .9])
    candidate = np.array([.1, .7, .2, .8, .1, .8, .8, .2])
    result = paired_comparison(y, original, candidate, .5, .5, bootstrap_repetitions=1000, seed=7)
    differences = result["differences_candidate_minus_original"]
    assert differences["accuracy"]["point"] == -0.125
    assert differences["sensitivity"]["point"] == 0.0
    assert differences["specificity"]["point"] == -0.25
    assert result["mcnemar_accuracy"]["candidate_only_correct"] == 2
    assert result["mcnemar_accuracy"]["baseline_only_correct"] == 3
    assert result["mcnemar_accuracy"]["p_value"] == 1.0
