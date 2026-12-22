from datetime import timedelta
from copy import deepcopy
import numpy as np
import pytest
from app.research_state import horizons
from scripts.evaluate_twin import records
from scripts.v35_horizon import horizon
from scripts.v36_compare import conformal


def test_censoring_and_boundary():
    known,y,s=horizon(np.array([20,50,90,90,110]),np.array([0,1,1,0,1]))
    assert known.tolist()==[False,True,True,True,True]
    assert y.tolist()==[0,1,1,0,0]
    assert s==pytest.approx(.5)
    with pytest.raises(ValueError):
        horizon(np.array([0,90]),np.array([1,0]))


def test_calibration_rank_and_small_set():
    assert conformal(np.array([1]),np.array([0.1]))==1
    assert conformal(np.zeros(9),np.arange(9)/10)==.8


def test_forecast_cutoff_and_integrity():
    rows=list(records("egfr",0).values())
    now=rows[5].measured_at
    ref=horizons(rows[:6],now)
    assert not ref["diagnostic_approval"]
    assert set(ref["estimates"])=={30,60,90,180}
    assert horizons(reversed(rows),now)==ref
    late=deepcopy(rows[1])
    late.recorded_at=now+timedelta(days=1)
    assert horizons(rows+[late],now)==ref
    assert horizons(rows+[rows[2]],now) is None
    assert horizons(rows,now+timedelta(days=1)) is None
    bad=deepcopy(rows)
    bad[0].unit="bad"
    with pytest.raises(ValueError):
        horizons(bad,now)
