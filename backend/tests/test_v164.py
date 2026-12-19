"""Check evidence integrity without copying patient records into CI."""
import csv
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "ai/evaluation/v164"


def load(name):
    return json.loads((HERE / (name + ".json")).read_text(encoding="utf8"))


def test_v164_inventory():
    rows = load("../v163_full_revalidation/fresh_evaluation_results")
    lines = (HERE / "inventory.md").read_text(encoding="utf8").splitlines()[6:]
    assert len(lines) == len(rows) == 28
    for index, line in enumerate(lines, 1):
        r = rows[str(index)]
        assert all(r[field] in line for field in ("model_id", "sha256", "status"))
    for obj in load("recovery").values():
        assert obj["repeat_binary_equal"] and obj["group_overlap"] == 0
        assert obj["sha256"] != rows[str(obj["parent"])]["sha256"]
        for site in (obj["independent"] or {}).values():
            assert site["feature_overlap"] == 0 and site["patient_overlap"] is None


def test_v164_comparisons():
    with (HERE / "comparisons.csv").open(encoding="utf8") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 13
    for row in rows:
        tn, fp, fn, tp = json.loads(row["confusion_tn_fp_fn_tp"])
        assert int(row["sample_count"]) == tn + fp + fn + tp
        for name, expected in [
            ("accuracy", (tn + tp) / (tn + fp + fn + tp)),
            ("sensitivity", tp / (tp + fn)),
            ("specificity", tn / (tn + fp)),
        ]:
            lo, hi = json.loads(row[name + "_ci95"])
            assert lo <= expected <= hi
            assert float(row[name]) == pytest.approx(expected)


def test_v164_safety_and_overlap():
    stroke, ecg = load("stroke"), load("ecg")
    pins = json.loads((ROOT / "scripts/v164_pins.json").read_text())
    assert pins["nhanes"] == stroke["hashes"] and pins["ecg"] == ecg["digest"]
    assert stroke["subject_overlap"] == ecg["subject_overlap"] == ecg["waveform_overlap"] == 0
    group = stroke["subgroups"]["all"]
    assert group["candidate"]["fn"] > group["original"]["fn"]
    assert group["adjusted"]["threshold"] == stroke["development"]["threshold"]
    assert group["adjusted"]["fp"] > group["original"]["fp"]
    clean = ecg["experiments"]["clean"]["candidate"]
    assert clean["sample_count"] == 256
    assert set(clean["abnormal_vs_normal"]) == {"MI", "CD", "STTC", "HYP"}
    assert clean["specificity"] > ecg["experiments"]["noise"]["candidate"]["specificity"]
    for run in load("reproducibility")["extra_trees"].values():
        assert run["serial_hashes"] == 1 and run["changed_decisions"] == 0
