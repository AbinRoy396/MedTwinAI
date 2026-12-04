import numpy as np
import pytest

from ai.phase25_sepsis import MEASUREMENTS, REQUIRED, causal_features, parse_record
from scripts.phase25_train_sepsis import split_records, threshold_from_validation


def content(labels=(0, 0, 1), hours=(1, 2, 3), *, remove=None):
    header = tuple(name for name in REQUIRED if name != remove)
    rows = []
    for hour, label in zip(hours, labels):
        values = {name: "NaN" for name in MEASUREMENTS}
        values.update(ICULOS=hour, SepsisLabel=label, Age=65)
        rows.append("|".join(map(str, (values[name] for name in header))))
    return ("|".join(header) + "\n" + "\n".join(rows)).encode()


@pytest.mark.parametrize("raw,code", [
    (content(remove="MAP"), "missing_or_duplicate_columns"),
    (content((0, 2, 1)), "invalid_sepsis_label"),
    (content((0, 1, 0)), "invalid_sepsis_label"),
    (content(hours=(1, 3, 2)), "invalid_icu_hours"),
    (content(hours=(1, 1, 2)), "invalid_icu_hours"),
    (b"", "missing_or_duplicate_columns"),
])
def test_invalid_records_fail_closed(raw, code):
    with pytest.raises(ValueError, match=code):
        parse_record(raw, "test", "A")


def test_future_readings_never_change_past_features():
    readings = np.full((9, len(MEASUREMENTS)), np.nan)
    readings[2, 0] = 80
    ages = [65] * 9
    output = causal_features(readings, ages)
    readings[4, 0] = 99
    revised = causal_features(readings, ages)
    np.testing.assert_equal(output[:4], revised[:4])
    assert np.isnan(output[1, 2]) and output[3, 2] == 80 and np.isnan(output[8, 2])


def test_patient_group_split_and_duplicate_detection():
    sample = []
    for index in range(120):
        group = str(index)
        data = content((0, 0, int(index % 3 == 0)), (1, 2, 3)).replace(b"|65", f"|{index + 25}".encode())
        sample.append(parse_record(data, group, "A" if index % 2 else "B"))
    first = split_records(sample)
    second = split_records(sample)
    groups = [{row.patient for row in first[key]} for key in first]
    assert sum(len(group) for group in groups) == len(set.union(*groups)) == len(sample)
    assert {key: [row.patient for row in rows] for key, rows in first.items()} == {
        key: [row.patient for row in rows] for key, rows in second.items()
    }
    assert all(any(row.target.any() for row in first[key]) for key in first)
    with pytest.raises(ValueError, match="duplicate"):
        split_records(sample + [sample[0]])


def test_threshold_requires_validation_specificity():
    labels = np.array([0, 0, 0, 0, 0, 0, 0, 1, 1, 1])
    scores = np.array([.91, .81, .4, .2, .2, .2, .1, .95, .85, .7])
    threshold = threshold_from_validation(labels, scores)
    assert threshold == .85
    assert (scores[labels == 0] >= threshold).sum() == 1

def test_offline_only_registry_never_promotes_production_or_future_stroke():
    from ai.model_registry import MODEL_REGISTRY
    from ai.research_registry import load_research_registry
    from app.main import app

    registry = load_research_registry()
    for key in ("sepsis_research_v1", "stroke_status_research_v1"):
        row = registry["models"][key]
        assert not row["clinical_ready"] and not row["inference_enabled"]
        assert row["held_out_test"]["n"] > 0
        assert all(key not in route.path for route in app.routes)
    assert registry["unavailable_tasks"]["future_stroke_risk_research_v1"] == "LONGITUDINAL_STROKE_DATA_ACCESS_BLOCKED"
    assert MODEL_REGISTRY["sepsis"]["status"] == MODEL_REGISTRY["stroke-risk"]["status"] == "synthetic_demo"


def test_checksum_rejects_corrupt_or_missing_private_artifacts(tmp_path):
    from ai.model_artifacts import ArtifactVerificationError, load_verified_joblib

    path = tmp_path / "synthetic.joblib"
    with pytest.raises(FileNotFoundError):
        load_verified_joblib(path, deployment_digest="a" * 64)
    path.write_bytes(b"synthetic corruption")
    with pytest.raises(ArtifactVerificationError, match="integrity"):
        load_verified_joblib(path, deployment_digest="a" * 64)


def test_stroke_grouping_keeps_identical_profiles_in_one_partition():
    import pandas as pd
    from scripts.phase25_train_stroke_status import CAT, NUM, partitions

    frame = pd.DataFrame([{NUM[0]: group + 20, NUM[1]: 25, CAT[0]: 1, CAT[1]: 2, "target": target}
                          for group in range(80) for target in (0, 1)])
    split, duplicates = partitions(frame)
    groups = [set(frame.iloc[ids][NUM[0]]) for ids in split.values()]
    assert duplicates == 80 and len(set.union(*groups)) == sum(map(len, groups))
