"""Reconstruct the release heart model's historical split and probe separate UCI sites.

The exact release artifact is never fitted or changed. The historical replay explicitly
records duplicate-row leakage; separate-site scores remain exploratory because IDs are absent.
"""
from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (accuracy_score, average_precision_score, brier_score_loss,
    confusion_matrix, f1_score, precision_score, roc_auc_score)
from sklearn.model_selection import train_test_split

ROOT=Path(__file__).resolve().parents[1]
COLS=["age","sex","cp","trestbps","chol","fbs","restecg","thalach","exang","oldpeak","slope","ca","thal","target"]
DATASETS={"training_tabular":"ai/data/raw/tabular/heart_disease.csv",
          "training_cleveland":"ai/data/raw/uci_datasets/heart_cleveland.csv"}
SITE_NAMES=("hungarian","switzerland","va")

def file_sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def canonical(row):
    return tuple(None if pd.isna(x) else round(float(x),6) for x in row)

def score(model, pre, frame, threshold=.5, seed=162, n_boot=2000):
    y=frame["target"].astype(int).to_numpy(); features=pre["feature_names_in_"].tolist()
    X=frame[features].apply(pd.to_numeric,errors="coerce")
    z=pre["scaler"].transform(pre["imputer"].transform(X))
    p=model.predict_proba(z)[:,1]; pred=p>=threshold
    tn,fp,fn,tp=confusion_matrix(y,pred,labels=[0,1]).ravel().tolist()
    rng=np.random.default_rng(seed); idx=[np.flatnonzero(y==c) for c in (0,1)]
    ci={k:[] for k in ("accuracy","sensitivity","specificity","precision","f1","roc_auc","pr_auc","brier")}
    for _ in range(n_boot):
        ix=np.concatenate([rng.choice(v,size=len(v),replace=True) for v in idx]); yt=y[ix]; pp=p[ix]; yh=pred[ix]
        tn1,fp1,fn1,tp1=confusion_matrix(yt,yh,labels=[0,1]).ravel()
        vals={"accuracy":accuracy_score(yt,yh),"sensitivity":tp1/(tp1+fn1),"specificity":tn1/(tn1+fp1),
            "precision":precision_score(yt,yh,zero_division=0),"f1":f1_score(yt,yh,zero_division=0),
            "roc_auc":roc_auc_score(yt,pp),"pr_auc":average_precision_score(yt,pp),"brier":brier_score_loss(yt,pp)}
        for k,v in vals.items(): ci[k].append(float(v))
    return {"n":len(y),"positive_cases":int(y.sum()),"accuracy":float(accuracy_score(y,pred)),
        "balanced_accuracy":float((tp/(tp+fn)+tn/(tn+fp))/2),"sensitivity":float(tp/(tp+fn)),
        "specificity":float(tn/(tn+fp)),"precision":float(precision_score(y,pred,zero_division=0)),
        "f1":float(f1_score(y,pred,zero_division=0)),"roc_auc":float(roc_auc_score(y,p)),
        "pr_auc":float(average_precision_score(y,p)),"brier":float(brier_score_loss(y,p)),
        "confusion_matrix":[[tn,fp],[fn,tp]],"false_positives":fp,"false_negatives":fn,
        "majority_baseline_accuracy":float(max(np.mean(y),1-np.mean(y))),
        "ci95_row_bootstrap_class_stratified_2000_seed162":{k:[float(v) for v in np.quantile(vals,[.025,.975])] for k,vals in ci.items()}}

