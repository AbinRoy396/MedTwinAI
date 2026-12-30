import numpy as np
import pytest
from scripts.v5_state_space import filtered, panel


def test_irregular_filter_is_finite_and_increases_forecast_variance():
    t=np.array([-90,-78,-30,0])
    y=np.array([10.,11.,9.,10.])
    points,sd=filtered(t,y,.05,1,True)
    assert len(points)==5 and np.isfinite(points).all()
    assert np.all(np.diff(sd)>0)
    assert np.array_equal(points,filtered(t,y,.05,1,True)[0])
    for dates,values in (([0,0,1],[1,2,3]),([0,1,2],[1,np.nan,3])):
        with pytest.raises(ValueError):
            filtered(np.array(dates),np.array(values),.05,1,True)


def test_fresh_profile_partitions_and_unseen_jump():
    a=panel(1104,8,("late_jump",))
    b=panel(1105,8,("late_jump",))
    assert all(len(row[0])==len(row[1]) for row in a)
    assert not np.array_equal(a[0][1],b[0][1])
    assert np.mean([abs(row[2][2]-row[1][-1]) for row in a]) > 8
