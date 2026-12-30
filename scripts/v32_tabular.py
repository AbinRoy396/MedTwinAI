"""Paired grouped development study. No deployment adapters."""
import hashlib
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.preprocessing import RobustScaler
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict
from sklearn.metrics import roc_auc_score
from threadpoolctl import threadpool_limits
from scripts.v32_stats import report, contrast, threshold

BASE=Path("D:/MedTwinAI-v32/development")
OUT=Path("ai/evaluation/v32")


def models():
    return [
        make_pipeline(SimpleImputer(strategy="median",add_indicator=True),RobustScaler(),
                      LogisticRegression(C=.25,max_iter=2000)),
        make_pipeline(SimpleImputer(strategy="median",add_indicator=True),
                      RandomForestClassifier(n_estimators=120,min_samples_leaf=5,
                          random_state=320,class_weight="balanced_subsample",n_jobs=1)),
        HistGradientBoostingClassifier(max_leaf_nodes=7,max_iter=60,learning_rate=.06,
                                       early_stopping=False,l2_regularization=2,random_state=320)]


def transform(key,frame):
    x=frame.astype(float).copy()
    if key=="liver":
        x["enzyme_ratio"]=x.sgot/x.sgpt.where(x.sgpt>0)
        for k in ("total_bilirubin","direct_bilirubin","sgpt","sgot","enzyme_ratio"):
            x[k]=np.log1p(x[k].where(x[k]>=0))
    if key=="stroke":
        x["age2"]=(x.age/50)**2
        x["age_bp"]=x.age*x.hypertension
    return x


def ablate(key,x):
    if key=="ckd":
        yield "missing_only",x.isna().astype(float)
        yield "age_bp",x[["age","bp"]]
        yield "reduced",x.drop(columns=["al","sc","bu","sg"])
    if key=="diabetes":
        for k in ("glucose","insulin"):
            yield "without_"+k,x.drop(columns=k)
        yield "reduced",x.drop(columns=["glucose","insulin"])
    if key in ("liver","stroke"):
        yield "raw",x


