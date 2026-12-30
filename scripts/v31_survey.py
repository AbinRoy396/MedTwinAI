"""Unweighted prior-status replication only. Public CDC files stay outside Git."""
import json
from pathlib import Path
from urllib.request import urlopen
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
from scripts import v164 as v
from scripts.v170_stats import summary

URL = "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/"
OUT = Path("ai/evaluation/v31/survey.json")
ROOT = Path("D:/MedTwinAI-v31/survey")


PINS = {
    "DEMO_L.xpt": "ca4374a158b493b8b0163e1388da21d57a18d1b9cecff2aa4e2fa2bec494fe23",
    "BMX_L.xpt": "44440c416d9ad709e8b1708a5975378ab4d5b18edc39eb5015c2ae7186500170",
    "BPQ_L.xpt": "0acde3af0526c375942fe0735e3bf69a0422bcbc606f98a478209d2f47baa4b5",
    "MCQ_L.xpt": "0889bb3eaa5adedf1a11c4af2d4776fc4c4c3cfdeea24fcedb77c4636b478f61"
}


def run():
    ROOT.mkdir(exist_ok=True,parents=True)
    if OUT.exists():
        raise ValueError("previously evaluated cycle")
    files, tables = {}, {}
    for key in ["DEMO","BMX","BPQ","MCQ"]:
        path=ROOT/(key+"_L.xpt")
        if not path.exists():
            with urlopen(URL+path.name,timeout=50) as stream:
                raw=stream.read(16000000)
            if not raw.startswith(b"HEADER RECORD") or len(raw)>=16000000:
                raise ValueError(key)
            with path.open("xb") as f:
                f.write(raw)
        files[path.name]=v.sha(path)
        v.require(files[path.name]==PINS[path.name],"cycle L digest changed")
        t=pd.read_sas(path,format="xport")
        t.columns=t.columns.str.upper()
        tables[key]=t.set_index("SEQN",verify_integrity=True)
        v.require(not tables[key].index.hasnans,"missing identifier")
    for path in [v.BASE/"MedTwinAI-v15/DEMO_I.xpt",v.BASE/"MedTwinAI-phase25/data/stroke/DEMO_J.xpt"]:
        v.require(not set(pd.read_sas(path,format="xport").SEQN).intersection(tables["DEMO"].index),"survey key overlap")
    f=tables["DEMO"].join([tables["BMX"][["BMXBMI"]],tables["BPQ"][["BPQ020"]],tables["MCQ"][["MCQ160F"]]])
    n=len(f)
    f=f[f.RIDAGEYR.between(20,80)&(f.RIDSTATR==2)&f.RIAGENDR.isin([1,2])&f.MCQ160F.isin([1,2])].copy()
    f["BPQ020"]=f.BPQ020.where(f.BPQ020.isin([1,2]))
    x=np.c_[f.RIDAGEYR,f.RIAGENDR,f.BMXBMI.where(f.BMXBMI.between(10,100)),f.BPQ020.map({1:1,2:0})]
    y=(f.MCQ160F==1).to_numpy(int)
    v.require(v.sha("ai/v15/stroke.json")==v.ROWS["21"]["sha256"],"original")
    old=v.read("ai/v15/stroke.json")
    model=v.original(28)
    z=np.c_[np.where(np.isnan(x),old["median"],x),np.isnan(x)]
    p=1/(1+np.exp(-((z-old["center"])/old["scale"]@old["weights"]+old["intercept"])))
    result=dict(source=URL,files=files,screened=n,eligible=len(y),key_overlap=0,person_linkage=None,independent=False,panels={})
    for k,prob,threshold in [("21",p,old["threshold"]),("28",v.positive(model,f[model["feature_order"]]),model["threshold"])]:
        result["panels"][k]={name:summary(y[m],prob[m],threshold) for name,m in
            [("all",x[:,0]>=20),("under60",x[:,0]<60),("older",x[:,0]>=60),("sex1",x[:,1]==1),("sex2",x[:,1]==2)]}
    with OUT.open("x") as f:
        json.dump(result,f,indent=2,allow_nan=False,default=lambda a:a.tolist())


if __name__=="__main__":
    with threadpool_limits(1):
        run()
