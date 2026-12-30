"""Nested development selection with simultaneous task margins. No external claims."""
import json
import tempfile
from pathlib import Path
import time
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, RobustScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict
from sklearn.metrics import brier_score_loss
from threadpoolctl import threadpool_limits
from scripts.v167_policy import assess, LIMIT
from scripts.v32_stats import report
from scripts.v32_tabular import transform
from scripts.v5_split_contract import grouped_folds
from scripts.v5_experiment import configuration
from ai.train_heart_benchmark import load_site, SITES, FEATURES, NUMERIC, CATEGORICAL

OUT=Path("ai/evaluation/v5")
OLD=OUT.parent/"v32"
IDS={"ckd":1,"diabetes":4,"liver":10,"stroke":21}


def select_cut(y,p,site,limits):
    if not np.isfinite(p).all() or np.any((p<0)|(p>1)):
        raise ValueError("score range")
    cuts=np.unique(np.r_[0.,p,.5,1.])
    margins=[]
    for key in np.unique(site):
        a=site==key
        if set(y[a])!={0,1}:
            raise ValueError("class absent")
        for label,floor in enumerate([limits[1],limits[0]]):
            scores=np.sort(p[a&(y==label)])
            below=np.searchsorted(scores,cuts)/len(scores)
            margins.append((1-below if label else below)-floor)
    margin=np.min(margins,axis=0)
    winner=np.lexsort((np.abs(cuts-.5),-margin))[0]
    return float(cuts[winner]),float(margin[winner])


def fit_selected(x,y,g,train,model_id,sites=None):
    config=configuration()
    u=x.iloc[train]
    site=np.zeros(len(u)) if sites is None else sites[train]
    cv=grouped_folds(y[train],g[train],config["selection"]["folds"],
                     config["selection"]["seed"])
    candidates=[]
    linear, boosted=config["candidates"]
    for model in (LogisticRegression(C=linear["C"],max_iter=linear["max_iter"]),
                  HistGradientBoostingClassifier(max_leaf_nodes=boosted["max_leaf_nodes"],
                  l2_regularization=boosted["l2_regularization"],
                  max_iter=boosted["max_iter"],learning_rate=boosted["learning_rate"],
                  early_stopping=boosted["early_stopping"],random_state=boosted["seed"])):
        prep=make_pipeline(SimpleImputer(strategy="median"),RobustScaler())
        if sites is not None:
            prep=ColumnTransformer([("measurements",prep,NUMERIC),
                  ("codes",OneHotEncoder(handle_unknown="ignore",sparse_output=False),CATEGORICAL)])
        pipe=make_pipeline(prep,model)
        oof=cross_val_predict(pipe,u,y[train],method="predict_proba",cv=cv)[:,1]
        candidates.append((brier_score_loss(y[train],oof),pipe,oof))
    loss,pipe,p=min(candidates,key=lambda r:r[0])
    cut,margin=select_cut(y[train],p,site,LIMIT[model_id])
    pipe.fit(u,y[train])
    return pipe,dict(model=type(pipe[-1]).__name__,cutoff=cut,margin=margin,inner_brier=loss)


def predict(x,y,g,train,test,model_id,sites=None):
    if set(g[train])&set(g[test]):
        raise ValueError("overlap")
    pipe,config=fit_selected(x,y,g,train,model_id,sites)
    return pipe.predict_proba(x.iloc[test])[:,1],dict(**config,n=len(test))


def evaluate(model_id,y,p,g,cut):
    metrics=report(y,p,g,cut)
    rank=report(y,p,g)
    screen=assess(model_id,dict(metrics,auroc=rank["auroc"],auprc=rank["auprc"]))
    return dict(decisions=metrics,probability_at_half=rank,failures=screen)


def study(key,frame,y,g,source):
    if key=="heart":
        return
    start=time.monotonic()
    if source!=json.loads((OLD/(key+".json")).read_text())["quality"]["source"]:
        raise ValueError("source")
    x=transform(key,frame)
    if key=="ckd":
        x=x[["age","bp","htn","dm","cad"]]
        g=pd.util.hash_pandas_object(x,index=False).to_numpy()
    p=np.zeros(len(y))
    cut=np.zeros(len(y))
    folds=[]
    for a,b in grouped_folds(y,g,5,500):
        p[b],config=predict(x,y,g,a,b,IDS[key])
        cut[b]=config["cutoff"]
        folds.append(config)
    result=evaluate(IDS[key],y,p,g,cut)
    result.update(folds=folds,source=source,features=list(x),seconds=time.monotonic()-start)
    result["age"]={}
    for label,mask in [("under60",x.age<60),("older",x.age>=60)]:
        ix=mask.to_numpy()
        if len(set(y[ix]))==2:
            result["age"][label]=report(y[ix],p[ix],g[ix],cut[ix])
    save(key,result)


def save(key,result):
    with (OUT/(key+".json")).open("x") as out:
        json.dump(result,out,indent=2,allow_nan=False,default=lambda v:v.tolist())


def sites():
    old=json.loads((OLD/"sites.json").read_text())
    data=[]
    for site in SITES:
        path=Path(tempfile.gettempdir())/"medtwin-eval-sources"/f"processed.{site}.data"
        x,source=load_site(site,local=path)
        if source["sha256"]!=old[site]["source"]["sha256"]:
            raise ValueError("site source")
        data.append(x.assign(site=site))
    d=pd.concat(data,ignore_index=True)
    x=d[FEATURES].astype(float)
    y=d.target.to_numpy()
    g=pd.util.hash_pandas_object(x,index=False).to_numpy()
    result={}
    for site in SITES:
        ix=d.site.to_numpy()==site
        test=np.flatnonzero(ix)
        train=np.flatnonzero(~ix & ~np.isin(g,g[test]))
        p,config=predict(x,y,g,train,test,9,d.site.to_numpy())
        result[site]=dict(**evaluate(9,y[test],p,g[test],config["cutoff"]),config=config)
    save("sites",result)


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


        sites()
        development()
