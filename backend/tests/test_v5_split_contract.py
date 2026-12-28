import numpy as np
import pytest
from scripts.v5_split_contract import grouped_folds, validate


def test_grouped_outer_and_inner_cover_each_row_once():
    groups=np.repeat(np.arange(40),2)
    y=np.tile([0,1],40)
    outer=grouped_folds(y,groups,5,500)
    for a,b in outer:
        assert not set(groups[a]) & set(groups[b])
        for q,r in grouped_folds(y[a],groups[a],4,501):
            assert not set(groups[a][q]) & set(groups[a][r])


def test_reject_leaky_or_partial_partitions():
    y=np.tile([0,1],4)
    g=np.repeat(np.arange(4),2)
    good=grouped_folds(y,g,2,500)
    for bad in (good[:1], good*2, [(np.array([0,1,2,3]),np.array([0,1,6,7]))]):
        with pytest.raises(ValueError):
            validate(y,g,bad)
    with pytest.raises(ValueError):
        grouped_folds(y,np.array([0,0,1,1,2,2,3,np.nan]),2,500)
