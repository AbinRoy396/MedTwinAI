import numpy as np
import pytest

from scripts.v5_forecast_adaptive import DEVELOPMENT, HELD_OUT, metrics, panel


def test_profile_partitions_replay_and_dimensions():
    x, y, groups = panel(931, 3, DEVELOPMENT)
    assert x.shape == (24, 18)
    assert y.shape == (24, 5)
    assert tuple(dict.fromkeys(groups)) == DEVELOPMENT
    assert np.array_equal(x, panel(931, 3, DEVELOPMENT)[0])
    assert not set(map(tuple, x)).intersection(map(tuple, panel(932, 3, DEVELOPMENT)[0]))
    assert not set(DEVELOPMENT).intersection(HELD_OUT)


def test_calibration_score_and_availability_are_explicit():
    # Center error of +/- 1 is inside a radius of 2; error of 3 is outside.
    result = metrics(np.array([-1, 1, 3, 100.]), np.full(4, 4.),
                     np.array([True, True, True, False]))
    assert result["coverage"] == pytest.approx(2/3)
    assert result["interval_score"] == pytest.approx((4+4+24)/3)
    assert result["calibration_error"] == pytest.approx(.9-2/3)
    assert result["availability"] == .75
    assert result["withheld"] == 1


def test_no_predictions_has_no_numeric_metrics():
    result = metrics(np.ones(2), np.ones(2), np.zeros(2, dtype=bool))
    assert result["coverage"] is None
    assert result["mae"] is None
    assert result["interval_score"] is None
    assert result["availability"] == 0
    assert result["abstention"] == 1
