"""Evaluate the exact CheXpert release checkpoint on locally staged official labels.

This script reads the local CheXpert validation image subset only. It never writes,
copies, or commits image data, and it does not alter or fine-tune the checkpoint.
"""
from __future__ import annotations
import argparse, hashlib, json, re
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from PIL import Image
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms
from sklearn.metrics import (accuracy_score, average_precision_score, confusion_matrix,
    brier_score_loss, f1_score, precision_score, roc_auc_score)

from ai.imaging.chest_xray.chest_xray_model import ChestXrayModel, CHEXPERT_TARGET_CLASSES
from ai.model_artifacts import MODEL_ROOT

ROOT=Path(__file__).resolve().parents[1]
ARTIFACT=MODEL_ROOT/"cxr_model_chexpert.pt"
LABELS=ROOT/"ai/data/raw/chexpert/CheXpert-v1.0 batch 1 (validate & csv)/valid.csv"
DATA_ROOT=LABELS.parent

class ValidationImages(Dataset):
    def __init__(self, rows, transform): self.rows=rows.reset_index(drop=True); self.transform=transform
    def __len__(self): return len(self.rows)
    def __getitem__(self, i):
        row=self.rows.iloc[i]
        path=DATA_ROOT/row["Path"]
        with Image.open(path) as img: x=self.transform(img.convert("RGB"))
        y=torch.as_tensor(row[CHEXPERT_TARGET_CLASSES].to_numpy(dtype=np.float32))
        return x,y

def digest_files(frame):
    h=hashlib.sha256(); h.update(LABELS.read_bytes()); total=LABELS.stat().st_size
    for rel in sorted(frame["Path"].tolist()):
        path=DATA_ROOT/rel; raw=path.read_bytes(); total+=len(raw)
        h.update(rel.encode()); h.update(b"\0"); h.update(hashlib.sha256(raw).digest())
    return h.hexdigest(),total