def study(key,frame,y,g,source):
    target=OUT/(key+".json")
    if target.exists():
        raise ValueError("existing study")
    root=BASE/key
    root.mkdir(parents=True,exist_ok=True)
    x=transform(key,frame)
    if np.isinf(x.to_numpy()).any() or len(x)!=len(g) or set(y)!={0,1}:
        raise ValueError("schema")
    raw=pd.util.hash_pandas_object(frame,index=False)
    quality=dict(n=len(y),positive=int(y.sum()),groups=len(set(g)),
        repeated_profiles=int(raw.duplicated().sum()),
        conflicting_profiles=int((pd.DataFrame(dict(key=raw.values,y=y)).groupby("key").y.nunique()>1).sum()),
        missing=frame.isna().sum().to_dict(),zeros=(frame==0).sum().to_dict(),source=source)
    folds=list(StratifiedGroupKFold(5,shuffle=True,random_state=230).split(x,y,g))
    scores=np.full((5,len(y)),np.nan)
    cut=np.full(len(y),np.nan)
    perm=np.zeros((x.shape[1],len(y)))
    manifest=[]
    for i,(a,b) in enumerate(folds):
        if set(g[a])&set(g[b]):
            raise ValueError("split")
        inner=list(StratifiedGroupKFold(3,shuffle=True,random_state=231).split(x.iloc[a],y[a],g[a]))
        fits=models()
        oof=[]
        for j,model in enumerate(fits):
            oof.append(cross_val_predict(model,x.iloc[a],y[a],cv=inner,method="predict_proba")[:,1])
            model.fit(x.iloc[a],y[a])
            scores[j,b]=model.predict_proba(x.iloc[b])[:,1]
        mean=np.mean(oof,axis=0)
        cal=LogisticRegression(C=10,max_iter=1000).fit(mean[:,None],y[a])
        scores[3,b]=scores[:3,b].mean(0)
        scores[4,b]=cal.predict_proba(scores[3,b,None])[:,1]
        t=threshold(y[a],mean)
        cut[b]=cal.predict_proba([[t]])[0,1]
        path=root/f"fold{i}.joblib"
        joblib.dump(dict(schema=list(x.columns),models=fits,calibrator=cal,cut=cut[b[0]],task=key),path)
        manifest.append(dict(fold=i,n=len(b),threshold=float(cut[b[0]]),bytes=path.stat().st_size,
                             sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        rng=np.random.default_rng(320+i)
        for j,col in enumerate(x.columns):
            z=x.iloc[b].copy()
            z[col]=rng.permutation(z[col].values)
            altered=np.mean([m.predict_proba(z)[:,1] for m in fits],axis=0)
            perm[j,b]=cal.predict_proba(altered[:,None])[:,1]
    np.savez(root/"scores.npz",scores=scores,cut=cut,y=y,group=g)
    names=["logistic","balanced_forest","boosting","mean","calibrated"]
    results={name:report(y,s,g) for name,s in zip(names,scores)}
    results["constrained"]=report(y,scores[4],g,cut)
    for label,z in ablate(key,frame):
        pred=cross_val_predict(models()[0],z,y,cv=folds,method="predict_proba")[:,1]
        results[label]=report(y,pred,g)
    sub={}
    if "age" in x:
        for name,mask in [("under60",x.age<60),("older",x.age>=60),("unknown",x.age.isna())]:
            ix=mask.to_numpy()
            if ix.any():
                sub[name]=dict(n=int(ix.sum()),positive=int(y[ix].sum()))
                if len(set(y[ix]))==2:
                    sub[name].update(fixed=report(y[ix],scores[4,ix],g[ix]),
                                     nested=report(y[ix],scores[4,ix],g[ix],cut[ix]))
    importance={k:float(roc_auc_score(y,scores[4])-roc_auc_score(y,p)) for k,p in zip(x.columns,perm)}
    result=dict(quality=quality,manifest=manifest,results=results,subgroups=sub,
                permutation_auc_drop=importance,paired=contrast(y,scores[0],scores[4],g),
                clinical=False,independent=False)
    target.write_text(json.dumps(result,indent=2,allow_nan=False,default=lambda o:o.tolist())+"\n")
    print(key,flush=True)


def development():
    import pandas as pd

    from scripts.v170_nested import v

    def record(k, x, y, source, g=None):
        if g is None:
            g = pd.util.hash_pandas_object(x, index=False).to_numpy()
        study(k, x, y, g, source)

    for i, k in [(10, "liver"), (1, "ckd"), (4, "diabetes")]:
        _, s, c, a, b = v.public(i)
        if i != 4:
            f, cols, _, g = v.load_task(k, v.D)
            _, _, test = v.split_task(k, f, cols, g)
            a = a[
                ~pd.util.hash_pandas_object(a[c], index=False).isin(
                    v.keys(f.iloc[test][c])
                )
            ]
        v.require(
            not v.keys(a[c]) & v.keys(b[c])
            and s["sha256"] == v.ROWS[str(i)]["dataset_sha256"],
            "source",
        )
        record(k, a[c], a.target.to_numpy(), s["sha256"])
    src = v.RAW / "tabular/heart_disease.csv"
    v.require(v.sha(src) == v.ROWS["19"]["dataset_sha256"], "source")
    f = pd.read_csv(src, na_values="?")
    record(
        "heart", f.iloc[:, :-1].astype(float), (f.target > 0).to_numpy(int), v.sha(src)
    )
    old = v.read("ai/v15/stroke.json")
    train = [
        r
        for r in v.training_stroke(v.BASE / "MedTwinAI-v15", v.Counter())
        if v.group(r[0]) == "train"
    ]
    record(
        "stroke",
        pd.DataFrame([r[1] for r in train], columns=old["features"], dtype=float),
        np.array([r[2] for r in train]),
        old["source_hash"],
        np.array([r[0] for r in train]),
    )


if __name__ == "__main__":
    with threadpool_limits(1):


        development()