def main(output=ROOT/"ai/evaluation/v162_heart_provenance_replay.json", site_dir=Path("C:/Users/abinr/AppData/Local/Temp/medtwin-eval-sources")):
    paths={k:ROOT/v for k,v in DATASETS.items()}
    raw_a=paths["training_tabular"].read_bytes(); raw_b=paths["training_cleveland"].read_bytes()
    a=pd.read_csv(paths["training_tabular"]); b=pd.read_csv(paths["training_cleveland"],header=None,names=COLS,na_values="?")
    # The two local inputs contain the same 303 Cleveland feature rows. The source
    # script concatenates them when the optional CSV exists.
    a["target"]=pd.to_numeric(a["target"],errors="coerce"); b["target"]=pd.to_numeric(b["target"],errors="coerce")
    a["target"]=(a["target"]>0).astype(int); b["target"]=(b["target"]>0).astype(int)
    features=COLS[:-1]; same_rows=all(canonical(x)==canonical(y) for x,y in zip(a[features].to_numpy(),b[features].to_numpy()))
    df=pd.concat([a,b],ignore_index=True); artifact=ROOT/"ai/models/heart_disease_model.joblib"; digest=file_sha(artifact)
    bundle=joblib.load(artifact); model=bundle["model"]; imputer=bundle["imputer"]; scaler=bundle["scaler"]
    train_order=imputer.feature_names_in_.tolist(); declared_order=bundle["feature_names"]
    X=df[train_order].replace("?",np.nan).apply(pd.to_numeric,errors="coerce"); y=df["target"].astype(int).to_numpy()
    # Original source fitted the imputer and scaler on all rows before splitting.
    zi=scaler.transform(imputer.transform(X))
    idx=np.arange(len(y)); train_idx,test_idx=train_test_split(idx,test_size=.2,random_state=42,stratify=y)
    hist_pred=model.predict(zi[test_idx]); hist_prob=model.predict_proba(zi[test_idx])[:,1]; yt=y[test_idx]
    tn,fp,fn,tp=confusion_matrix(yt,hist_pred,labels=[0,1]).ravel().tolist()
    sig_train={canonical(v) for v in X.iloc[train_idx].to_numpy()}
    duplicate_test_in_train=sum(canonical(v) in sig_train for v in X.iloc[test_idx].to_numpy())
    test_index_sha=hashlib.sha256(np.asarray(test_idx,dtype="<i8").tobytes()).hexdigest()
    dataset_hash=hashlib.sha256(b"ai/data/raw/tabular/heart_disease.csv\0"+hashlib.sha256(raw_a).digest()+b"ai/data/raw/uci_datasets/heart_cleveland.csv\0"+hashlib.sha256(raw_b).digest()).hexdigest()
    historical={"dataset_sha256":dataset_hash,"dataset_sources":[{"path":str(paths[k].relative_to(ROOT)),"sha256":hashlib.sha256(v).hexdigest(),"rows":len(a if k=="training_tabular" else b)} for k,v in (("training_tabular",raw_a),("training_cleveland",raw_b))],
        "source_rows":len(df),"feature_rows_match_across_sources":same_rows,"train_rows":len(train_idx),"test_rows":len(test_idx),
        "positive_test_cases":int(yt.sum()),"test_index_manifest_sha256":test_index_sha,"exact_duplicate_test_feature_rows_also_in_train":int(duplicate_test_in_train),
        "preprocessing_fit_before_split":True,"feature_contract_matches_preprocessor":declared_order==train_order,
        "artifact_declared_feature_names":declared_order,"preprocessor_feature_names_in":train_order,
        "artifact_embedded_metrics":bundle["metrics"],"replayed_metrics":{"accuracy":float(accuracy_score(yt,hist_pred)),"f1":float(f1_score(yt,hist_pred)),"roc_auc":float(roc_auc_score(yt,hist_prob)),"confusion_matrix":[[tn,fp],[fn,tp]]},
        "embedded_metrics_exactly_reproduced":(float(accuracy_score(yt,hist_pred))==bundle["metrics"]["accuracy"] and float(f1_score(yt,hist_pred))==bundle["metrics"]["f1"] and float(roc_auc_score(yt,hist_prob))==bundle["metrics"]["auc"]),
        "accuracy":float(accuracy_score(yt,hist_pred)),"balanced_accuracy":float((tp/(tp+fn)+tn/(tn+fp))/2),
        "sensitivity":float(tp/(tp+fn)),"specificity":float(tn/(tn+fp)),"precision":float(precision_score(yt,hist_pred,zero_division=0)),
        "pr_auc":float(average_precision_score(yt,hist_prob)),"brier":float(brier_score_loss(yt,hist_prob)),
        "valid_independent_holdout":False,"failure_reason":"The two source CSVs contain duplicate Cleveland rows; a row-random split places matching feature rows on both sides. Preprocessing was also fit before the split, and IDs are absent."}
    train_signatures={canonical(v) for v in df[train_order].replace("?",np.nan).apply(pd.to_numeric,errors="coerce").to_numpy()}
    site_rows=[]
    for site in SITE_NAMES:
        path=site_dir/f"processed.{site}.data"
        raw=path.read_bytes(); frame=pd.read_csv(path,header=None,names=COLS,na_values="?").dropna(subset=["target"]).copy()
        frame["target"]=(pd.to_numeric(frame["target"],errors="coerce")>0).astype(int)
        for col in train_order: frame[col]=pd.to_numeric(frame[col],errors="coerce")
        overlap=frame[train_order].apply(lambda row:canonical(row.to_numpy()),axis=1).isin(train_signatures)
        removed=int(overlap.sum()); frame=frame.loc[~overlap].copy()
        contradictory=frame.groupby(train_order,dropna=False)["target"].transform("nunique").gt(1)
        conflict_count=int(contradictory.sum()); frame=frame.loc[~contradictory].drop_duplicates(train_order)
        metrics=score(model,{"imputer":imputer,"scaler":scaler,"feature_names_in_":np.asarray(train_order)},frame)
        site_rows.append({"site":site,"dataset_url":f"https://archive.ics.uci.edu/ml/machine-learning-databases/heart-disease/processed.{site}.data",
            "dataset_sha256":hashlib.sha256(raw).hexdigest(),"excluded_exact_training_feature_matches":removed,
            "excluded_conflicting_duplicate_features":conflict_count,"patient_ids_available":False,
            "metric_status":"EXPLORATORY; person-level overlap cannot be fully checked because source identifiers are absent",**metrics})
    combined={"status":"NOT COUNTED AS INDEPENDENT PASS","reason":"Different UCI clinical sites and exact feature-row overlaps were screened, but patient identifiers are absent and site-only provenance cannot certify person-level non-overlap.","sites":site_rows}
    out={"model_id":"release:heart_disease_model.joblib","artifact":"ai/models/heart_disease_model.joblib","artifact_sha256":digest,
        "historical_evidence_route":"HISTORICAL HOLDOUT REPRODUCED","validation":"FAIL","historical_replay":historical,
        "supplemental_external_site_attempt":combined,"reproduction_command":"python -m scripts.v162_replay_heart_and_sites"}
    output.parent.mkdir(parents=True,exist_ok=True); output.write_text(json.dumps(out,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps(out,indent=2,allow_nan=False))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,default=ROOT/"ai/evaluation/v162_heart_provenance_replay.json");p.add_argument("--site-dir",type=Path,default=Path("C:/Users/abinr/AppData/Local/Temp/medtwin-eval-sources"));a=p.parse_args();main(a.output,a.site_dir)
