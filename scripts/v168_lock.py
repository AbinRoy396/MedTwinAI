"""Lock one development-only threshold before opening the confirmation panel."""
import numpy as np
import joblib
from sklearn.base import clone
from sklearn.model_selection import StratifiedKFold
from scripts import v166_ecg as e
from scripts.v168_recovery import ROOT, OUT, save, v, threadpool_limits
from scripts.v167_policy import LIMIT


def run():
    x,y,h,*_ = e.waves(False)
    r=v.read(OUT.parent/"v166/ecg_robustness.json")
    v.require(h==r["training"],"training changed")
    model=v.verified(e.ROOT/"v166_ecg.joblib",r["model"])["model"]
    a=e.summary(e.clean(x))
    noise=e.summary(e.clean(x+np.random.default_rng(166).normal(0,.03,x.shape)))
    p=np.empty(len(y))
    for train,test in StratifiedKFold(5,shuffle=True,random_state=168).split(a,y):
        fit=clone(model).fit(np.vstack([a[train],noise[train]]),np.tile(y[train],2))
        p[test]=fit.predict_proba(a[test])[:,1]
    def rank(t):
        se,sp=np.mean(p[y==1]>=t),np.mean(p[y==0]<t)
        return min(se-LIMIT[26][0],sp-LIMIT[26][1]),se+sp
    t=max(np.arange(1,100)/100,key=rank)
    save("ecg_lock",dict(training=h,weights=r["model"],threshold=t,
         development=v.score(y,p,t),requested=256,seed=16801,
         task="binary abnormal vs NORM",gate=LIMIT[26],parent=26))


if __name__=="__main__":
    with threadpool_limits(1):
        run()
