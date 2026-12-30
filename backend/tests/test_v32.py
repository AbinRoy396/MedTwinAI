from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import json
import numpy as np
import pytest

from ai.research_worker import binary_score, unique_fields
from app.encounter_evidence import snapshot
from app.research_longitudinal import local_level, split_guard, ReviewedExposure
from scripts.v32_stats import threshold, report


@pytest.mark.parametrize("p", [[[1,1]],[[0,.4]], [[.3,.7],[.2,.8]],
                               [[False,True]], [[0,float("nan")]], [0,1]])
def test_probability_contract(p):
    with pytest.raises(ValueError):
        binary_score(p)


def test_duplicate_input_and_valid_score():
    with pytest.raises(ValueError):
        json.loads('{"x":{"value":1,"value":2}}',object_pairs_hook=unique_fields)
    assert binary_score([[.2,.8]])==.8


def test_validation_cutoff():
    y=np.array([0,0,0,0,1,1])
    p=np.array([.1,.3,.4,.8,.6,.7])
    t=threshold(y,p)
    assert t==.6
    r=report(y,p,cut=np.repeat(t,6))
    assert r["fp"]==1 and r["fn"]==0 and "auroc" not in r
    with pytest.raises(ValueError):
        threshold(y,np.zeros(6))


def test_scope_and_split():
    with pytest.raises(ValueError):
        snapshot("p"," ",datetime.now(timezone.utc),lambda *_:pytest.fail(),authorize=lambda *_:True)
    data=dict(train=["a"],development=["b"],test=["c"])
    assert split_guard(data)==3
    for bad in ("c",["a"],[" c"],[]):
        with pytest.raises(ValueError):
            split_guard(dict(data,test=bad))


def test_causal_history():
    now=datetime.now(timezone.utc)
    def point(days):
        t=now+timedelta(days=days)
        return SimpleNamespace(vital_type=SimpleNamespace(value="egfr"),value=100+days,
                               measured_at=t,recorded_at=t,unit="mL/min/1.73m2")
    points=[point(-60),point(-30),point(0)]
    result=local_level(points,now)
    assert result["observations"]==3
    late=point(-1)
    late.recorded_at=now+timedelta(days=2)
    assert local_level([late,*points,point(5)],now)==result
    assert local_level(points+[point(0)],now) is None
    assert local_level(points[:2],now) is None


def test_endpoint_specific_evidence():
    t=datetime.now(timezone.utc)
    info=dict(patient="fixture",encounter="visit",drug="A",dose=1.,unit="test",started=t,
              ended=t+timedelta(days=4),assessed=t+timedelta(days=2),
              followup_end=t+timedelta(days=3),source="fixture",review="review")
    ReviewedExposure(**info,endpoint="adr",outcome="event")
    for key,value in [("interaction","minor"),("response","response"),("adr","major")]:
        with pytest.raises(ValueError):
            ReviewedExposure(**info,endpoint=key,outcome=value)
    ReviewedExposure(**info,endpoint="interaction",outcome="minor",concomitant="B",
                     concurrent_start=t,concurrent_end=t+timedelta(days=2))
    with pytest.raises(ValueError):
        ReviewedExposure(**info,endpoint="interaction",outcome="minor",concomitant="B",
                         concurrent_start=t+timedelta(days=2),concurrent_end=t+timedelta(days=3))
