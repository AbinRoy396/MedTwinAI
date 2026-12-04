import joblib
import pandas as pd

from scripts.phase21_diabetes import FEATURES, load_dataset, partitions, run


def write_synthetic_fixture(path):
    rows = []
    for label in (0, 1):
        for index in range(25):
            row = {
                "age": 20 + index + 30 * label,
                "gender": "female" if index % 2 else "male",
                **{
                    feature: "yes" if label else "no"
                    for feature in FEATURES[2:]
                },
                "class": "Positive" if label else "Negative",
            }
            rows.append(row)
    rows.extend((rows[0].copy(), rows[-1].copy()))
    pd.DataFrame(rows).to_csv(path, index=False)
    return pd.DataFrame(rows)


def test_diabetes_group_splits_are_reproducible_and_disjoint(tmp_path):
    source = tmp_path / "synthetic_fixture.csv"
    write_synthetic_fixture(source)
    features, labels, groups, unique_vectors = load_dataset(source)

    first = partitions(features, labels, groups)
    second = partitions(features, labels, groups)

    assert unique_vectors == 50
    assert len(features) - unique_vectors == 2
    assert [part.tolist() for part in first] == [part.tolist() for part in second]
    for indices in first:
        assert set(labels.iloc[indices]) == {0, 1}
    for left, right in ((first[0], first[1]), (first[0], first[2]), (first[1], first[2])):
        assert set(groups[left]).isdisjoint(groups[right])


def test_diabetes_research_artifacts_load_with_feature_contract(tmp_path):
    source = tmp_path / "synthetic_fixture.csv"
    frame = write_synthetic_fixture(source)
    output = tmp_path / "research_artifacts"

    result = run(source, output)

    assert result["rows"] == len(frame)
    assert result["unique_feature_vectors"] == 50
    for model_result in result["models"].values():
        assert model_result["load_verified"] is True
        artifact = joblib.load(model_result["artifact"])
        assert artifact["research_only"] is True
        assert artifact["feature_order"] == FEATURES
        probabilities = artifact["estimator"].predict_proba(frame[FEATURES])[:, 1]
        assert probabilities.shape == (len(frame),)
