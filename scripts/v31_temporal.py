"""Locked V3.1 GRU validation policy comparison. No clinical onset labels."""
import json
from pathlib import Path
import numpy as np


def alerts(score, truth):
    last = -6
    false = 0
    first = None
    for t, value in enumerate(score):
        if value >= 0.094 and t - last >= 6:
            last = t
            if not truth[t]:
                false += 1
            elif first is None:
                first = t
    return false, first


def evaluate(p,y,lengths):
    if len(p)!=len(y) or sum(lengths)!=len(y) or not np.isfinite(p).all() or set(y)!={0,1}:
        raise ValueError("alignment")
    offset=0
    rows=[]
    for size in lengths:
        if size<=0:
            raise ValueError("empty stay")
        s=p[offset:offset+size]
        t=y[offset:offset+size]
        offset+=size
        ma=np.r_[s[0],(s[1:]+s[:-1])/2]
        a,x=alerts(s,t)
        b,z=alerts(ma,t)
        rows.append([size,t.any(),a,b,x is not None,z is not None,
                     int(z)-int(x) if x is not None and z is not None else np.nan])
    r=np.array(rows)
    delta=r[:,6]
    rng=np.random.default_rng(310)
    samples=r[rng.integers(len(r),size=(5000,len(r)))]
    changes=((samples[:,:,3]-samples[:,:,2]).sum(1)*24/samples[:,:,0].sum(1))
    return dict(stays=len(rows),hours=int(r[:,0].sum()),positives=int(r[:,1].sum()),
                false_alerts=r[:,2:4].sum(0).astype(int).tolist(),
                detected=r[:,4:6].sum(0).astype(int).tolist(),
                later=int((delta>0).sum()),earlier=int((delta<0).sum()),same=int((delta==0).sum()),
                false_alerts_per_day=(r[:,2:4].sum(0)*24/r[:,0].sum()).tolist(),
                delta_ci95=np.quantile(changes,[.025,.975]).tolist())


if __name__=="__main__":
    data=np.load("D:/MedTwinAI-v170/gru.npz")
    results=evaluate(data["val_scores"].ravel(),data["val_truth"].ravel(),data["val_lengths"])
    Path("ai/evaluation/v31/candidates/sepsis.json").write_text(json.dumps(results,indent=2)+"\n")
