"""One locked confirmation cohort. Abort on missing, repeated or changed records."""
from hashlib import sha256
import numpy as np
from scripts import v166_ecg as e
from scripts.v168_confirm_fetch import ROOT, cohort
from scripts.v168_recovery import v, OUT, save, threadpool_limits
from scripts.v167_policy import assess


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
    for name,z in e.stress(x):
        allowed=np.array([e.accept(a) for a in z])
        p=model.predict_proba(e.summary(e.clean(z)))[:,1]
        t=lock["threshold"]
        out["conditions"][name]=dict(retained=int(allowed.sum()),raw=v.score(y,p,t),
             screened=v.score(y[allowed],p[allowed],t) if len(np.unique(y[allowed]))==2 else None)
    clean=out["conditions"]["clean"]
    out["failures"]=assess(26,clean["raw"])+assess(26,clean["screened"])
    save("confirmation",out)


if __name__=="__main__":
    with threadpool_limits(1):
        run()
