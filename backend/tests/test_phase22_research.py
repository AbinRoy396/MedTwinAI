import joblib
import pandas as pd

from scripts.phase21_diabetes import FEATURES as DIABETES_FEATURES
from scripts.phase22_tabular import metrics, run


def write_diabetes_fixture(path):
    rows = []
    for label in (0, 1):
        for index in range(50):
            row = {
                "age": 20 + index + 55 * label,
                "gender": "female" if index % 2 else "male",
                **{
                    feature: "yes" if index & (1 << offset) else "no"
                    for offset, feature in enumerate(DIABETES_FEATURES[3:])
                },
                "polyuria": "yes" if label else "no",
                "class": "Positive" if label else "Negative",
            }
            rows.extend((row.copy(), row.copy()))
    pd.DataFrame(rows).to_csv(path, index=False)
    return pd.DataFrame(rows)


def test_phase22_metrics_and_threshold_contract():
    measured = metrics([0, 0, 1, 1], [0.1, 0.6, 0.4, 0.9], 0.5)

    assert measured["confusion_tn_fp_fn_tp"] == [1, 1, 1, 1]
    assert measured["sample_count"] == 4
    assert measured["positive_count"] == 2
    assert measured["negative_count"] == 2


def test_phase22_grouped_training_and_artifact_load(tmp_path):
    source = tmp_path / "diabetes_early_stage.csv"
    output = tmp_path / "artifacts"
    write_diabetes_fixture(source)

    result = run("diabetes_529", tmp_path, output)

    assert result["split"]["method"] == "feature-profile grouped"
    assert result["split"]["seed"] == 2101
    assert result["split"]["model_seed"] == 2201
    assert result["split"]["patient_overlap_detected"] is None
    assert result["split"]["duplicate_feature_overlap"] == "none across partitions"
    assert result["test_metrics"]["sample_count"] == result["split"]["test_count"]
    assert result["artifact_load_verified"] is True
    loaded = joblib.load(result["artifact"])
    assert loaded["research_only"] is True
    assert loaded["feature_order"] == DIABETES_FEATURES
    assert loaded["clinical_validation"] is False
