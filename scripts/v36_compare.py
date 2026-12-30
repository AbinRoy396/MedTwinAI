"""Nested sensitivity analysis conditional on known 90-day status."""
import time
from pathlib import Path
import numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold, GridSearchCV
from threadpoolctl import threadpool_limits
from scripts.v35_horizon import load,save
from scripts.v32_stats import report,contrast


def conformal(y,p):
    n=len(y)
    rank=int(np.ceil(.9*(n+1)))
    if not n or rank>n:
        return 1.
    return float(np.sort(np.where(y==1,1-p,p))[rank-1])


def run():
    start=time.monotonic()
    x,y,g,meta=load(Path("D:/MedTwinAI-v33/519.zip"))
    pred=np.zeros((2,len(y)))
    sets=np.zeros((2,len(y)),bool)
    outside=np.zeros(len(y),bool)
    logs=[]
    for k,(dev,test) in enumerate(StratifiedGroupKFold(5,shuffle=True,random_state=360).split(x,y,g)):
        a,b=next(StratifiedGroupKFold(4,shuffle=True,random_state=361).split(x.iloc[dev],y[dev],g[dev]))
        fit,cal=dev[a],dev[b]
        if sum(len(set(g[t])) for t in (fit,cal,test))!=len(set(g)):
            raise ValueError("overlap")
        row=dict(fit=len(fit),cal=len(cal),test=len(test),C=[])
        for j,width in enumerate((2,4)):
            z=x.iloc[:,:width]
            search=GridSearchCV(make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000)),
                {"logisticregression__C":[.1,1.]},scoring="neg_brier_score",
                cv=StratifiedGroupKFold(3,shuffle=True,random_state=362),error_score="raise")
            search.fit(z.iloc[fit],y[fit],groups=g[fit])
            row["C"].append(search.best_params_["logisticregression__C"])
            pred[j,test]=search.predict_proba(z.iloc[test])[:,1]
        q=conformal(y[cal],search.predict_proba(x.iloc[cal])[:,1])
        row.update(q=q,standardized_coefficients=search.best_estimator_[-1].coef_[0])
        sets[0,test]=pred[1,test]<=q
        sets[1,test]=1-pred[1,test]<=q
        outside[test]=((x.iloc[test]<x.iloc[fit].min())|(x.iloc[test]>x.iloc[fit].max())).any(axis=1)
        logs.append(row)
    base,full=[report(y,p,g) for p in pred]
    delta=contrast(y,*pred,g)
    coverage=sets[y,np.arange(len(y))].mean()
    single=sets.sum(axis=0)==1
    wrong=sets[1]!=y
    groups={}
    for key,mask in {"older":x.age>=60,"younger":x.age<60,"sex0":x.sex==0,"sex1":x.sex==1}.items():
        groups[key]=report(y[mask],pred[1,mask],g[mask])
    save("v36","mortality",dict(cohort=meta,folds=logs,baseline=base,expanded=full,paired=delta,
        follow_up=bool(delta["paired_ci"][0]>0 and full["brier"]<base["brier"] and coverage>=.90),
        seconds=time.monotonic()-start))
    save("v38","reliability",dict(coverage=coverage,singleton=single.sum(),singleton_errors=(single&wrong).sum(),
        abstained_positive=y[~single].sum(),empty=(sets.sum(axis=0)==0).sum(),outside=outside.sum(),
        subgroups=groups))


if __name__=="__main__":
    with threadpool_limits(1):
        run()
