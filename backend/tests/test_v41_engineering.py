from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from app.research_longitudinal import baseline_at, damped_trend

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)


def point(days, value, recorded=None):
    return SimpleNamespace(measured_at=NOW + timedelta(days=days),
                           recorded_at=NOW + timedelta(days=days if recorded is None else recorded),
                           value=value, vital_type=SimpleNamespace(value="egfr"), unit="ml/min/1.73m²")


def series():
    return [point(-90, 80), point(-60, 85), point(-30, 90), point(0, 95)]


def test_as_of_and_order():
    rows = series()
    extra = [point(1, 190, 0), point(-15, 20, 2)]
    for fn in (baseline_at, lambda p, t: damped_trend(p, t, 30)):
        expected = fn(rows, NOW)
        assert expected and fn(reversed(rows + extra), NOW) == expected
        assert expected["diagnostic_approval"] is False


def test_prior_only_and_replay():
    rows = series()
    b = baseline_at(rows, NOW + timedelta(days=2))
    assert (b["baseline_mean"], b["baseline_sd"], b["change_from_baseline"]) == (85, 5, 10)
    assert (b["age_days"], b["previous_gap_days"], b["recent_three_mean"]) == (2, 30, 90)
    assert baseline_at(rows[:-1], NOW) is None
    assert baseline_at(rows + [point(0, 80)], NOW) is None
    assert baseline_at(rows[:-1] + [point(0, 100)], NOW)["change_from_baseline"] == 15


@pytest.mark.parametrize("bad", [None, True, "90", float("nan"), float("inf"), -1, 201])
def test_invalid_values(bad):
    with pytest.raises(ValueError):
        baseline_at(series() + [point(-5, bad)], NOW)


def test_monitoring_denominators_and_ties():
    from app.research_drift import compare_windows

    a = [({"x": 2}, .25, 0), ({"x": 2}, .75, 1)]
    b = [({"x": None}, .25, None), ({"x": 4}, .25, 1)]
    out = compare_windows(a, b, features=["x"])
    assert out["features"]["x"] == dict(ks=1, reference_missing=0, current_missing=.5)
    assert out["prediction_ks"] == .5
    assert out["reference"]["brier"] == .0625
    assert out["current"]["labeled"] == 1
    assert out["current"]["calibration_bias"] == -.75
    unlabeled = compare_windows(a, b[:1], features=["x"])
    assert unlabeled["current"]["prevalence"] is None
    assert unlabeled["features"]["x"]["ks"] is None
    assert compare_windows(a, a[::-1], features=["x"])["prediction_ks"] == 0


@pytest.mark.parametrize("rows", [[], [({}, .2, 0)], [({"x": 1}, True, 1)],
                                  [({"x": 1}, .5, False)], [({"x": 1}, 1.1, 1)],
                                  [({"x": float("inf")}, .5, None)]])
def test_monitoring_rejects_bad_windows(rows):
    from app.research_drift import compare_windows

    with pytest.raises(ValueError):
        compare_windows([({"x": 0}, .5, 1)], rows, features=["x"])


@pytest.mark.parametrize(("classes", "threshold"), [
    ((False, True), .5), ((1, 0), .5), ((0, 1, 2), .5), ((0, 1), True),
    ((0, 1), "0.5"), ((0, 1), float("nan")), ((0, 1), float("inf")), ((0, 1), -1),
])
def test_checkpoint_metadata(classes, threshold):
    from ai.research_binary_contract import checked_threshold

    with pytest.raises(ValueError):
        checked_threshold(classes, threshold)
    assert checked_threshold((0, 1), .25) == .25
