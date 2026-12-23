"""Recheck the locked panel and describe within-archive subgroups."""
from hashlib import sha256
import numpy as np
from scripts import v166_ecg as e
from scripts.v168_confirm_fetch import ROOT, cohort
from scripts.v168_recovery import v, OUT, save, threadpool_limits
from scripts.v169_recovery import save as publish


def run():
    lock=v.read(OUT/"ecg_lock.json")
    picked,manifest=cohort()
    _,_,digest,people,seen,_=e.waves(False)
    v.require(digest==lock["training"] and len(picked)==lock["requested"]==256,"contract")
    model=v.verified(e.ROOT/"v166_ecg.joblib",lock["weights"])["model"]
    signals,hashes=[],[]
    for row,_ in picked:
        k=row["filename_lr"]
        raw=[(ROOT/(k+ext)).read_bytes() for ext in (".hea",".dat")]
        hs=[sha256(b).hexdigest() for b in raw]
        v.require(hs==[manifest[k+ext] for ext in (".hea",".dat")],"record")
        v.require(row["patient_id"] not in people and hs[1] not in seen,"overlap")
        people.add(row["patient_id"])
        seen.add(hs[1])
        signals.append(e.pt.decode(*raw))
        hashes.extend(hs)
    x=np.stack(signals)
    y=np.array([int("NORM" not in labs) for _,labs in picked])
    out=dict(lock=lock,subjects=len(y),subject_overlap=0,waveform_overlap=0,
             digest=sha256("".join(hashes).encode()).hexdigest(),conditions={})
    prior=v.read(OUT/"confirmation.json")
    v.require(out["digest"]==prior["digest"],"panel changed")
    p=model.predict_proba(e.summary(e.clean(x)))[:,1]
    t=lock["threshold"]
    keep=np.array([e.accept(sample) for sample in x])
    full=v.score(y,p,t)
    v.require(full["decision_sha256"]==prior["conditions"]["clean"]["raw"]["decision_sha256"],"decision drift")
    out.update(reused=True,full=full)
    for field in ("site","device"):
        vals=np.array([r[field] for r,_ in picked])
        groups={}
        for j,val in enumerate(sorted(set(vals))):
            idx=vals==val
            if not val or min(np.bincount(y[idx],minlength=2))<5:
                continue
            filtered=idx&keep
            groups[str(j)]=dict(retained=int(filtered.sum()),all=v.score(y[idx],p[idx],t),
                screened=v.score(y[filtered],p[filtered],t) if len(np.unique(y[filtered]))==2 else None)
        out[field]=dict(unique=len(set(vals)),groups=groups)
    publish("ecg_replication",out)


if __name__=="__main__":
    with threadpool_limits(1):
        run()
