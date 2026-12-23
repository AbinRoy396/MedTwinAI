import pytest
from ai.medication.evidence import load_records


def fixture():
    a = dict(
        drug="A", dose=2, unit="mg", start="2020-01-01T00:00Z", end="2020-01-04T00:00Z"
    )
    return dict(
        subject_key="example",
        source="synthetic",
        review_key="example",
        endpoint_protocol="fixture",
        split="development",
        task="ddi",
        exposure=a,
        concurrent=dict(a, drug="B"),
        features_through=a["start"],
        index="2020-01-02T00:00Z",
        observed="2020-01-03T00:00Z",
        followup_end=a["end"],
        label="minor",
    )


def test_review_linkage():
    row = fixture()
    assert load_records([row])[0].task == "ddi"
    with pytest.raises(ValueError):
        load_records([row, row])
    with pytest.raises(ValueError):
        load_records([row, dict(row, split="confirmation", review_key="other")])


@pytest.mark.parametrize(
    "change",
    [
        dict(concurrent=None),
        dict(label="unknown"),
        dict(review_key=" "),
        dict(features_through="2020-01-03T00:00Z"),
        dict(observed="2019-12-31T00:00Z"),
        dict(index="2020-01-02T00:00"),
        dict(concurrent=dict(fixture()["concurrent"], end="2020-01-02T00:00Z")),
    ],
)
def test_invalid_outcome(change):
    with pytest.raises(ValueError):
        load_records([dict(fixture(), **change)])


def test_adjudication_and_censoring():
    from ai.medication.evidence import training_records

    row = dict(
        fixture(),
        baseline_at="2019-01-01T00:00Z",
        baseline_protocol="fixture",
        adjudicator_key="independent",
        adjudicated_at="2020-01-05T00:00Z",
        required_followup_end="2020-01-04T00:00Z",
    )
    assert len(training_records([row])) == 1
    for change in [
        dict(censored_at=row["observed"]),
        dict(split="confirmation"),
        dict(adjudicated_at=row["index"]),
        dict(baseline_at=row["observed"]),
    ]:
        with pytest.raises(ValueError):
            training_records([dict(row, **change)])
