"""Reconstruct decile operating points only. No patient scores exported."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def run():
    root=Path("ai/evaluation/v33")
    fig,axes=plt.subplots(1,3,figsize=(14,5))
    for name in ["ckd","diabetes","liver","stroke","ecg"]:
        d=json.loads((root/(name+".json")).read_text())
        m=d["reference" if name=="ecg" else "metrics"]
        bins=sorted(m["calibration"],key=lambda x:-x["bin"])
        n=np.array([b["n"] for b in bins])
        y=np.array([b["observed"] for b in bins])
        tp=np.cumsum(np.rint(n*y))
        fp=np.cumsum(n)-tp
        recall=tp/tp[-1]
        axes[0].plot(np.r_[0,fp/fp[-1]],np.r_[0,recall],"o-",ms=3,label=name.upper())
        axes[1].plot(recall,tp/(tp+fp),"o-",ms=3)
        axes[2].plot([b["predicted"] for b in bins],y,"o-",ms=3)
    for i,(ax,title,x,y) in enumerate(zip(axes,["ROC","Precision and recall","Calibration"],
                                         ["False positive rate","Recall","Mean score"],
                                         ["Sensitivity","Precision","Observed fraction"])):
        ax.set(title=title,xlabel=x,ylabel=y,xlim=(-.03,1.03),ylim=(-.03,1.03))
        ax.grid(alpha=.2)
        if i!=1:
            ax.plot([0,1],[0,1],"--",color="gray",lw=.8)
    axes[0].legend(fontsize=8,loc="lower right")
    fig.suptitle("Development only    /    Score bins of width 0.1    /    ECG uses the historical reference")
    fig.tight_layout()
    fig.savefig(root/"curves.png",dpi=130)


if __name__=="__main__":
    run()
