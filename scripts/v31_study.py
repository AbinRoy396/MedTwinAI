"""Exploratory development only. Preserve V2.5 exclusions and folds."""
from pathlib import Path
import json
import numpy as np
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.metrics import roc_curve
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict
from threadpoolctl import threadpool_limits
from scripts.v25_metrics import metrics
from scripts.v23_study import ROOT, fit, sha, cxr_parts

OUT = Path("ai/evaluation/v31/candidates")
OUT.mkdir(exist_ok=True)


def save(key, data):
    (OUT / (key + ".json")).write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def tabular(key, x, y, g):
    p = np.empty(len(y))
    decision = np.empty(len(y))
    folds = []
    for a, b in StratifiedGroupKFold(5, shuffle=True, random_state=230).split(x,y,g):
        inner = list(StratifiedGroupKFold(3, shuffle=True, random_state=231).split(x.iloc[a], y[a], g[a]))
        trials = []
        for leaf in [2, 10]:
            model = make_pipeline(SimpleImputer(add_indicator=True),
                ExtraTreesClassifier(n_estimators=160, min_samples_leaf=leaf, random_state=310, n_jobs=1))
            v = cross_val_predict(model,x.iloc[a],y[a],cv=inner,method="predict_proba")[:,1]
            trials.append((float(np.mean((y[a]-v)**2)),leaf,v,model))
        loss,leaf,v,model = min(trials, key=lambda trial:trial[0])
        f,t,h = roc_curve(y[a],v)
        cut = float(h[1+np.argmax((t-f)[1:])])
        model.fit(x.iloc[a],y[a])
        p[b] = model.predict_proba(x.iloc[b])[:,1]
        decision[b] = p[b]>=cut
        folds.append(dict(leaf=leaf,cut=cut,inner_brier=loss))
    fixed=metrics(y,p,0.5,g)
    binary=metrics(y,decision,0.5,g)
    fields=["accuracy","balanced_accuracy","sensitivity","specificity","precision","f1","confusion_tn_fp_fn_tp"]
    nested={k:binary[k] for k in fields}
    nested["ci95"]={k:binary["ci95"][k] for k in fields if k in binary["ci95"]}
    save(key,dict(folds=folds,probabilities_at_half=fixed,inner_cutoffs=nested,independent=False,promoted=False))


def image():
    path=ROOT.parent/"MedTwinAI-phase19/data/pneumoniamnist.npz"
    if sha(path)!=json.loads((ROOT/"cnn.json").read_text())["source"]:
        raise ValueError("digest")
    parts,_=cxr_parts(np.load(path))
    x,y=parts["train"]
    z,t=parts["val"]
    x,z=x.reshape(-1,784),z.reshape(-1,784)
    _,idx,n=np.unique(x,axis=0,return_index=True,return_counts=True)
    ids=idx[n==1]
    model=fit().fit(x[ids],y[ids])
    rim=np.ones((28,28),bool)
    rim[2:-2,2:-2]=False
    rim=rim.ravel()
    damaged=z.copy()
    damaged[:,rim]=0
    result={}
    for label,test in [("clean",z),("black",damaged)]:
        ref=model.predict_proba(test)[:,1]
        repaired=test.copy()
        flat=np.ptp(test[:,rim],axis=1)==0
        repaired[flat]=np.pad(test[flat].reshape(-1,28,28)[:,2:-2,2:-2],((0,0),(2,2),(2,2)),mode="reflect").reshape(-1,784)
        result[label]=dict(changed=int(flat.sum()),control=metrics(t,ref,.5),repair=metrics(t,model.predict_proba(repaired)[:,1],.5,base=ref))
    save("image",result)


def development():
    import pandas as pd

    from scripts.v170_nested import v

    def record(k, x, y, source, g=None):
        if g is None:
            g = pd.util.hash_pandas_object(x, index=False).to_numpy()
        tabular(k, x, y, g)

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
        image()

        development()
