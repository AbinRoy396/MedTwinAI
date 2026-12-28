"""Synthetic irregular local-level filtering with held-out calibration."""
import argparse
import json
from pathlib import Path
import numpy as np
from scripts.v5_twin_learning import DAYS
from scripts.v5_forecast_stress import interval
from scripts.v5_forecast_cqr import describe

FAMILIES=("stable","rising","falling","seasonal","sparse","noisy","outlier","step")


def panel(seed, n, families):
    rng=np.random.default_rng(seed)
    t=np.arange(-90,181)
    rows=[]
    for name in families:
        for _ in range(n):
            slope={"rising":.04,"falling":-.04}.get(name,0.)
            values=rng.uniform(60,120)+slope*t+rng.normal(0,3 if name=="noisy" else 1,len(t))
            if name in ("seasonal","sparse","outlier"):
                values+=4*np.sin(t/21+rng.uniform(0,6.28))
            if name=="step":
                values[t>=rng.integers(-40,41)]+=rng.choice([-8.,8.])
            if name=="late_jump":
                values[t>=45]+=rng.choice([-12.,12.])
            if name=="outlier":
                values[rng.choice(91,3,replace=False)]+=rng.choice([-15.,15.],3)
            keep=np.r_[0,np.sort(rng.choice(np.arange(1,90),15 if name=="sparse" else 68,replace=False)),90]
            rows.append((t[keep],values[keep],values[90+np.array(DAYS)],name))
    return rows


def noise(values):
    increments=np.diff(values)
    return float((np.median(abs(increments-np.median(increments)))/.67448975)**2/2)


def filtered(t, y, q, floor, robust):
    if len(t)<3 or len(t)!=len(y) or not np.isfinite(y).all() or np.any(np.diff(t)<=0):
        raise ValueError("invalid history")
    r=max(floor,noise(y))
    level=float(y[0])
    variance=r
    for dt,value in zip(np.diff(t),y[1:],strict=True):
        variance+=q*dt
        innovation=value-level
        if robust:
            bound=3*np.sqrt(variance+r)
            innovation=np.clip(innovation,-bound,bound)
        gain=variance/(variance+r)
        level+=gain*innovation
        variance=(1-gain)*variance
    return np.repeat(level,len(DAYS)), np.sqrt(variance+q*np.array(DAYS)+r)


def evaluate(rows,q,floor,robust):
    values=[filtered(t,y,q,floor,robust) for t,y,_,_ in rows]
    return np.array([v[0] for v in values]),np.array([v[1] for v in values])


def run():
    train=panel(1101,100,FAMILIES)
    tune=panel(1102,100,FAMILIES)
    cal=panel(1103,150,FAMILIES)
    test=panel(1104,300,FAMILIES+("late_jump",))
    floor=max(.01,float(np.median([noise(y) for _,y,_,_ in train])))
    target=lambda rows: np.array([v[2] for v in rows])
    options=[]
    for q in (.005,.05,.2):
        for robust in (False,True):
            p,_=evaluate(tune,q,floor,robust)
            options.append((float(abs(p-target(tune)).mean()),q,robust))
    _,q,robust=min(options)
    pc,sc=evaluate(cal,q,floor,robust)
    pt,st=evaluate(test,q,floor,robust)
    widths=interval(abs(pc-target(cal))/sc)*st
    last=lambda rows: np.repeat(np.array([v[1][-1] for v in rows])[:,None],len(DAYS),axis=1)
    base=last(test)
    radius=interval(last(cal)-target(cal))
    result={}
    tags=np.array([v[3] for v in test])
    yt=target(test)
    for name,p,w in (("persistence",base,np.broadcast_to(radius,base.shape)),("filter",pt,widths)):
        result[name]={}
        for tag in ("all",*FAMILIES,"late_jump"):
            mask=np.ones(len(test),bool) if tag=="all" else tags==tag
            result[name][tag]={str(h):describe(yt[mask,j],p[mask,j],(p-w)[mask,j],
                                      (p+w)[mask,j],np.ones(mask.sum(),bool)) for j,h in enumerate(DAYS)}
    a,b=result["filter"],result["persistence"]
    screens=dict(all_family_coverage=all(a[g][str(h)]["coverage"]>=.9 for g in (*FAMILIES,"late_jump") for h in DAYS),
                 lower_mae=all(a["all"][str(h)]["mae"]<b["all"][str(h)]["mae"] for h in DAYS),
                 lower_interval_score=all(a["all"][str(h)]["interval_score"]<b["all"][str(h)]["interval_score"] for h in DAYS),
                 width_no_worse=all(a["all"][str(h)]["width"]<=b["all"][str(h)]["width"] for h in DAYS))
    return dict(synthetic=True,promoted=False,train=len(train),tune=len(tune),calibration=len(cal),evaluation=len(test),
                selected=dict(q=q,robust=robust,variance_floor=floor),tuning=options,screens=screens,methods=result)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    result=run()
    with args.out.open("x",encoding="utf8") as out:
        json.dump(result,out,indent=2,allow_nan=False,default=lambda x:x.tolist())
        out.write("\n")
