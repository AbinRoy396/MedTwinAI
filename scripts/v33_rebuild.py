"""Targeted development only. Same public exclusions as V3.2."""
import hashlib
import tempfile
import time
from zipfile import ZipFile
import json
from pathlib import Path
import pandas as pd
import numpy as np
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, RobustScaler, SplineTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.impute import SimpleImputer
from threadpoolctl import threadpool_limits
from scripts.v32_stats import report, contrast
from scripts.v32_tabular import BASE, transform
from scripts.v33_sources import ROOT, OUT
from ai.train_heart_benchmark import load_site, SITES, FEATURES, NUMERIC, CATEGORICAL

OLD = OUT.parent / "v32"


def save(name, result):
    with (OUT/(name+".json")).open("x") as out:
        json.dump(result,out,indent=2,allow_nan=False,default=lambda x:x.tolist())


def grouped(x,y,g,model):
    p = np.zeros(len(y))
    for a,b in StratifiedGroupKFold(5,shuffle=True,random_state=230).split(x,y,g):
        if set(g[a]) & set(g[b]):
            raise ValueError("overlap")
        model.fit(x.iloc[a], y[a])
        p[b] = model.predict_proba(x.iloc[b])[:,1]
    return p


def study(key,frame,y,g,source):
    if key=="heart":
        return
    start=time.monotonic()
    old=json.loads((OLD/(key+".json")).read_text())
    with np.load(BASE/key/"scores.npz") as scores:
        if not (np.array_equal(scores["group"],g) and np.array_equal(scores["y"],y)
                and source==old["quality"]["source"]):
            raise ValueError("alignment")
        ref=scores["scores"][4]
    x=transform(key,frame)
    prep=RobustScaler()
    if key=="ckd":
        x=x[["age","bp","htn","dm","cad"]]
    elif key=="diabetes":
        x=x[["age","glucose","bmi","diabetes_pedigree"]]
    elif key=="liver":
        x["fraction"]=frame.direct_bilirubin/frame.total_bilirubin.where(frame.total_bilirubin>0)
        x["globulin"]=frame.total_proteins-frame.albumin
    elif key=="stroke":
        x=frame
        prep=ColumnTransformer([("age",SplineTransformer(n_knots=4,degree=2),[0])],
                               remainder=RobustScaler())
    model=make_pipeline(SimpleImputer(strategy="median"),prep,
                        LogisticRegression(C=.25,class_weight="balanced" if key=="stroke" else None))
    p=grouped(x,y,g,model)
    m=report(y,p,g)
    paired=contrast(y,ref,p,g)
    baseline=old["results"]["calibrated"]
    sub={}
    for name,idx in [("under60",frame.age<60),("older",frame.age>=60)]:
        mask=idx.to_numpy()
        if len(set(y[mask]))==2:
            sub[name]=report(y[mask],p[mask],g[mask])
    save(key,dict(metrics=m,features=list(x),subgroups=sub,paired=paired,
                  follow_up=paired["paired_ci"][0]>0 and m["brier"]<=baseline["brier"] and m["fn"]<=baseline["fn"],
                  seconds=time.monotonic()-start))


def renal():
    start=time.monotonic()
    path=ROOT/"857.zip"
    meta=json.loads((OUT/"eligible_rows.json").read_text())["857"]
    if hashlib.sha256(path.read_bytes()).hexdigest()!=meta["sha256"]:
        raise ValueError("source")
    with ZipFile(path) as z:
        df=pd.read_csv(z.open(next(n for n in z.namelist() if n.endswith(".csv"))),dtype=str)
    df=df[df["class"].isin(["ckd","notckd"])]
    y=(df["class"]=="ckd").astype(int).to_numpy()
    result={}
    for name,fields in [("background",["age","htn","dm","cad","bp (Diastolic)"]),
                        ("panel",["age","htn","dm","cad","bp (Diastolic)","hemo","al","sc","sg"])]:
        x=df[fields].apply(lambda s:s.str.strip())
        g=pd.util.hash_pandas_object(x,index=False).to_numpy()
        p=grouped(x,y,g,make_pipeline(OneHotEncoder(handle_unknown="ignore"),LogisticRegression(C=.25)))
        result[name]=dict(fields=fields,groups=len(set(g)),metrics=report(y,p,g))
    save("renal857",dict(**result,seconds=time.monotonic()-start))


def sites():
    start=time.monotonic()
    old=json.loads((OLD/"sites.json").read_text())
    data={}
    for site in SITES:
        x,source=load_site(site,local=Path(tempfile.gettempdir())/"medtwin-eval-sources"/f"processed.{site}.data")
        if source["sha256"]!=old[site]["source"]["sha256"]:
            raise ValueError("site source")
        x[FEATURES]=x[FEATURES].astype(float)
        data[site]=x.assign(site=site)
    result={}
    for site,test in data.items():
        train=pd.concat([x for k,x in data.items() if k!=site])
        def keys(df):
            return pd.util.hash_pandas_object(df[FEATURES],index=False)
        groups=keys(test)
        train=train[~keys(train).isin(groups)]
        weights=1/train.groupby("site").site.transform("size")
        prep=ColumnTransformer([("numeric",make_pipeline(SimpleImputer(),RobustScaler()),NUMERIC),
                                ("coding",OneHotEncoder(handle_unknown="ignore"),CATEGORICAL)])
        model=make_pipeline(prep,LogisticRegression(C=.25))
        model.fit(train,train.target,logisticregression__sample_weight=(weights/weights.mean()).to_numpy())
        p=model.predict_proba(test)[:,1]
        result[site]=report(test.target,p,groups.to_numpy())
    save("heart",dict(sites=result,seconds=time.monotonic()-start))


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


        renal()
        sites()
        development()
