import numpy as np
import pytest
from scripts.v5_forecast_stress import interval, panel


def test_calibration_finite_sample_rank():
    assert interval(np.arange(20).reshape(10, 2)).tolist() == [18, 19]
    for bad in (np.zeros((8, 5)), np.full((40, 5), np.nan)):
        with pytest.raises(ValueError):
            interval(bad)


def test_panels_replay_and_separate():
    x, y, m = panel(830, 2)
    assert (x.shape, y.shape, m.shape) == ((16, 10), (16, 5), (16,))
    assert np.array_equal(x, panel(830, 2)[0])
    assert not set(map(tuple, x)).intersection(map(tuple, panel(831, 2)[0]))
