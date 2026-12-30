import numpy as np
import pandas as pd
from scripts.v5_diabetes_missingness import candidates
from scripts.v5_forecast_shift_mix import delayed_jump


def test_missingness_transform_fits_only_training_columns():
    x = pd.DataFrame({"a": [0., 1., 2., 3., 4., 5.],
                      "b": [np.nan, 2., 3., 4., 5., 6.]})
    y = [0, 0, 0, 1, 1, 1]
    scalar, indicators = candidates()
    scalar.fit(x, y)
    indicators.fit(x, y)
    assert scalar[0].transform(x).shape == (6, 2)
    assert indicators[0].transform(x).shape == (6, 3)
    assert indicators[0].indicator_.features_.tolist() == [1]


def test_delayed_jump_synthetic_partition_replays():
    a, b = delayed_jump(1004, 8)
    assert a.shape[0] == 8 and b.shape == (8, 5)
    assert np.array_equal(a, delayed_jump(1004, 8)[0])
    assert not np.array_equal(a, delayed_jump(1005, 8)[0])
    assert np.mean(abs(b[:, 2:])) > np.mean(abs(b[:, :2]))+5
