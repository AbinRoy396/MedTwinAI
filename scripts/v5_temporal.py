"""Engineering forecasts and exposed temporal policy comparison. Never clinical."""
import argparse
from hashlib import file_digest
from pathlib import Path
import numpy as np
from scripts.v31_temporal import alerts
from scripts.v5_study import save
from scripts.v32_stats import report

HORIZONS=(7,30,60,90,180)


def predict(t,x,h):
    if h not in HORIZONS or len(t)!=len(x) or len(t)<3 or not np.all(np.diff(t)>0):
        raise ValueError("time or horizon")
    if not np.isfinite(t).all() or not np.isfinite(x).all():
        raise ValueError("values")
    level=x[0]
    for gap,value in zip(np.diff(t),x[1:]):
        level+=(1-.8**gap)*(value-level)
    z=t-t.mean()
    slope=z@(x-x.mean())/(z@z+10000.)
    return [x[-1],x[-3:].mean(),level,x.mean()+slope*(t[-1]+h-t.mean())]


def forecast():
    rng=np.random.default_rng(510)
    errors=[]
    for _ in range(200):
        t=np.arange(271)
        x=(rng.uniform(60,120)+rng.uniform(-.04,.04)*t
           +4*np.sin(t/23+rng.uniform(0,6.28))+rng.normal(0,1.5,len(t)))
        seen=np.flatnonzero(rng.random(91)>.2)
        errors.append([predict(t[seen],x[seen],h)-x[seen[-1]+h] for h in HORIZONS])
    calibration,test=np.split(np.array(errors),2)
    radius=np.sort(abs(calibration),axis=0)[90]
    methods=["last","recent","ema","ridge"]
    result={}
    for i,h in enumerate(HORIZONS):
        result[h]={}
        for j,key in enumerate(methods):
            e=test[:,i,j]
            result[h][key]=dict(n=len(e),mae=abs(e).mean(),rmse=np.sqrt((e**2).mean()),
                    bias=e.mean(),radius=radius[i,j],coverage=(abs(e)<=radius[i,j]).mean())
    save("forecast",dict(synthetic=True,calibration_profiles=100,results=result))


def vote(scores):
    if not len(scores) or not np.isfinite(scores).all() or np.any((scores<0)|(scores>1)):
        raise ValueError("invalid window")
    # Second largest in a trailing three-hour window, reset at each stay.
    return np.median(np.lib.stride_tricks.sliding_window_view(np.pad(scores,(2,0)),3),axis=1)


def temporal(source):
    with source.open("rb") as stream:
        digest=file_digest(stream,"sha256").hexdigest()
    with np.load(source) as d:
        y,p,lens=d["val_truth"].ravel(),d["val_scores"].ravel(),d["val_lengths"]
    if sum(lens)!=len(y) or len(p)!=len(y) or min(lens)<1:
        raise ValueError("sequence")
    rows=[]
    start=0
    scores=[]
    for n in lens:
        window=slice(start,start+n)
        q=vote(p[window])
        scores.append(q)
        a,t=alerts(p[window],y[window])
        b,u=alerts(q,y[window])
        rows.append([a,b,t is not None,u is not None,t is not None and (u is None or u>t)])
        start+=n
    counts=np.array(rows).sum(0)
    save("sepsis",dict(source_sha256=digest,stays=len(lens),hours=len(y),false_alerts=counts[:2],detected=counts[2:4],
            delayed_or_lost=counts[4],false_per_day=counts[:2]*24/len(y),
            hourly=report(y,np.concatenate(scores),np.repeat(np.arange(len(lens)),lens),.094)))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gru",type=Path,required=True)
    args=parser.parse_args()
    forecast()
    temporal(args.gru)
