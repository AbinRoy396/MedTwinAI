"""Grouped retrospective prior-status comparison on pinned public development files."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import RobustScaler
from threadpoolctl import threadpool_limits
from scripts.v15_data import stroke, group
from scripts.v5_grouped_stack import folds, logits, paired
from scripts.v5_study import evaluate, select_cut, LIMIT
from scripts.v32_tabular import transform


def development(root):
    pin=json.loads(Path("ai/v15/stroke.json").read_text())
    raw=(root/"inputs.json").read_bytes()
    if sha256(raw).hexdigest()!=pin["source_hash"]:
        raise ValueError("source manifest mismatch")
    manifest=json.loads(raw)
    for part in ("DEMO","MCQ","BMX","BPQ"):
        name=part+"_I.xpt"
        if sha256((root/name).read_bytes()).hexdigest()!=manifest[name]:
            raise ValueError("source digest mismatch")
    rows=[r for r in stroke(root,Counter()) if group(r[0])=="train"]
    g=np.array([r[0] for r in rows])
    if len(np.unique(g))!=len(g):
        raise ValueError("duplicate respondent")
    x=transform("stroke",pd.DataFrame([r[1] for r in rows],columns=pin["features"]))
    return x,np.array([r[2] for r in rows]),g,pin["source_hash"]


def run(root):
    x,y,g,source=development(root)
    pred=np.empty((len(y),2))
    cuts=np.empty_like(pred)
    timings=np.zeros((2,2))
    for a,b in folds(y,g,5,500):
        inner=folds(y[a],g[a],4,501)
        for j,weight in enumerate((None,"balanced")):
            start=perf_counter()
            model=make_pipeline(SimpleImputer(strategy="median"),RobustScaler(),
                                LogisticRegression(C=.25,class_weight=weight,max_iter=1000))
            p=cross_val_predict(model,x.iloc[a],y[a],cv=inner,method="predict_proba")[:,1]
            calibrator=LogisticRegression(C=10,max_iter=1000).fit(logits(p)[:,None],y[a]) if j else None
            if calibrator is not None:
                p=calibrator.predict_proba(logits(p)[:,None])[:,1]
            cut,_=select_cut(y[a],p,np.zeros(len(a)),LIMIT[21])
            model.fit(x.iloc[a],y[a])
            timings[j,0]+=perf_counter()-start
            start=perf_counter()
            score=model.predict_proba(x.iloc[b])[:,1]
            if calibrator is not None:
                score=calibrator.predict_proba(logits(score)[:,None])[:,1]
            timings[j,1]+=perf_counter()-start
            pred[b,j]=score
            cuts[b,j]=cut
    result={}
    for j,name in enumerate(("logistic","weighted_calibrated")):
        result[name]=evaluate(21,y,pred[:,j],g,cuts[:,j])
        result[name].update(training_seconds=timings[j,0],outer_prediction_seconds=timings[j,1])
    delta=paired(y,pred,cuts,g)
    advance=not result["weighted_calibrated"]["failures"] and delta["brier"]["delta"]<=0 and all(
        delta[k]["delta"]>=0 for k in ("sensitivity","specificity"))
    return dict(source=source,n=len(y),endpoint="reported prior stroke status",independent=False,
                clinical=False,promoted=False,advance=bool(advance),methods=result,paired=delta)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source",type=Path,default=Path("D:/MedTwinAI-v15"))
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    with threadpool_limits(1):
        result=run(args.source)
    with args.out.open("x",encoding="utf8") as out:
        json.dump(result,out,indent=2,allow_nan=False,default=lambda x:x.tolist())
        out.write("\n")
