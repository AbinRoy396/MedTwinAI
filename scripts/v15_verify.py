"""Second pass: scalar logit reconstruction and rank metrics without sklearn scoring."""
from hashlib import sha256
from math import exp, isclose
import json
from pathlib import Path
import sys
import numpy as np
from scipy.stats import rankdata
from scripts.v15_data import cohort,group
from scripts.v15_fetch import outside
from ai.v15_features import NAMES


def check(value,expected):
    if isinstance(expected,list):
        assert np.allclose(value,expected,rtol=0,atol=1e-10)
    elif expected is None:
        assert value is None
    else:
        assert isclose(value,expected,rel_tol=0,abs_tol=1e-10),(value,expected)


def score(y,p,t):
    pred=(p>=t).astype(int)
    tn,fp,fn,tp=np.bincount(2*y+pred,minlength=4)
    pos=sum(y)
    neg=len(y)-pos
    ranks=rankdata(p)
    auc=(sum(ranks[y==1])-pos*(pos+1)/2)/(pos*neg)
    order=np.argsort(-p)
    end=np.r_[p[order][:-1]!=p[order][1:],True]
    hits=np.cumsum(y[order])[end]
    ap=sum(np.diff(np.r_[0,hits])*hits/(np.where(end)[0]+1))/pos
    return dict(positive=pos,negative=neg,n=len(y),matrix=[[tn,fp],[fn,tp]],
                accuracy=np.mean(pred==y),precision=tp/sum(pred) if sum(pred) else None,
                balanced_accuracy=.5*(tp/pos+tn/neg),sensitivity=tp/pos,specificity=tn/neg,
                fpr=fp/neg,fnr=fn/pos,alert_rate=pred.mean(),false_per_stay=fp/len(y),
                f1=2*tp/(pos+sum(pred)),roc_auc=auc,average_precision=ap,brier=np.mean((p-y)**2))


def verify(root,task):
    base=root/task
    report=json.loads((base/"report.json").read_text())
    raw=(base/"model.json").read_bytes()
    model=json.loads(raw)
    assert sha256(raw).hexdigest()==report["model_sha256"]==(base/"seal.txt").read_text()
    rows,counts,source=cohort(root,task)
    assert counts==report["exclusions"] and source==report["source_hash"]==model["source_hash"]
    assert model["features"]==NAMES[task]
    published=Path(__file__).resolve().parents[1]/"ai"
    registry=json.loads((published/"models/registry.json").read_text())["research_v15"][task]
    assert registry["sha256"]==report["model_sha256"]
    assert registry["test"]==report["test"]
    assert registry["report_sha256"]==sha256((base/"report.json").read_bytes()).hexdigest()
    assert (published/"v15"/(task+".json")).read_bytes().replace(b"\r\n",b"\n")==raw
    assert json.loads((published/"v15"/(task+"_report.json")).read_text())==report
    parts={s:[r for r in rows if group(r[0])==s] for s in report["splits"]}
    if task=="sepsis":
        for name,part in parts.items():
            assert all(row[0].startswith("B/" if name=="test" else "A/") for row in part)
    assert sum(len(v) for v in parts.values())==len({r[0] for r in rows})==len(rows)
    for s,part in parts.items():
        expected=report["splits"][s]
        assert len(part)==expected["n"]
        assert sha256("\n".join(sorted(r[0] for r in part)).encode()).hexdigest()==expected["assignment_sha256"]
    x=np.array([r[1] for r in parts["train"]],float)
    med=np.nanpercentile(x,50,axis=0)
    expanded=np.hstack((np.where(np.isnan(x),med,x),np.isnan(x)))
    check(med,model["median"])
    check(expanded.mean(0),model["center"])
    sd=expanded.std(0)
    check(np.where(sd==0,1,sd),model["scale"])
    def probability(values):
        v=[a if a is not None else b for a,b in zip(values,med)]+[float(a is None) for a in values]
        logit=model["intercept"]+sum((a-b)/s*w for a,b,s,w in zip(
            v,model["center"],model["scale"],model["weights"],strict=True))
        return 1/(1+exp(-logit))
    def compare(y,p,r):
        for key,value in score(y,p,r["threshold"]).items():
            check(value,r[key])
    t=model["threshold"]
    for s in ("train","validation"):
        labels=np.array([r[2] for r in parts[s]])
        probs=np.array([probability(r[1]) for r in parts[s]])
        compare(labels,probs,model[s])
    grid=np.arange(1,101)/200
    check(float(max(grid,key=lambda a:score(labels,probs,a)["balanced_accuracy"])),t)
    check(model["C"],float(min(model["validation_losses"],key=model["validation_losses"].get)))
    saved=json.loads((base/"predictions.json").read_text())
    for (key,label,pred),row in zip(saved,parts["test"],strict=True):
        assert key==row[0] and label==row[2]
        check(probability(row[1]),pred)
    y=np.array([r[1] for r in saved])
    p=np.array([r[2] for r in saved])
    check(report["test"]["threshold"],t)
    compare(y,p,report["test"])
    compare(y,np.full(len(y),model["prevalence"]),report["majority"])
    for r in report["operating_points"]:
        compare(y,p,r)
    x_test=np.array([r[1] for r in parts["test"]],float)
    masks={"age_under_60":x_test[:,0]<60,"age_60_plus":x_test[:,0]>=60}
    if task=="stroke":
        masks.update(sex_1=x_test[:,1]==1,sex_2=x_test[:,1]==2,
                     hypertension=x_test[:,3]==1,no_hypertension=x_test[:,3]==0)
    for name,mask in masks.items():
        if min(sum(y[mask]),sum(1-y[mask]))>=10:
            compare(y[mask],p[mask],report["groups"][name])
    bins=np.digitize(p,[.01,.025,.05,.1,.2])
    check([[k,(bins==k).sum(),p[bins==k].mean(),y[bins==k].mean()] for k in np.unique(bins)],
          [[int(np.digitize(r[0],[.01,.025,.05,.1,.2])),*r[1:]] for r in report["calibration"]])
    if task=="sepsis":
        compare(y,np.array([probability(r[4]) for r in parts["test"]]),report["last_three_hours"])
        leads=[row[3] for row,pred in zip(parts["test"],p) if row[2] and pred>=t]
        assert {str(i):leads.count(i) for i in range(7,19)}==report["proxy_lead_hours"]
        if leads:
            check(np.median(leads),report["median_lead"])
    rng=np.random.default_rng(1515)
    trials=[]
    for _ in range(1000):
        i=rng.integers(len(y),size=len(y))
        if len(set(y[i]))==2:
            trials.append(score(y[i],p[i],t))
    for key,bounds in report["intervals"].items():
        check(np.percentile([s[key] for s in trials],[2.5,97.5]),bounds)
    print(task,"verified",len(saved),"held-out predictions and",len(trials),"resamples")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Verification requires assertions")
    for task in NAMES:
        verify(outside(sys.argv[1]),task)
