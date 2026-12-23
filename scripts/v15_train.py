"""Frozen statistical protocol. Fit and seal before a separate held-out pass."""
import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, balanced_accuracy_score, brier_score_loss,
                             confusion_matrix, log_loss, roc_auc_score)
from sklearn.preprocessing import StandardScaler

from ai.v15_features import NAMES
from scripts.v15_data import cohort, group
from scripts.v15_fetch import outside

SEED = 1515
GRID = np.arange(1,101)/200


def save(path,obj):
    text=json.dumps(obj,allow_nan=False,sort_keys=True,indent=2)+"\n"
    if path.exists() and path.read_text()!=text:
        raise ValueError("Refusing to replace existing results")
    path.write_text(text,encoding="ascii",newline="\n")
    return sha256(text.encode()).hexdigest()


def rates(y,p,t):
    tn,fp,fn,tp=map(int,confusion_matrix(y,p>=t,labels=[0,1]).ravel())
    return dict(n=len(y),positive=tp+fn,negative=tn+fp,threshold=t,
                matrix=[[tn,fp],[fn,tp]],accuracy=(tn+tp)/len(y),
                balanced_accuracy=balanced_accuracy_score(y,p>=t),
                precision=tp/(tp+fp) if tp+fp else None,sensitivity=tp/(tp+fn),
                specificity=tn/(tn+fp),f1=2*tp/(2*tp+fp+fn),fpr=fp/(tn+fp),
                fnr=fn/(fn+tp),alert_rate=(tp+fp)/len(y),false_per_stay=fp/len(y),
                roc_auc=roc_auc_score(y,p),average_precision=average_precision_score(y,p),
                brier=brier_score_loss(y,p))


def intervals(y,p,t):
    rng=np.random.default_rng(SEED)
    samples=[]
    for _ in range(1000):
        idx=rng.integers(len(y),size=len(y))
        if len(np.unique(y[idx]))==2:
            samples.append(rates(y[idx],p[idx],t))
    return {k:np.quantile([s[k] for s in samples if s[k] is not None],[.025,.975]).tolist()
            for k in ("accuracy","sensitivity","specificity","roc_auc","average_precision","brier","f1")}


def calibration(y,p):
    result=[]
    for lo,hi in zip([0,.01,.025,.05,.1,.2],[.01,.025,.05,.1,.2,1.01]):
        mask=(lo<=p)&(p<hi)
        if mask.any():
            result.append([lo,int(mask.sum()),float(p[mask].mean()),float(y[mask].mean())])
    return result


def transform(x,median):
    return np.column_stack((np.where(np.isnan(x),median,x),np.isnan(x).astype(float)))


def arrays(rows):
    return np.asarray([r[1] for r in rows],float),np.array([r[2] for r in rows])


def describe(rows):
    x,y=arrays(rows)
    return dict(n=len(rows),positive=int(y.sum()),negative=int(len(y)-y.sum()),prevalence=y.mean(),
                missing=np.isnan(x).sum(axis=0).tolist(),quartiles=np.nanpercentile(x,[25,50,75],axis=0).tolist(),
                assignment_sha256=sha256("\n".join(sorted(r[0] for r in rows)).encode()).hexdigest())


def fit(task,split,source):
    x,y=arrays(split["train"])
    vx,vy=arrays(split["validation"])
    median=np.nanmedian(x,axis=0)
    scaler=StandardScaler().fit(transform(x,median))
    z=scaler.transform(transform(x,median))
    vz=scaler.transform(transform(vx,median))
    models=[]
    for c in (.1,1.):
        m=LogisticRegression(C=c,max_iter=2000,tol=1e-10,random_state=SEED).fit(z,y)
        prob=m.predict_proba(vz)[:,1]
        models.append((log_loss(vy,prob),c,m,prob))
    _,c,m,vp=min(models,key=lambda row:row[:2])
    t=float(max(GRID,key=lambda a:balanced_accuracy_score(vy,vp>=a)))
    names=NAMES[task]
    return dict(task=task,version=task+"-1.5.0-lr1",features=names,trained="2026-12-15",
                source_hash=source,threshold=t,median=median.tolist(),center=scaler.mean_.tolist(),
                scale=scaler.scale_.tolist(),weights=m.coef_[0].tolist(),intercept=float(m.intercept_[0]),
                C=c,prevalence=float(y.mean()),validation_losses={str(v[1]):v[0] for v in models},
                train=rates(y,m.predict_proba(z)[:,1],t),validation=rates(vy,vp,t),
                validation_majority=rates(vy,np.full(len(vy),y.mean()),.5))


def predict(m,x):
    z=(transform(x,m["median"])-m["center"])/m["scale"]
    return 1/(1+np.exp(-(z@np.array(m["weights"])+m["intercept"])))


def evaluate(task,rows,m):
    x,y=arrays(rows)
    p=predict(m,x)
    t=m["threshold"]
    report=dict(test=rates(y,p,t),majority=rates(y,np.full(len(y),m["prevalence"]),.5),
                calibration=calibration(y,p),intervals=intervals(y,p,t),
                operating_points=[rates(y,p,a) for a in (.05,.1,.5)])
    groups={"age_under_60":x[:,0]<60,"age_60_plus":x[:,0]>=60}
    if task=="sepsis":
        lead=np.array([r[3] or 0 for r in rows])
        detected=lead[(p>=t)&(y==1)]
        report["proxy_lead_hours"]={str(i):int((detected==i).sum()) for i in range(7,19)}
        report["median_lead"]=float(np.median(detected)) if len(detected) else None
        report["last_three_hours"]=rates(y,predict(m,np.array([r[4] for r in rows],float)),t)
    else:
        groups.update(sex_1=x[:,1]==1,sex_2=x[:,1]==2,hypertension=x[:,3]==1,no_hypertension=x[:,3]==0)
    report["groups"]={k:rates(y[mask],p[mask],t) for k,mask in groups.items()
                      if min(sum(y[mask]),sum(1-y[mask]))>=10}
    return report,[[r[0],int(r[2]),float(pi)] for r,pi in zip(rows,p)]


def run(root,stage,task):
    rows,counts,source=cohort(root,task)
    split={k:[r for r in rows if group(r[0])==k] for k in ("train","validation","test")}
    folder=root/task
    folder.mkdir(exist_ok=True)
    model=folder/"model.json"
    seal=folder/"seal.txt"
    if stage=="fit":
        if seal.exists():
            raise ValueError("Already frozen. Use a fresh reproduction directory.")
        m=fit(task,split,source)
        seal.write_text(save(model,m))
        print(task,"sealed",seal.read_text())
    else:
        if sha256(model.read_bytes()).hexdigest()!=seal.read_text():
            raise ValueError("Model changed")
        m=json.loads(model.read_text())
        if m["source_hash"]!=source or m["features"]!=NAMES[task]:
            raise ValueError("Protocol drift")
        report,pred=evaluate(task,split["test"],m)
        report.update(exclusions=counts,splits={k:describe(v) for k,v in split.items()},
                      model_sha256=seal.read_text(),source_hash=source)
        save(folder/"predictions.json",pred)
        print(task,save(folder/"report.json",report))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=outside)
    parser.add_argument("stage",choices=["fit","score"])
    args=parser.parse_args()
    for task in NAMES:
        run(args.root,args.stage,task)
