"""Retrospective operating-point stress tests. No adjustment on test data."""
import numpy as np
import pandas as pd
from scripts import v163 as b
from scripts.v169_recovery import ROOT, OUT, save, v
from scripts.v169_sepsis import burden


def run():
    dev=b.read(OUT.parent/"v168/development_thresholds.json")
    out={}
    for i in (23,25):
        trial=dev[str(i)]
        b.require(trial["sha256"]==v.ROWS[str(i)]["sha256"],"weight drift")
        z=np.load(ROOT/f"{i}.npz")
        y,p=z["truth"],z["scores"]
        cut=trial["development"]["threshold"]
        entry=out[i]=dict(weights=trial["sha256"],threshold=cut,exposed=True,
                          original=v.score(y,p,v.ROWS[str(i)]["metrics"]["threshold"],"row"),
                          candidate=v.score(y,p,cut,"row"))
        if i==23:
            f,c,_,g=b.load_task("diabetes_529",b.BASE/"MedTwinAI-phase21/data")
            _,_,t=b.split_task("diabetes_529",f,c,g)
            frame=f.iloc[t]
            np.testing.assert_array_equal(frame.target,y)
            # Drop all copies of repeated profiles, never pick a label by position.
            unique=~frame.duplicated(c,keep=False).to_numpy()
            entry["singleton_profiles"]=v.score(y[unique],p[unique],cut,"row")
    ids=b.read(b.R/"manifests/sepsis-splits.json")
    by={r.patient:r for r in b.sep.load_records(b.R)[0]}
    rows=[by[k] for k in ids["test"]]
    z=np.load(ROOT/"27.npz")
    ys=[r.target for r in rows]
    np.testing.assert_array_equal(np.concatenate(ys),z["truth"])
    ps=np.split(z["scores"],np.cumsum([len(y) for y in ys])[:-1])
    t=v.original(27)["threshold"]
    consecutive=[np.minimum(p,np.r_[0,p[:-1]]) for p in ps]
    out[27]=dict(threshold=t,original=burden(ys,ps,t),two_consecutive=burden(ys,consecutive,t),
                 definition="Two consecutive hours above the frozen threshold then six-hour cooldown")
    save("operating_points",out)


if __name__=="__main__":
    run()
