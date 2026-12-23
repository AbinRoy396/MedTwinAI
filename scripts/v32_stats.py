"""Offline binary evaluation. Conditional intervals, never a promotion decision."""
import numpy as np
from scipy.stats import binomtest
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss, matthews_corrcoef, roc_auc_score, roc_curve
from scripts.v170_stats import summary


def validate(y,p):
    y,p=np.asarray(y),np.asarray(p)
    if (y.ndim!=1 or y.shape!=p.shape or set(y)!={0,1} or p.dtype.kind not in "iuf"
            or not np.all((0<=p)&(p<=1))):
        raise ValueError("invalid reference or score")
    return y.astype(int),p.astype(float)


def threshold(y,p):
    y,p=validate(y,p)
    f,t,h=roc_curve(y,p,drop_intermediate=False)
    eligible=np.flatnonzero((f<=.25)&np.isfinite(h)&(h<=1))
    if not len(eligible):
        raise ValueError("no finite feasible threshold")
    return float(h[eligible[np.argmax(t[eligible])]])


def report(y,p,g=None,cut=.5):
    y,p=validate(y,p)
    varied=np.ndim(cut)>0
    cuts=np.asarray(cut)
    if (varied and cuts.shape!=y.shape) or not np.all((cuts>=0)&(cuts<=1)):
        raise ValueError("cutoff")
    dec=(p>=cut).astype(int)
    r=summary(y,dec if varied else p,.5 if varied else cut,g,draws=500)
    if varied:
        for k in ("auroc","auprc","ece_10_bins","brier","calibration"):
            r.pop(k,None)
            r["ci95"].pop(k,None)
        r["threshold"]="fold specific"
    else:
        z=np.log(np.clip(p,1e-7,1-1e-7)/np.clip(1-p,1e-7,1-1e-7))
        lr=LogisticRegression(C=1e6,max_iter=1000).fit(z[:,None],y)
        r.update(log_loss=log_loss(y,p),calibration_slope=float(lr.coef_[0,0]) if np.ptp(z) else None,
                 calibration_intercept=float(lr.intercept_[0]) if np.ptp(z) else None)
    tn,fp,fn,tp=r["confusion_tn_fp_fn_tp"]
    r.update(mcc=float(matthews_corrcoef(y,dec)),npv=tn/(tn+fn) if tn+fn else None,
             ppv=r["precision"],recall=r["sensitivity"],fpr=1-r["specificity"],fnr=1-r["sensitivity"],
             coverage=1.,abstention=0.,false_alarms_per_1000=1000*fp/len(y))
    return r


def contrast(y,ref,test,groups):
    y,ref=validate(y,ref)
    validate(y,test)
    x=(ref>=.5)==y
    z=(test>=.5)==y
    gains=int((~x&z).sum())
    losses=int((x&~z).sum())
    rng=np.random.default_rng(321)
    _,idx=np.unique(groups,return_inverse=True)
    n=idx.max()+1
    changes=[]
    for _ in range(500):
        w=np.bincount(rng.integers(n,size=n),minlength=n)[idx]
        if len(np.unique(y[w>0]))==2:
            changes.append(roc_auc_score(y,test,sample_weight=w)-roc_auc_score(y,ref,sample_weight=w))
    return dict(gains=gains,losses=losses,exact_p=binomtest(gains,gains+losses).pvalue if gains+losses else 1.,
                delta_auc=float(roc_auc_score(y,test)-roc_auc_score(y,ref)),
                paired_ci=np.quantile(changes,[.025,.975]).tolist(),
                repeated_groups=bool(n<len(y)))
