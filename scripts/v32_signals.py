"""Development signal stress and temporal policy analysis, no model promotion."""
from pathlib import Path
import hashlib
import json
import numpy as np
from scripts.v32_stats import report, contrast
from scripts.v31_temporal import alerts
from threadpoolctl import threadpool_limits

OUT=Path("ai/evaluation/v32")
CACHE=Path("D:/MedTwinAI-v170")


def save(name,data):
    with (OUT/(name+".json")).open("x") as f:
        json.dump(data,f,indent=2,allow_nan=False,default=lambda a:a.tolist())


def ecg():
    base=Path("D:/MedTwinAI-v25")
    source=base/"signals.npz"
    if hashlib.sha256(source.read_bytes()).hexdigest()!=json.loads((OUT/"ecg_training.json").read_text())["source"]:
        raise ValueError("ECG alignment")
    with np.load(source) as z:
        y,keep=z["y"],z["keep"]
    pred=np.load("D:/MedTwinAI-v32/development/ecg/scores.npy")
    ref=np.load(base/"plain.npy")
    r={name:report(y,v) for name,v in zip(["clean","missing_avr","wander","clipped"],pred,strict=True)}
    r["paired_plain"]=contrast(y,ref,pred[0],np.arange(len(y)))
    r["quality"]=report(y[keep],pred[0,keep])
    r["quality"].update(coverage=float(keep.mean()),abstention=float(1-keep.mean()))
    save("ecg",r)


def image():
    import torch
    from scripts.phase19_imaging import network,cxr_parts
    source=Path("D:/MedTwinAI-phase19/data/pneumoniamnist.npz")
    row=json.loads(Path("ai/evaluation/v170/replay.json").read_text())["25"]
    path=Path(row["artifact"])
    if (hashlib.sha256(source.read_bytes()).hexdigest()!=json.loads((CACHE/"cnn.json").read_text())["source"]
        or hashlib.sha256(path.read_bytes()).hexdigest()!=row["sha256"]):
        raise ValueError("artifact")
    torch.set_num_threads(2)
    m=network("cxr")
    m.load_state_dict(torch.load(path,map_location="cpu",weights_only=True))
    m.eval()
    with np.load(source) as d:
        (x,y)=cxr_parts(d)[0]["val"]
    x=torch.from_numpy(x)
    up=torch.nn.functional.interpolate
    low=up(up(x,size=14,mode="area"),size=28,mode="bilinear",align_corners=False)
    edge=torch.ones_like(x)
    edge[:,:,2:-2,2:-2]=0
    scores={}
    with torch.no_grad():
        for name,test in [("clean",x),("low_contrast",.5+.6*(x-.5)),("low_resolution",low),("rim",x*(1-edge))]:
            scores[name]=m(test).sigmoid().flatten().numpy()
    result={k:report(y,v) for k,v in scores.items()}
    features=m[:5](x.requires_grad_())
    logits=m[5:](features)
    gradient,=torch.autograd.grad(logits.sum(),features)
    cam=torch.relu((features*gradient.mean((2,3),keepdim=True)).sum(1,keepdim=True))
    heat=up(cam,size=28,mode="bilinear",align_corners=False)
    mass=heat.sum((1,2,3))
    ok=mass>0
    result["gradcam"]=dict(defined=int(ok.sum()),rim_fraction=float(edge.mean()),
        mean_rim_mass=float(((heat*edge).sum((1,2,3))[ok]/mass[ok]).mean().detach()) if ok.any() else None)
    save("image",result)


def sepsis():
    with np.load(CACHE/"gru.npz") as d:
        y,p,lens=d["val_truth"].ravel(),d["val_scores"].ravel(),d["val_lengths"]
    if sum(lens)!=len(y) or len(y)!=len(p) or min(lens)<1:
        raise ValueError("sequence length")
    filtered=p.copy()
    rows=[]
    start=0
    for n in lens:
        s=slice(start,start+n)
        for j in range(start+1,start+n):
            filtered[j]=.5*p[j]+.5*filtered[j-1]
        a,t=alerts(p[s],y[s])
        b,u=alerts(filtered[s],y[s])
        rows.append([n,a,b,t is not None,u is not None,np.nan if t is None or u is None else u-t])
        start+=n
    r=np.array(rows)
    ix=np.repeat(np.arange(len(lens)),lens)
    changes=r[np.random.default_rng(320).integers(len(r),size=(5000,len(r)))].sum(1)
    dist=(changes[:,2]-changes[:,1])*24/changes[:,0]
    save("sepsis",dict(stays=len(r),positive=sum(int(y[ix==k].any()) for k in range(len(r))),
        alarms=r[:,1:3].sum(0).tolist(),false_per_day=(r[:,1:3].sum(0)*24/len(y)).tolist(),
        detected=r[:,3:5].sum(0).tolist(),earlier=int((r[:,5]<0).sum()),later=int((r[:,5]>0).sum()),
        unchanged=int((r[:,5]==0).sum()),delta_ci=np.quantile(dist,[.025,.975]).tolist(),
        single_hour=report(y,p,ix,.094),ema=report(y,filtered,ix,.094)))


if __name__=="__main__":
    with threadpool_limits(1):
        for task in [ecg,image,sepsis]:
            if not (OUT/(task.__name__+".json")).exists():
                task()
