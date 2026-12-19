"""Offline model selection. OOF metrics are selection evidence only."""
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
from scripts import v164 as v
from scripts.v168_fetch import ROOT
from scripts.v167_policy import LIMIT, assess

OUT = Path("ai/evaluation/v168")


def save(name, obj):
    OUT.mkdir(exist_ok=True)
    (OUT / (name + ".json")).write_text(json.dumps(obj, indent=2, allow_nan=False,
                                                   default=lambda x:x.tolist())+"\n")


def fit(i, x, y, groups, name):
    splits = list(StratifiedGroupKFold(5, shuffle=True, random_state=168).split(x,y,groups))
    for a,b in splits:
        v.require(not set(groups[a]) & set(groups[b]), "group leakage")
    results = {}
    best = None
    for tag, est in [
        ("lr", LogisticRegression(C=.3, max_iter=2000)),
        ("balanced", LogisticRegression(C=.3, class_weight="balanced", max_iter=2000)),
        ("extra", ExtraTreesClassifier(n_estimators=200, min_samples_leaf=3,
                                        class_weight="balanced", random_state=168,n_jobs=1)),
        ("hgb", HistGradientBoostingClassifier(max_iter=70,max_leaf_nodes=7,
                                                early_stopping=False,random_state=168))]:
        pipe = make_pipeline(SimpleImputer(add_indicator=True),StandardScaler(),est)
        p = cross_val_predict(pipe,x,y,cv=splits,method="predict_proba")[:,1]
        def margin(t):
            se = np.mean(p[y==1]>=t)
            sp = np.mean(p[y==0]<t)
            return min(se-LIMIT[i][0], sp-LIMIT[i][1]), se+sp
        t = max(np.arange(1,100)/100,key=margin)
        m = v.score(y,p,t,"row")
        results[tag] = m
        rank = (not assess(i,m), *margin(t), -m["brier"])
        if best is None or rank>best[0]:
            best = rank, tag, pipe, t
    _,tag,pipe,t = best
    path = ROOT / ("candidate_"+name+".joblib")
    joblib.dump(dict(model=pipe.fit(x,y),threshold=t,features=list(x.columns)),path)
    return dict(parent=i, selected=tag,sha256=v.sha(path),artifact=path.name,
                development=results,feature_order=list(x.columns),group_overlap=0)


def run():
    ROOT.mkdir(exist_ok=True)
    results = {}
    for i,key in [(1,"ckd"),(4,"diabetes"),(10,"liver")]:
        _,s,c,a,b = v.public(i)
        v.require(s["sha256"] == v.ROWS[str(i)]["dataset_sha256"],"source")
        if i in (1,10):
            f,cols,_,g = v.load_task(key,v.D)
            _,_,test = v.split_task(key,f,cols,g)
            a = a[~pd.util.hash_pandas_object(a[c],index=False).isin(v.keys(f.iloc[test][c]))]
        v.require(not v.keys(a[c]) & v.keys(b[c]),"holdout")
        results[key] = fit(i,a[c],a.target.to_numpy(),pd.util.hash_pandas_object(
            a[c],index=False).to_numpy(),key)
        results[key]["dataset"] = s["sha256"]
    path = v.RAW/"tabular/heart_disease.csv"
    v.require(v.sha(path)==v.ROWS["19"]["dataset_sha256"],"heart")
    f = pd.read_csv(path,na_values="?")
    x = f.iloc[:,:-1].astype(float)
    heart = results["heart"] = fit(9,x,(f.target>0).to_numpy(int),
        pd.util.hash_pandas_object(x,index=False).to_numpy(),"heart")
    heart.update(dataset=v.sha(path),also_for=19)
    save("replacement_experiments",results)
    model = v.verified(ROOT/heart["artifact"],heart["sha256"])
    seen = v.keys(x)
    sites = {}
    for site in ("switzerland","va"):
        path = v.CACHE/f"processed.{site}.data"
        v.require(v.sha(path)==v.PINS["heart"][site],"site")
        b = pd.read_csv(path,names=f.columns,na_values="?").dropna(subset=["target"])
        b[["chol","trestbps"]] = b[["chol","trestbps"]].replace(0,np.nan)
        b = b.drop_duplicates(list(x.columns),keep=False)
        b = b[~pd.util.hash_pandas_object(b[x.columns].astype(float),index=False).isin(seen)]
        z = b[x.columns].astype(float)
        seen.update(v.keys(z))
        y = (b.target>0).to_numpy(int)
        sites[site] = dict(sha256=v.sha(path),feature_overlap=0,patient_overlap=None,
                           candidate=v.score(y,v.positive(model,z),model["threshold"],"row"))
        for i in (9,19):
            obj=v.original(i)
            a=obj["imputer"]
            zz=obj["scaler"].transform(a.transform(z[list(a.feature_names_in_)]))
            sites[site][str(i)]=v.score(y,v.positive(obj,zz),.5,"row")
    save("exposed_sites",sites)


if __name__ == "__main__":
    with threadpool_limits(1):
        run()
