"""Only aggregate plots and paired statistics leave the private development workspace."""
from pathlib import Path
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import roc_curve,precision_recall_curve

OUT=Path("ai/evaluation/v32")
PRIVATE=Path("D:/MedTwinAI-v32/development")
TASKS=["ckd","diabetes","heart","liver","stroke","ecg"]


def plots():
    fig,axes=plt.subplots(2,2,figsize=(12,9),layout="constrained")
    roc,pr,cal,learn=axes.ravel()
    raw={}
    for key,color in zip(TASKS,["#137569","#bc5329","#633fba","#37669d","#9e2256","#887117"]):
        d=json.loads((OUT/(key+".json")).read_text())
        raw[key]=d.get("paired",d.get("paired_plain"))["exact_p"]
        if key=="ecg":
            with np.load("D:/MedTwinAI-v25/signals.npz") as f:
                y=f["y"]
            p=np.load(PRIVATE/"ecg/scores.npy")[0]
            m=d["clean"]
        else:
            with np.load(PRIVATE/key/"scores.npz") as f:
                y,p=f["y"],f["scores"][4]
            m=d["results"]["calibrated"]
        if not np.isclose(np.mean((p-y)**2),m["brier"],rtol=1e-6):
            raise ValueError("score drift")
        fpr,tpr,_=roc_curve(y,p)
        precision,recall,_=precision_recall_curve(y,p)
        roc.plot(fpr,tpr,color=color,label=key.upper())
        pr.plot(recall,precision,color=color)
        cal.plot([v["predicted"] for v in m["calibration"]],
                 [v["observed"] for v in m["calibration"]],".-",color=color)
    roc.legend(loc="lower right",fontsize=8)
    for ax in [roc,cal]:
        ax.plot([0,1],[0,1],"--",color=".65",zorder=-1)
    for fold in json.loads((OUT/"ecg_training.json").read_text())["folds"]:
        learn.plot(range(1,9),fold["loss"],label=str(fold["fold"]+1))
    for ax,x,y,title in [(roc,"False positive rate","Sensitivity","ROC"),
                         (pr,"Recall","Precision","Precision and recall"),
                         (cal,"Mean prediction","Observed fraction","Calibration by occupied bin"),
                         (learn,"Epoch","Training loss","ECG learning curves by fold")]:
        ax.set(xlabel=x,ylabel=y)
        ax.set_title(title,loc="left")
        ax.grid(alpha=.15)
    learn.legend(ncol=5,fontsize=8)
    fig.suptitle("Development folds only     /     Calibrated tabular ensembles and clean multiscale ECG",fontsize=15)
    fig.savefig(OUT/"curves.png",dpi=140)
    adj={}
    last=0.
    for i,key in enumerate(sorted(raw,key=raw.get)):
        last=max(last,min(1.,raw[key]*(len(raw)-i)))
        adj[key]=dict(raw=raw[key],holm=last)
    (OUT/"holm.json").write_text(json.dumps(adj,indent=2)+"\n")


if __name__=="__main__":
    plots()
