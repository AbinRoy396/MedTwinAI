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
