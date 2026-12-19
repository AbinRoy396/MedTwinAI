import json
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2] / "ai/evaluation/v166"


def load(name):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf8"))


def test_artifact_reconciliation():
    rows = load("fresh_model_results")
    assert len(rows) == 28
    assert Counter(r["status"] for r in rows.values()) == {
        "PASS": 14,
        "BLOCKED": 8,
        "FAIL": 6,
    }
    assert all(r["expected"] == r["sha256"] and r["loaded"] for r in rows.values())
    assert set(load("blocker_resolution")) == {
        k for k, r in rows.items() if r["status"] == "BLOCKED"
    }
    for site in load("external_validation").values():
        assert site["patient_overlap"] is None and site["feature_overlap"] == 0
        assert len({site[k]["sample_count"] for k in ("candidate", "9", "19")}) == 1


def test_screen_denominators():
    for cohort in [*load("ecg_robustness")["cohorts"].values(),load("ecg_late_arrivals")]:
        assert cohort["subject_overlap"] == cohort["waveform_overlap"] == 0
        assert cohort["conditions"]["lead_loss"]["retained"] == 0
        for block in cohort["conditions"].values():
            for key in ("previous", "filtered_augmented"):
                for scope, n in [
                    ("raw", cohort["subjects"]),
                    ("screened", block["retained"]),
                ]:
                    m = block[key][scope]
                    if m is None:
                        assert scope == "screened"
                        continue
                    tn, fp, fn, tp = m["confusion_tn_fp_fn_tp"]
                    assert tn + fp + fn + tp == n
                    assert m["accuracy"] == pytest.approx((tn + tp) / n)
