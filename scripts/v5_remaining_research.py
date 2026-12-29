"""Prespecified development ablation and simultaneous synthetic forecast intervals."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
from scipy.stats import binomtest, spearmanr
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import RobustScaler
from threadpoolctl import threadpool_limits

from scripts.v5_candidate import default_source, local_development, profile_keys
from scripts.v5_split_contract import grouped_folds
from scripts.v5_study import select_cut, evaluate
from scripts.v167_policy import LIMIT
from scripts.v32_stats import contrast
from scripts.v5_state_space import FAMILIES, panel, noise, evaluate as filter_panel
from scripts.v5_forecast_stress import interval
from scripts.v5_forecast_cqr import describe
from scripts.v5_twin_learning import DAYS


def ablation(source):
    digest = json.loads(Path("ai/evaluation/v5/diabetes.json").read_text())["source"]
    _, cols, train, holdout = local_development(source, digest)
    if profile_keys(train[cols]) & profile_keys(holdout[cols]):
        raise ValueError("Development partition overlap")
    x, y = train[cols].astype(float), train.target.to_numpy()
    groups = pd.util.hash_pandas_object(x, index=False).to_numpy()
    folds = grouped_folds(y, groups, 5, 1501)
    results, predictions = {}, {}
    for name, features in (("all", cols), ("ablation", [c for c in cols if c not in {"insulin", "skin_thickness"}])):
        p, cut = np.zeros(len(y)), np.zeros(len(y))
        ranks = []
        permutation = {feature: [] for feature in features}
        for a, b in folds:
            pipe = make_pipeline(SimpleImputer(strategy="median"), RobustScaler(), LogisticRegression(C=.25,max_iter=1000))
            inner = grouped_folds(y[a], groups[a], 4, 1502)
            oof = cross_val_predict(pipe, x.iloc[a][features], y[a], cv=inner, method="predict_proba")[:, 1]
            cutoff, _ = select_cut(y[a], oof, np.zeros(len(a)), LIMIT[4])
            pipe.fit(x.iloc[a][features], y[a])
            p[b] = pipe.predict_proba(x.iloc[b][features])[:, 1]
            cut[b] = cutoff
            ranks.append(abs(pipe[-1].coef_[0]))
            baseline_error = np.mean((y[b]-p[b])**2)
            rng = np.random.default_rng(1503+len(ranks))
            for feature in features:
                changes=[]
                for _ in range(10):
                    shifted=x.iloc[b][features].copy()
                    shifted[feature]=rng.permutation(shifted[feature].to_numpy())
                    changes.append(float(np.mean((y[b]-pipe.predict_proba(shifted)[:,1])**2)-baseline_error))
                permutation[feature].append(float(np.mean(changes)))
        results[name] = dict(**evaluate(4,y,p,groups,cut), features=features,
                             rank_stability=float(np.mean([spearmanr(a,b).statistic for i,a in enumerate(ranks) for b in ranks[i+1:]])),
                             permutation_brier_increase=permutation)
        predictions[name] = p
    return dict(source=digest, n=len(y), groups=len(set(groups)), independent=False, promoted=False,
                fold_digest=sha256(b"".join(np.asarray(b,dtype="<i8").tobytes() for _,b in folds)).hexdigest(),
                methods=results, paired=contrast(y,predictions["all"],predictions["ablation"],groups))


def forecast(*, horizon_specific=False):
    seed = 1601 if horizon_specific else 1501
    train, tune, cal, test = (panel(seed,100,FAMILIES), panel(seed+1,100,FAMILIES),
                              panel(seed+2,150,FAMILIES), panel(seed+3,300,FAMILIES+("late_jump",)))
    targets = lambda rows: np.array([r[2] for r in rows])
    last = lambda rows: np.repeat(np.array([r[1][-1] for r in rows])[:,None], len(DAYS), axis=1)
    started=perf_counter()
    floor=max(.01,float(np.median([noise(y) for _,y,_,_ in train])))
    _,q,robust=min((float(abs(filter_panel(tune,q,floor,robust)[0]-targets(tune)).mean()),q,robust)
                   for q in (.005,.05,.2) for robust in (False,True))
    pc,sc=filter_panel(cal,q,floor,robust)
    training_seconds=perf_counter()-started
    started=perf_counter()
    pt,st=filter_panel(test,q,floor,robust)
    filter_seconds=perf_counter()-started
    yc,yt=targets(cal),targets(test)
    labels=np.array([r[3] for r in cal]); tags=np.array([r[3] for r in test])
    score=abs(pc-yc)/sc
    if horizon_specific:
        radius=np.max([interval(score[labels==g]) for g in FAMILIES],axis=0)
    else:
        simultaneous=np.max(score,axis=1)
        radius=max(float(interval(simultaneous[labels==g,None])[0]) for g in FAMILIES)
    started=perf_counter()
    base=last(test); base_width=np.broadcast_to(interval(last(cal)-yc),base.shape)
    persistence_seconds=perf_counter()-started
    candidate="worst_family_horizon" if horizon_specific else "worst_family_simultaneous"
    methods={}
    for name,p,w in (("persistence",base,base_width),(candidate,pt,radius*st)):
        methods[name]={}
        for tag in ("all",*FAMILIES,"late_jump"):
            mask=np.ones(len(test),bool) if tag=="all" else tags==tag
            methods[name][tag]={}
            for j,h in enumerate(DAYS):
                y,pred,width=yt[mask,j],p[mask,j],w[mask,j]
                r=describe(y,pred,pred-width,pred+width,np.ones(len(y),bool))
                ci=binomtest(int((abs(y-pred)<=width).sum()),len(y)).proportion_ci(method="wilson")
                r["coverage_ci95"]=[ci.low,ci.high]
                methods[name][tag][str(h)]=r
    a,b=methods[candidate],methods["persistence"]
    screens=dict(all_family_coverage=all(a[g][str(h)]["coverage"]>=.9 for g in (*FAMILIES,"late_jump") for h in DAYS),
                 lower_mae=all(a["all"][str(h)]["mae"]<b["all"][str(h)]["mae"] for h in DAYS),
                 lower_interval_score=all(a["all"][str(h)]["interval_score"]<b["all"][str(h)]["interval_score"] for h in DAYS),
                 width_no_worse=all(a["all"][str(h)]["width"]<=b["all"][str(h)]["width"] for h in DAYS))
    result=dict(synthetic=True,promoted=False,train=len(train),tune=len(tune),calibration=len(cal),evaluation=len(test),
                selected=dict(q=q,robust=robust,floor=floor,radius=radius),screens=screens,methods=methods)
    if horizon_specific:
        result.update(seeds=list(range(seed,seed+4)), timings_seconds={
            "filter_training_tuning_calibration":training_seconds,"filter_evaluation":filter_seconds,
            "persistence_calibration_and_evaluation":persistence_seconds})
    return result


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--source",type=Path,default=default_source())
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument("--ablation-only",action="store_true")
    mode.add_argument("--horizon-forecast-only",action="store_true")
    args=parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    with threadpool_limits(1):
        if args.horizon_forecast_only:
            result=dict(forecast=forecast(horizon_specific=True))
        else:
            result=dict(ablation=ablation(args.source))
            if not args.ablation_only:
                result["forecast"]=forecast()
    with args.out.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2,allow_nan=False,default=lambda value:value.tolist())
