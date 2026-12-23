import numpy as np
import pytest
from scripts.v5_study import select_cut
from scripts.v5_temporal import predict, vote


def test_simultaneous_margin_accounts_for_every_site():
    y=np.array([0,1,0,1])
    p=np.array([.1,.6,.55,.7])
    site=np.array(["a","a","b","b"])
    cut,margin=select_cut(y,p,site,(.75,.65,.75))
    assert cut==.6 and margin==.25
    with pytest.raises(ValueError):
        select_cut(y,p,y,(.75,.65,.75))
    with pytest.raises(ValueError):
        select_cut(y,p*np.nan,site,(.75,.65,.75))


def test_vote_has_no_future_or_carryover():
    p=np.array([.2,.3,.1,.7])
    assert vote(p).tolist()==[0,.2,.2,.3]
    assert vote(p[:2]).tolist()==vote(p)[:2].tolist()
    assert vote(p[2:])[0]==0
    with pytest.raises(ValueError):
        vote(np.array([np.nan]))


def test_horizons_and_history():
    t=np.array([0,2,4])
    x=np.array([9.,9.,9.])
    assert predict(t,x,180)==[9.]*4
    for invalid in (0,365):
        with pytest.raises(ValueError):
            predict(t,x,invalid)
    with pytest.raises(ValueError):
        predict(t[::-1],x,7)
