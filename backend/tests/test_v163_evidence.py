import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "ai/evaluation/v163_full_revalidation"
ROWS = json.loads((EVIDENCE / "fresh_evaluation_results.json").read_text())
TRIALS = json.loads((EVIDENCE / "model_improvement_experiments.json").read_text())


def test_pinned_inventory():
    pins = json.loads((ROOT / "ai/models/release_manifest.json").read_text())
    assert len(ROWS) == len({r["model_id"] for r in ROWS.values()}) == 28
    for r in ROWS.values():
        assert r["sha256"] == r["expected"] and r["loaded"]
        if r["model_id"].startswith("release:"):
            assert r["sha256"] == pins[Path(r["artifact"]).name]
        assert r["status"] in {"PASS", "FAIL", "BLOCKED"}
        if r["status"] == "BLOCKED":
            assert r["reason"]
        else:
            assert r["dataset_sha256"] and r["prediction_sha256"]


def test_leakage_and_contract():
    assert ROWS["9"]["checks"]["duplicate_test_rows"] == 86
    assert ROWS["9"]["features"] != ROWS["9"]["fitted_order"]
    assert ROWS["19"]["checks"]["refit_exact"]
    assert ROWS["9"]["status"] == ROWS["19"]["status"] == "FAIL"
    assert ROWS["6"]["labels"] == ["NORM", "MI", "STTC", "CD", "HYP"]
    assert ROWS["6"]["status"] == "BLOCKED"
    assert ROWS["26"]["checks"]["waveform_overlap"] == 0
    for r in ROWS.values():
        if r["status"] == "PASS":
            assert 0 in (r["checks"].get("train_matches"), r["checks"].get("subject_overlap"))


def test_independent_comparisons():
    for k in ("stroke", "ecg"):
        trial = TRIALS[k]
        assert trial["sha256"] != ROWS[str(trial["parents"][0])]["sha256"]
        assert trial["original"]["dataset_sha256"] == trial["candidate"]["dataset_sha256"]
        assert trial["candidate"]["checks"]["subject_overlap"] == 0
        assert trial["candidate"]["metrics"]["threshold"] == trial["trials"][trial["chosen"]]["threshold"]


def test_metric_denominators():
    for r in ROWS.values():
        if "metrics" not in r:
            continue
        for m in r["metrics"].get("per_label", {"positive": r["metrics"]}).values():
            tn, fp, fn, tp = m["confusion_tn_fp_fn_tp"]
            assert tn + fp + fn + tp == m["sample_count"]
            assert m["accuracy"] == pytest.approx((tn + tp) / m["sample_count"])
            assert m["sensitivity"] == pytest.approx(tp / (tp + fn))
            assert m["specificity"] == pytest.approx(tn / (tn + fp))
            assert (m["precision"] is None) == (tp + fp == 0)
