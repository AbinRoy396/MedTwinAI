import numpy as np
import pytest

from scripts.v5_forecast_cqr import conformal_score, corrections, describe, unpack


def test_crossed_quantiles_repaired_without_changing_median():
    quantiles = np.array([[[3., 2., 1.], [1., 2., 3.]]])
    point, lower, upper = unpack(quantiles)
    assert point.tolist() == [[2., 2.]]
    assert lower.tolist() == [[1., 1.]]
    assert upper.tolist() == [[3., 3.]]
    with pytest.raises(ValueError):
        unpack(np.array([[[1., 2., np.nan]]]))


def test_calibration_uses_only_eligible_rows_in_each_stratum():
    groups = np.repeat([0, 1], 11)
    scores = np.array([[1.]]*10 + [[100.]] + [[3.]]*10 + [[200.]])
    keep = np.ones(22, dtype=bool)
    keep[[10, 21]] = False
    assert corrections(scores, groups, np.array([1, 0]), keep).tolist() == [[3.], [1.]]
    keep[0:3] = False
    with pytest.raises(ValueError, match="insufficient calibration"):
        corrections(scores, groups, np.array([1, 0]), keep)


def test_asymmetric_interval_score_and_abstention():
    y = np.array([1., 3., 100.])
    lo = np.array([0., 0., 0.])
    hi = np.array([2., 2., 2.])
    point = np.array([.5, 2.5, 0.])
    assert conformal_score(y, lo, hi).tolist() == [0., 1., 98.]
    summary = describe(y, point, lo, hi, np.array([True, True, False]))
    assert summary["coverage"] == .5
    assert summary["interval_score"] == 12.
    assert summary["mae"] == .5
    assert summary["availability"] == pytest.approx(2/3)
    assert describe(y, point, lo, hi, np.zeros(3, bool))["coverage"] is None
