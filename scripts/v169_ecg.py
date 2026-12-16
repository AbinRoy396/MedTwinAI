"""Frozen transfer stress test, not a clinical label equivalence assertion."""
from collections import Counter
from hashlib import sha256
from urllib.request import urlopen
import numpy as np
from scipy.io import loadmat
from scipy.signal import resample_poly
from scripts import v166_ecg as e
from scripts.v169_fetch import ROOT, KEYS, URL
from scripts.v169_recovery import OUT, v, save, threadpool_limits

MANIFEST="da97aaa394d1b697c11d12958ffdb9e8da37270c73f359fdd037c099748d7380"
NORMAL="426783006"
ABNORMAL={"164889003","270492004","164909002","59118001","284470004","164884008","429622005","164931005"}


def label(codes):
    if codes=={NORMAL}:
        return 0
    if codes and codes<=ABNORMAL:
        return 1
    return None


def decode(path,lines):
    dims=lines[0].split()
    v.require(dims[1:3]==["12","500"],"sampling contract")
    raw=loadmat(path)["val"]
    v.require(raw.shape==(12,int(dims[3])),"shape")
    leads=[]
    for name,line in zip(e.pt.LEADS,lines[1:13],strict=True):
        fields=line.split()
        v.require(fields[-1].upper()==name and fields[2] in ("1000.0(0)/mV","1000(0)/mV"),"lead or gain")
        leads.append(fields[-1])
    if raw.shape[1]<5000:
        return None
    return resample_poly(raw[:,:5000].astype(float)/1000,1,5,axis=1).astype("float32")


def evaluate(y,p,keep,t):
    result=dict(n=len(y),retained=int(keep.sum()),rejection=float(1-keep.mean()))
    for name,mask in (("all",np.ones(len(y),bool)),("screened",keep)):
        result[name]=v.score(y[mask],p[mask],t,"record") if len(np.unique(y[mask]))==2 else None
    return result


def run():
    lock=v.read(OUT.parent/"v168/ecg_lock.json")
    model=v.verified(e.ROOT/"v166_ecg.joblib",lock["weights"])["model"]
    train,_,digest,_,_,_=e.waves(False)
    v.require(digest==lock["training"],"training drift")
    seen={sha256(x.astype("float32").tobytes()).digest() for x in train}
    source=ROOT/"cpsc.sha"
    if not source.exists():
        with urlopen(URL.split("training/")[0]+"SHA256SUMS.txt",timeout=180) as stream:
            source.write_bytes(stream.read(4000000))
    v.require(v.sha(source)==MANIFEST,"manifest changed")
    hashes={p:h for h,p in (s.split() for s in source.read_text().splitlines())}
    xs,ys,sex,ages,ordered=[],[],[],[],[]
    excluded=Counter()
    for k in KEYS:
        files=[ROOT/"cpsc"/(k+ext) for ext in (".hea",".mat")]
        for path in files:
            h=v.sha(path)
            v.require(h==hashes["training/cpsc_2018/g1/"+path.name],"payload changed")
            ordered.append(h)
        lines=files[0].read_text().splitlines()
        meta={s.split(":")[0]:s.split(":",1)[1].strip() for s in lines if s.startswith("#") and ":" in s}
        y=label(set(meta["# Dx"].split(",")))
        if y is None:
            excluded["ambiguous_or_unmapped"]+=1
            continue
        x=decode(files[1],lines)
        if x is None:
            excluded["short"]+=1
            continue
        sig=sha256(x.tobytes()).digest()
        if sig in seen:
            excluded["duplicate"]+=1
            continue
        seen.add(sig)
        xs.append(x)
        ys.append(y)
        sex.append(meta.get("# Sex","").lower())
        ages.append(float(meta.get("# Age","NaN")))
    x=np.stack(xs)
    y=np.array(ys)
    age=np.array(ages)
    out=dict(source=URL,manifest=MANIFEST,ordered_source_digest=sha256("".join(ordered).encode()).hexdigest(),
             requested=len(KEYS),eligible=len(y),excluded=dict(excluded),patient_overlap=None,sites=None,
             devices=None,candidate=lock["weights"],threshold=lock["threshold"],conditions={},subgroups={},
             scope="CPSC diagnosis codes vs sinus rhythm only. Label equivalence unverified. No external acceptance.")
    for name,z in e.stress(x):
        keep=np.array([e.accept(sample) for sample in z])
        p=model.predict_proba(e.summary(e.clean(z)))[:,1]
        out["conditions"][name]=evaluate(y,p,keep,lock["threshold"])
        if name=="clean":
            for tag,mask in {"female":np.array(sex)=="female","male":np.array(sex)=="male",
                             "under60":age<60,"60plus":age>=60}.items():
                if min(np.bincount(y[mask],minlength=2))>=5:
                    out["subgroups"][tag]=evaluate(y[mask],p[mask],keep[mask],lock["threshold"])
    save("ecg_external",out)


if __name__=="__main__":
    with threadpool_limits(1):
        run()
