"""Only load trusted, byte-pinned study artifacts. No access to reference outcomes."""
import hashlib
from io import BytesIO
import numpy as np
from scripts.v25_transfer import LOCK,oriented
from scripts.v31_integrity import checked


def scorer(paths):
    import joblib
    import torch
    from scripts.phase19_imaging import network
    from scripts.v170_cnn import net
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    data={}
    for k in LOCK:
        raw=paths[k].read_bytes()
        if hashlib.sha256(raw).hexdigest()!=LOCK[k]["sha256"]:
            raise ValueError("untrusted artifact")
        data[k]=BytesIO(raw)
    a=joblib.load(data["16"])
    b=network("cxr").eval()
    b.load_state_dict(torch.load(data["25"],map_location="cpu",weights_only=True))
    c=net().eval()
    state=torch.load(data["cnn"],map_location="cpu",weights_only=True)
    c.load_state_dict(state["state"])
    if (tuple(a["model"].classes_)!=(0,1) or a["model"].n_features_in_!=784 or
            a["threshold"]!=LOCK["16"]["threshold"] or state["threshold"]!=LOCK["cnn"]["threshold"]
            or not state["sd"]>0):
        raise ValueError("preprocessing contract")

    def predict(x):
        from threadpoolctl import threadpool_limits
        if x.shape[1:]!=(28,28) or x.ndim!=3 or not np.isfinite(x).all() or x.min()<0 or x.max()>1:
            raise ValueError("input")
        with torch.inference_mode(),threadpool_limits(1):
            t=torch.as_tensor(x,dtype=torch.float32)[:,None]
            logits=[b(t),c((t-state["mean"])/state["sd"])]
            if any(z.numel()!=len(x) or not torch.isfinite(z).all() for z in logits):
                raise ValueError("logits")
            values=np.column_stack([a["model"].predict_proba(x.reshape(len(x),784))[:,1],
                                   *(z.flatten().sigmoid().numpy() for z in logits)])
            if not np.isfinite(values).all() or values.min()<0 or values.max()>1:
                raise ValueError("scores")
        return [dict(zip(("16","25","cnn"),map(float,v))) for v in values]
    return predict


def infer(root,out,entries,test,images):
    import pydicom
    paths={entries[n][1]:entries[n][0] for n in test}
    predict=scorer({k:checked(out,"artifact-"+k) for k in LOCK})
    result=[]
    for i in range(0,len(images),32):
        batch=[]
        for h in images[i:i+32]:
            raw=checked(root,paths[h]).read_bytes()
            if hashlib.sha256(raw).hexdigest()!=h:
                raise ValueError("input drift")
            batch.append(oriented(pydicom.dcmread(BytesIO(raw))))
        result.extend(predict(np.stack(batch)))
    return result


if __name__=="__main__":
    import json
    from pathlib import Path
    rows=json.loads(Path("ai/evaluation/v170/replay.json").read_text())
    predict=scorer({"16":Path(rows["16"]["artifact"]),"25":Path(rows["25"]["artifact"]),
                    "cnn":Path("D:/MedTwinAI-v170/cxr.pt")})
    x=np.random.default_rng(340).random((32,28,28),dtype=np.float32)
    batch=predict(x)
    single=[predict(v[None])[0] for v in x]
    if any(abs(a[k]-b[k])>1e-5 or (a[k]>=lock["threshold"])!=(b[k]>=lock["threshold"])
           for a,b in zip(batch,single) for k,lock in LOCK.items()):
        raise ValueError("batch parity")
    print("Three locked artifacts, 32 synthetic images, batch parity passed")
