"""Retrospective sepsis labels only. Fixed six-hour alert suppression."""
import joblib
import numpy as np
from scripts import v163 as b
from scripts.v169_recovery import ROOT, v, save, threadpool_limits, HistGradientBoostingClassifier, LIMIT


def burden(ys,ps,t):
    hours=false=alerts=affected=events=hits=0
    leads=[]
    for y,p in zip(ys,ps,strict=True):
        hours+=len(y)
        events+=int(y.any())
        lead=None
        last=-6
        for h in np.flatnonzero(p>=t):
            if h-last<6:
                continue
            last=h
            alerts+=1
            if not y[h]:
                false+=1
            if y.any() and lead is None:
                lead=int(np.argmax(y)-h)
        hits+=int(np.any((p>=t)&(y==1)))
        affected+=int(not y.any() and np.any(p>=t))
        if lead is not None:
            leads.append(lead)
    return dict(hours=hours,patients=len(ys),events=events,positive_hour_detected=hits,
                alerted_nonevents=affected,emitted=alerts,false=false,
                false_per_patient_day=24*false/hours,
                first_alert_to_first_label_hours_median=np.median(leads) if leads else None,
                events_with_any_alert=len(leads))


def trial(i,parts):
    x,y,_=parts["train"]
    xv,yv,_=parts["validation"]
    model=HistGradientBoostingClassifier(learning_rate=.06,max_iter=85,max_leaf_nodes=9,
        class_weight="balanced",early_stopping=False,random_state=169).fit(x,y)
    pv=model.predict_proba(xv)[:,1]
    def rank(t):
        se,sp=np.mean(pv[yv==1]>=t),np.mean(pv[yv==0]<t)
        return min(se-LIMIT[i][0],sp-LIMIT[i][1]),se+sp
    t=max(np.arange(1,100)/100,key=rank)
    path=ROOT/f"sepsis{i}.joblib"
    joblib.dump(dict(model=model,threshold=t),path)
    digest=b.sha(path)
    frozen=v.verified(path,digest)
    xt,yt,groups=parts["test"]
    p=b.positive(frozen,xt)
    z=np.load(ROOT/f"{i}.npz")
    np.testing.assert_array_equal(z["truth"],yt)
    out=dict(sha256=digest,threshold=t,patient_overlap=0,exposed_test=True,
             validation=b.measure(yv,pv,t,parts["validation"][2]),test=b.measure(yt,p,t,groups))
    if i==27:
        boundaries=np.flatnonzero(np.diff(groups))+1
        ys=np.split(yt,boundaries)
        out["original"]=burden(ys,np.split(z["scores"],boundaries),v.original(i)["threshold"])
        out["candidate"]=burden(ys,np.split(p,boundaries),t)
    return out


def run():
    raw,_,_=b.cohort(b.BASE/"MedTwinAI-v15","sepsis")
    parts={}
    for label in ("train","validation","test"):
        subset=[r for r in raw if b.group(r[0])==label]
        parts[label]=(np.asarray([r[1] for r in subset],float),np.array([r[2] for r in subset]),np.arange(len(subset)))
    out={20:trial(20,parts)}
    ids=b.read(b.R/"manifests/sepsis-splits.json")
    b.require(len(set(sum(ids.values(),[])))==sum(map(len,ids.values())),"overlap")
    by={r.patient:r for r in b.sep.load_records(b.R)[0]}
    for name,keys in ids.items():
        rows=[by[k] for k in keys]
        parts[name]=(*b.sep.combine(rows),np.repeat(np.arange(len(rows)),[len(r.target) for r in rows]))
    out[27]=trial(27,parts)
    save("sepsis",out)


if __name__=="__main__":
    with threadpool_limits(1):
        run()
