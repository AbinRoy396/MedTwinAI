"""UCI 519. Only the separate development mortality task is eligible."""
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd

OUT=Path("ai/evaluation")


def save(version,name,data):
    folder=OUT/version
    folder.mkdir(exist_ok=True)
    with (folder/(name+".json")).open("x") as fp:
        json.dump(data,fp,indent=2,allow_nan=False,default=lambda v:v.tolist())


def horizon(days,event,h=90):
    if (len(days)!=len(event) or not np.isfinite(days).all() or min(days)<=0
            or set(event)!={0,1} or h<=0):
        raise ValueError("invalid time or outcome")
    death=(days<=h)&(event==1)
    known=death|(days>=h)
    survival=1.
    for day in np.unique(days[death]):
        survival*=1-((days==day)&death).sum()/(days>=day).sum()
    return known,death.astype(int),survival


def load(path):
    meta=json.loads((OUT/"v33/eligible_rows.json").read_text())["519"]
    if hashlib.sha256(path.read_bytes()).hexdigest()!=meta["sha256"]:
        raise ValueError("source drift")
    df=pd.read_csv(path)
    if list(df)!=meta["columns"] or len(df)!=299 or not np.isfinite(df.values).all():
        raise ValueError("unexpected fields")
    known,y,s=horizon(df.time.values,df.DEATH_EVENT.values)
    x=df.drop(columns=["time","DEATH_EVENT"])
    features=["age","sex","serum_creatinine","ejection_fraction"]
    if not (x.age.between(0,120).all() and x.ejection_fraction.between(0,100).all()
            and (x.serum_creatinine>0).all() and set(x.sex)=={0,1}):
        raise ValueError("incompatible units")
    g=pd.util.hash_pandas_object(x[features],index=False).values
    return x.loc[known,features].reset_index(drop=True),y[known],g[known],dict(
        sha256=meta["sha256"],n=len(df),known=known.sum(),early_censored=(~known).sum(),
        deaths=y.sum(),km_survival=s,groups=len(set(g[known])),independent=False)


if __name__=="__main__":
    save("v35","horizon",load(Path("D:/MedTwinAI-v33/519.zip"))[-1])
