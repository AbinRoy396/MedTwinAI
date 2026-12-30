"""Threshold stress experiments on designated validation partitions only."""
import numpy as np
import torch
from scripts import v163 as b
from scripts.v168_recovery import v, save, threadpool_limits
from scripts.v167_policy import LIMIT


def probe(i,y,p,g=None):
    y=np.asarray(y)
    def margin(t):
        return min(np.mean(p[y==1]>=t)-LIMIT[i][0],np.mean(p[y==0]<t)-LIMIT[i][1])
    t=max(np.arange(1,1000)/1000,key=margin)
    return dict(sha256=v.ROWS[str(i)]["sha256"],development=b.measure(y,p,t,g),
                margin=margin(t),independent=False)


def run():
    result={}
    f,c,_,g=b.load_task("diabetes_529",b.BASE/"MedTwinAI-phase21/data")
    train,val,test=b.split_task("diabetes_529",f,c,g)
    obj=v.original(23)
    x=f.iloc[val][c]
    result[23]=probe(23,f.target.iloc[val],b.positive(obj,x.isna().astype(float) if obj["missingness_only"] else x))
    parts,_=b.cxr_parts(np.load(b.D/"pneumoniamnist.npz"))
    x,y=parts["val"]
    net=b.network("cxr")
    row=v.ROWS["25"]
    b.require(b.sha(row["artifact"])==row["sha256"],"checkpoint")
    net.load_state_dict(torch.load(row["artifact"],map_location="cpu",weights_only=True))
    net.eval()
    result[25]=probe(25,y,net(torch.tensor(x)).sigmoid().numpy().ravel())
    rows,_,digest=b.cohort(b.BASE/"MedTwinAI-v15","sepsis")
    obj=b.read(v.ROWS["20"]["artifact"])
    b.require(obj["source_hash"]==digest,"source")
    rows=[r for r in rows if b.group(r[0])=="validation"]
    x=np.array([r[1] for r in rows],float)
    z=np.c_[np.where(np.isnan(x),obj["median"],x),np.isnan(x)]
    p=1/(1+np.exp(-((z-obj["center"])/obj["scale"] @ obj["weights"]+obj["intercept"])))
    result[20]=probe(20,[r[2] for r in rows],p,np.arange(len(rows)))
    ids=b.read(b.R/"manifests/sepsis-splits.json")
    by={r.patient:r for r in b.sep.load_records(b.R)[0]}
    val=[by[k] for k in ids["validation"]]
    x,y=b.sep.combine(val)
    result[27]=probe(27,y,b.positive(v.original(27),x),
                     np.repeat(np.arange(len(val)),[len(r.target) for r in val]))
    save("development_thresholds",result)


if __name__=="__main__":
    with torch.inference_mode(),threadpool_limits(1):
        run()