def main(output=ROOT/"ai/evaluation/v162_external_cxr_results.json", bootstrap=1000):
    if not LABELS.is_file(): raise FileNotFoundError(f"Missing local CheXpert validation labels: {LABELS}")
    frame=pd.read_csv(LABELS)
    frame["Path"]=frame["Path"].astype(str).str.replace("CheXpert-v1.0/", "", regex=False)
    if frame[CHEXPERT_TARGET_CLASSES].isna().any().any() or not frame[CHEXPERT_TARGET_CLASSES].isin([0,1]).all().all():
        raise ValueError("Official validation reference labels must be binary and fully present")
    missing=[str(p) for p in frame["Path"] if not (DATA_ROOT/p).is_file()]
    if missing: raise FileNotFoundError(f"{len(missing)} validation images missing")
    groups=frame["Path"].str.extract(r"(patient\d+)",expand=False)
    if groups.isna().any(): raise ValueError("Could not recover patient IDs from validation image paths")
    n_patients=int(groups.nunique())
    train_csv=DATA_ROOT/"train.csv"
    train_patients=set()
    if train_csv.is_file():
        train_paths=pd.read_csv(train_csv,usecols=["Path"])["Path"].astype(str)
        train_patients=set(train_paths.str.extract(r"(patient\d+)",expand=False).dropna())
    overlap=sorted(set(groups.unique()) & train_patients)
    if overlap: raise ValueError(f"Patient overlap with local CheXpert train.csv: {len(overlap)}")

    checkpoint=torch.load(ARTIFACT,map_location="cpu",weights_only=True)
    model=ChestXrayModel(model_path=ARTIFACT,device="cpu")
    tf=transforms.Compose([transforms.Resize((224,224)),transforms.ToTensor(),
        transforms.Normalize(mean=[0.485,0.456,0.406],std=[0.229,0.224,0.225])])
    loader=DataLoader(ValidationImages(frame,tf),batch_size=16,shuffle=False,num_workers=0)
    probs=[]; labels=[]
    model.model.eval()
    with torch.no_grad():
        for x,y in loader:
            probs.append(model.model(x).cpu().numpy()); labels.append(y.numpy())
    p=np.vstack(probs); y=np.vstack(labels).astype(int); pred=p>=float(checkpoint.get("threshold",.5))
    row_results={}; rng=np.random.default_rng(162)
    group_values=groups.to_numpy(); unique=np.unique(group_values)
    by_patient={g:np.flatnonzero(group_values==g) for g in unique}
    bootstrap_values={name:{m:[] for m in ("accuracy","sensitivity","specificity","precision","f1","roc_auc","pr_auc","brier")} for name in CHEXPERT_TARGET_CLASSES}
    for j,name in enumerate(CHEXPERT_TARGET_CLASSES):
        yt=y[:,j]; yh=pred[:,j]; score=p[:,j]
        tn,fp,fn,tp=confusion_matrix(yt,yh,labels=[0,1]).ravel().tolist()
        row_results[name]={"n_images":len(yt),"n_patients":n_patients,"positive_cases":int(yt.sum()),
            "accuracy":float(accuracy_score(yt,yh)),"sensitivity":float(tp/(tp+fn)),"specificity":float(tn/(tn+fp)),
            "precision":float(precision_score(yt,yh,zero_division=0)),"f1":float(f1_score(yt,yh,zero_division=0)),
            "roc_auc":float(roc_auc_score(yt,score)),"pr_auc":float(average_precision_score(yt,score)),
            "brier":float(brier_score_loss(yt,score)),
            "confusion_matrix":[[tn,fp],[fn,tp]],"false_positives":fp,"false_negatives":fn,
            "majority_baseline_accuracy":float(max(np.mean(yt),1-np.mean(yt)))}
    # Cluster bootstrap resamples patients, retaining all images per sampled patient.
    for _ in range(bootstrap):
        sampled=rng.choice(unique,size=len(unique),replace=True)
        ix=np.concatenate([by_patient[g] for g in sampled])
        for j,name in enumerate(CHEXPERT_TARGET_CLASSES):
            yt=y[ix,j]; score=p[ix,j]; yh=pred[ix,j]
            tn,fp,fn,tp=confusion_matrix(yt,yh,labels=[0,1]).ravel()
            vals={"accuracy":accuracy_score(yt,yh),"sensitivity":tp/(tp+fn) if tp+fn else 0,
                "specificity":tn/(tn+fp) if tn+fp else 0,"precision":precision_score(yt,yh,zero_division=0),
                "f1":f1_score(yt,yh,zero_division=0),"brier":brier_score_loss(yt,score)}
            for metric,val in vals.items(): bootstrap_values[name][metric].append(float(val))
            if np.unique(yt).size==2:
                bootstrap_values[name]["roc_auc"].append(float(roc_auc_score(yt,score)))
                bootstrap_values[name]["pr_auc"].append(float(average_precision_score(yt,score)))
    for name in CHEXPERT_TARGET_CLASSES:
        row_results[name]["ci95_patient_bootstrap"]={m:[float(v) for v in np.quantile(vals,[.025,.975])] if vals else None
            for m,vals in bootstrap_values[name].items()}
        row_results[name]["bootstrap_valid_replicates"]={m:len(vals) for m,vals in bootstrap_values[name].items()}
    aucs=[v["roc_auc"] for v in row_results.values()]
    accuracy_baseline=[v["majority_baseline_accuracy"] for v in row_results.values()]
    # Fail closed on a checkpoint that does not beat trivial discrimination and majority prediction.
    status="FAIL" if float(np.mean(aucs))<=.5 or all(v["accuracy"]<=v["majority_baseline_accuracy"] for v in row_results.values()) else "PASS"
    data_sha,total_bytes=digest_files(frame)
    macro={metric:float(np.mean([row[metric] for row in row_results.values()]))
        for metric in ("accuracy","sensitivity","specificity","precision","f1","roc_auc","pr_auc","brier")}
    result={"model_id":"release:cxr_model_chexpert.pt","artifact":"ai/models/cxr_model_chexpert.pt",
        "artifact_sha256":hashlib.sha256(ARTIFACT.read_bytes()).hexdigest(),"checkpoint_metadata":{k:v for k,v in checkpoint.items() if k!="model_state_dict"},
        "dataset":"CheXpert official validation subset with radiologist majority labels; Stanford AIMI / Stanford ML Group",
        "dataset_reference":"https://stanfordmlgroup.github.io/competitions/chexpert/",
        "dataset_manifest_sha256":data_sha,"dataset_bytes_in_manifest":total_bytes,"label_csv_sha256":hashlib.sha256(LABELS.read_bytes()).hexdigest(),
        "images":len(frame),"patients":n_patients,"train_csv_patient_overlap":len(overlap),
        "test_samples":len(frame),"positive_cases":{name:row_results[name]["positive_cases"] for name in CHEXPERT_TARGET_CLASSES},
        "threshold":float(checkpoint.get("threshold",.5)),"class_metrics":row_results,"metrics_summary":macro,
        **macro,"confusion_matrix":{name:row_results[name]["confusion_matrix"] for name in CHEXPERT_TARGET_CLASSES},
        "macro_roc_auc":float(np.mean(aucs)),"macro_majority_baseline_accuracy":float(np.mean(accuracy_baseline)),
        "evidence_route":"NEW INDEPENDENT EVALUATION","predictive_evaluation":"EVALUATED","performance_status":status,"validation":status,
        "limitations":"Only the locally staged official validation subset (234 images/200 patients) was used. The exact checkpoint metadata identifies it as a development stub; the official training/validation patient ID overlap check against local train.csv was zero. This benchmark does not establish clinical validity or generalization.",
        "reproduction_command":"python -m scripts.v162_external_cxr_eval"}
    output.parent.mkdir(parents=True,exist_ok=True); output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps(result,indent=2,allow_nan=False))

if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("--output",type=Path,default=ROOT/"ai/evaluation/v162_external_cxr_results.json"); p.add_argument("--bootstrap",type=int,default=1000); a=p.parse_args(); main(a.output,a.bootstrap)
