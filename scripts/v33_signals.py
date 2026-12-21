"""Exposed validation splits only. Preserve coverage denominators."""
import hashlib
import json
import time
from pathlib import Path
import numpy as np
from threadpoolctl import threadpool_limits
from scripts.v32_signals import CACHE, alerts
from scripts.v33_rebuild import save, OLD
from scripts.v32_stats import report, contrast


def ecg():
    start=time.monotonic()
    base=Path("D:/MedTwinAI-v25")
    source=base/"signals.npz"
    if hashlib.sha256(source.read_bytes()).hexdigest()!=json.loads((OLD/"ecg_training.json").read_text())["source"]:
        raise ValueError("alignment")
    with np.load(source) as z:
        y,ok=z["y"],z["keep"].astype(bool)
    p=np.load(base/"plain.npy")
    if p.shape!=y.shape or not np.all(np.isfinite(p)) or ((p>=.5)&(y==0)).sum()+((p<.5)&(y==1)).sum()==0:
        raise ValueError("reference")
    base_metrics=report(y,p)
    if base_metrics["fn"]!=106:
        raise ValueError("unexpected reference")
    mask=ok & ((p<.35)|(p>.65))
    selected=report(y[mask],p[mask])
    selected.update(coverage=float(mask.mean()),abstention=float(1-mask.mean()))
    save("ecg",dict(reference=base_metrics,selected=selected,withheld_positive=int(y[~mask].sum()),
                    withheld=int((~mask).sum()),seconds=time.monotonic()-start,
                    score_sha256=hashlib.sha256((base/"plain.npy").read_bytes()).hexdigest()))


def sepsis():
    start=time.monotonic()
    with np.load(CACHE/"gru.npz") as d:
        y,p,lens=d["val_truth"].ravel(),d["val_scores"].ravel(),d["val_lengths"]
    if len(y)!=sum(lens) or p.shape!=y.shape or min(lens)<1 or not np.isfinite(p).all():
        raise ValueError("sequence")
    rows=[]
    i=0
    for n in lens:
        q=p[i:i+n]
        truth=y[i:i+n]
        a,t=alerts(q,truth)
        b,u=alerts(np.minimum(q,np.r_[0,q[:-1]]),truth)
        rows.append([n,a,b,t is not None,u is not None,t is not None and u is not None and u>t,
                     t is not None and u is None,t is None and u is not None])
        i+=n
    r=np.asarray(rows,dtype=float)
    boot=r[np.random.default_rng(330).integers(len(r),size=(5000,len(r)))].sum(1)
    delta=(boot[:,2]-boot[:,1])*24/boot[:,0]
    save("sepsis",dict(stays=len(r),hours=len(y),false_alerts=r[:,1:3].sum(0),
                       detected=r[:,3:5].sum(0),later_lost_gained=r[:,5:].sum(0),
                       delta_per_day_ci=np.quantile(delta,[.025,.975]),seconds=time.monotonic()-start))


def image():
    import torch
    from scripts.phase19_imaging import network,cxr_parts
    start=time.monotonic()
    source=Path("D:/MedTwinAI-phase19/data/pneumoniamnist.npz")
    row=json.loads(Path("ai/evaluation/v170/replay.json").read_text())["25"]
    path=Path(row["artifact"])
    if (hashlib.sha256(source.read_bytes()).hexdigest()!=json.loads((CACHE/"cnn.json").read_text())["source"]
            or hashlib.sha256(path.read_bytes()).hexdigest()!=row["sha256"]):
        raise ValueError("artifact")
    m=network("cxr")
    m.load_state_dict(torch.load(path,map_location="cpu",weights_only=True))
    m.eval()
    with np.load(source) as d:
        x,y=cxr_parts(d)[0]["val"]
    x=torch.from_numpy(x)
    result={}
    for name,q in [("clean",x),("contrast",.5+.6*(x-.5))]:
        lo,hi=torch.quantile(q.flatten(1),torch.tensor([.02,.98]),dim=1)[:,:,None,None,None]
        restored=((q-lo)/(hi-lo).clamp_min(.01)).clamp(0,1)
        with torch.no_grad():
            before,after=[m(z).sigmoid().flatten().numpy() for z in (q,restored)]
        result[name]=dict(before=report(y,before),after=report(y,after),
                          paired=contrast(y,before,after,np.arange(len(y))))
    save("image",dict(**result,seconds=time.monotonic()-start))


if __name__=="__main__":
    with threadpool_limits(1):
        for fn in [ecg,sepsis,image]:
            if not (OLD.parent/"v33"/(fn.__name__+".json")).exists():
                fn()
