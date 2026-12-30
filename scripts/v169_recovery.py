"""Development-only ablations and frozen tabular candidates. No registry writes."""
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import (ExtraTreesClassifier, GradientBoostingClassifier,
                              HistGradientBoostingClassifier, RandomForestClassifier)
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
from scripts import v164 as v
from scripts.v169_fetch import ROOT
from scripts.v167_policy import LIMIT, assess

OUT=Path("ai/evaluation/v169")


def save(name, obj):
    OUT.mkdir(exist_ok=True)
    (OUT/(name+".json")).write_text(json.dumps(obj,indent=2,allow_nan=False,
        default=lambda a:a.tolist())+"\n",encoding="utf8")


def pipe(est):
    return make_pipeline(SimpleImputer(add_indicator=True),StandardScaler(),est)


def study(i,key,x,y):
    groups=pd.util.hash_pandas_object(x,index=False).to_numpy()
    v.require(len(np.unique(groups))==len(y) and "target" not in x,"duplicate/target")
    cv=list(StratifiedGroupKFold(5,shuffle=True,random_state=169).split(x,y,groups))
    for a,b in cv:
        v.require(not set(groups[a])&set(groups[b]),"profile overlap")
    options={
        "balanced_lr":pipe(LogisticRegression(class_weight="balanced",max_iter=2000)),
        "extra":pipe(ExtraTreesClassifier(n_estimators=180,class_weight="balanced",min_samples_leaf=4,random_state=169,n_jobs=1)),
        "gb":pipe(GradientBoostingClassifier(n_estimators=70,max_depth=2,random_state=169)),
        "hist":pipe(HistGradientBoostingClassifier(max_iter=75,max_leaf_nodes=6,early_stopping=False,random_state=169)),
        "calibrated_rf":CalibratedClassifierCV(pipe(RandomForestClassifier(
            n_estimators=100,min_samples_leaf=4,random_state=169,n_jobs=1)),cv=3,method="sigmoid")}
    out=dict(parent=i,features=list(x.columns),profile_duplicates=0,patient_ids=None,
             folds=5,missing_cells=int(x.isna().sum().sum()),oof={})
    best=None
    for name,model in options.items():
        p=cross_val_predict(model,x,y,cv=cv,method="predict_proba")[:,1]
        def rank(t):
            se=np.mean(p[y==1]>=t)
            sp=np.mean(p[y==0]<t)
            return min(se-LIMIT[i][0],sp-LIMIT[i][1]),se+sp
        t=max(np.arange(1,100)/100,key=rank)
        m=out["oof"][name]=v.score(y,p,t,"row")
        order=(not assess(i,m),*rank(t),-m["brier"])
        if best is None or order>best[0]:
            best=order,name,t
    _,name,t=best
    path=ROOT/(key+".joblib")
    joblib.dump(dict(model=options[name].fit(x,y),threshold=t,features=list(x.columns)),path)
    out.update(selected=name,threshold=t,sha256=v.sha(path),status="BLOCKED" if not assess(i,out["oof"][name]) else "FAIL")
    if i==1:
        old=v.read("ai/evaluation/v168/replacement_experiments.json")[key]
        frozen=v.verified(ROOT.parent/"MedTwinAI-v168"/old["artifact"],old["sha256"])
        out["prior"]=old["sha256"]
        out["ablation"]={}
        for label,z,target in [
            ("repeat_different_split",x,y),
            ("missingness_only",x.isna().astype(float),y),
            ("without_renal_markers",x.drop(columns=["al","sc","bu","sg","su"]),y),
            ("history_only",x[["age","bp","htn","dm","cad"]],y),
            ("permutation_control",x,np.random.default_rng(169).permutation(y))]:
            p=cross_val_predict(clone(frozen["model"]),z,target,cv=cv,method="predict_proba")[:,1]
            out["ablation"][label]=v.score(target,p,frozen["threshold"],"row")
    return out


def main():
    results={}
    for i,key in [(1,"ckd"),(4,"diabetes"),(10,"liver")]:
        _,s,c,a,b=v.public(i)
        v.require(s["sha256"]==v.ROWS[str(i)]["dataset_sha256"],"source")
        if i in (1,10):
            f,cols,_,g=v.load_task(key,v.D)
            _,_,test=v.split_task(key,f,cols,g)
            a=a[~pd.util.hash_pandas_object(a[c],index=False).isin(v.keys(f.iloc[test][c]))]
        v.require(not v.keys(a[c])&v.keys(b[c]),"exposed profile")
        results[key]=study(i,key,a[c],a.target.to_numpy())
        results[key]["source"]=s["sha256"]
    source=v.RAW/"tabular/heart_disease.csv"
    v.require(v.sha(source)==v.ROWS["19"]["dataset_sha256"],"source")
    f=pd.read_csv(source,na_values="?")
    x=f.iloc[:,:-1].astype(float)
    results["heart"]=study(9,"heart",x,(f.target>0).to_numpy(int))
    results["heart"].update(source=v.sha(source),also_for=19)
    save("selection",results)
    item=results["heart"]
    obj=v.verified(ROOT/"heart.joblib",item["sha256"])
    seen=v.keys(x)
    sites={}
    for site in ("switzerland","va"):
        path=v.CACHE/f"processed.{site}.data"
        v.require(v.sha(path)==v.PINS["heart"][site],"site")
        b=pd.read_csv(path,names=f.columns,na_values="?").dropna(subset=["target"])
        b[["chol","trestbps"]]=b[["chol","trestbps"]].replace(0,np.nan)
        b=b.drop_duplicates(list(x.columns),keep=False)
        b=b[~pd.util.hash_pandas_object(b[x.columns].astype(float),index=False).isin(seen)]
        z=b[x.columns].astype(float)
        seen.update(v.keys(z))
        sites[site]=dict(patient_overlap=None,source=v.sha(path),metrics=v.score(
            (b.target>0).to_numpy(int),v.positive(obj,z),obj["threshold"],"row"))
    save("exposed_heart",sites)


if __name__=="__main__":
    with threadpool_limits(1):
        main()
