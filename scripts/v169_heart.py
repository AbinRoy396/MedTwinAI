"""Cross-source reduced-feature stress test. No imputation of absent original inputs."""
from zipfile import ZipFile
import joblib
import numpy as np
import pandas as pd
from scripts import v163 as b
from scripts.v169_recovery import ROOT,OUT,save,pipe,LogisticRegression,v,threadpool_limits


def run():
    train,_=b.load_site("cleveland",local=b.CACHE/"processed.cleveland.data")
    x=train[["age","sex"]].copy()
    for j,name in enumerate(("typical","atypical","nonanginal")):
        x[name]=(train.cp==j).astype(int)
    model=pipe(LogisticRegression(class_weight="balanced",C=.3,max_iter=1000))
    path=ROOT/"reduced.joblib"
    joblib.dump(dict(model=model.fit(x,train.target),threshold=.5),path)
    h=b.sha(path)
    frozen=v.verified(path,h)
    src=ROOT/"heart412.zip"
    v.require(b.sha(src)==b.read(OUT/"source_search.json")["412"]["sha256"],"archive")
    with ZipFile(src) as archive:
        f=pd.read_excel(archive.open(next(k for k in archive.namelist() if k.endswith(".xlsx"))))
    z=pd.DataFrame(dict(age=f.Age,sex=f.Sex.map({"Male":1,"Fmale":0}),
        typical=f["Typical Chest Pain"],atypical=f.Atypical.map({"Y":1,"N":0}),
        nonanginal=f.Nonanginal.map({"Y":1,"N":0})))
    y=f.Cath.map({"Cad":1,"Normal":0})
    v.require(not z.isna().any().any() and not y.isna().any() and
              z.iloc[:,2:].sum(axis=1).max()<=1,"schema")
    p=v.positive(frozen,z)
    save("heart_transfer",dict(source="UCI 412",weights=h,features=list(z.columns),
        train=len(x),training_source="UCI 45 Cleveland",repeated_profiles=int(z.duplicated().sum()),
        matches=int(pd.util.hash_pandas_object(z.astype(float),index=False).isin(v.keys(x.astype(float))).sum()),
        patient_overlap=None,metrics=v.score(y.to_numpy(),p,.5,"row"),
        limitation="All negative pain indicators share reference coding. CAD definitions and symptom elicitation may differ."))


if __name__=="__main__":
    with threadpool_limits(1):
        run()
