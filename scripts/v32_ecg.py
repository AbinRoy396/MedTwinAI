"""Binary PTB-XL development only. Private arrays remain on the artifact host."""
import hashlib
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import torch
from torch import nn

ROOT = Path("D:/MedTwinAI-v32/development/ecg")
DATA = Path("D:/MedTwinAI-v25/signals.npz")


class ParallelCNN(nn.Module):
    def __init__(self):
        super().__init__()
        self.paths = nn.ModuleList([
            nn.Sequential(nn.Conv1d(12,16,k,3,k//2),nn.BatchNorm1d(16),nn.GELU())
            for k in (7,25)
        ])
        self.head = nn.Sequential(
            nn.MaxPool1d(3), nn.Conv1d(32,48,9,padding=4), nn.BatchNorm1d(48),
            nn.GELU(), nn.MaxPool1d(2), nn.Conv1d(48,48,7,padding=3),
            nn.BatchNorm1d(48), nn.GELU(), nn.AdaptiveAvgPool1d(1),
            nn.Flatten(), nn.Dropout(.15), nn.Linear(48,1))

    def forward(self,x):
        return self.head(torch.cat([m(x) for m in self.paths],dim=1)).flatten()


def train():
    ROOT.mkdir(parents=True,exist_ok=False)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic=True
    torch.backends.cudnn.allow_tf32=False
    torch.backends.cuda.matmul.allow_tf32=False
    torch.use_deterministic_algorithms(True)
    with np.load(DATA) as z:
        x=torch.tensor(z["x"],dtype=torch.float32,device=device)
        y=torch.tensor(z["y"],dtype=torch.float32,device=device)
        fold=z["fold"]
    if x.shape!=(1447,12,1000) or not torch.isfinite(x).all() or set(fold)!=set(range(5)):
        raise ValueError("invalid cache")
    pred=np.full((4,len(x)),np.nan)
    info=dict(source=hashlib.sha256(DATA.read_bytes()).hexdigest(),torch=torch.__version__,
              device=torch.cuda.get_device_name() if device=="cuda" else device,folds=[])
    for k in range(5):
        torch.manual_seed(320+k)
        model=ParallelCNN().to(device)
        opt=torch.optim.AdamW(model.parameters(),lr=.002,weight_decay=.01)
        a=torch.tensor(np.flatnonzero(fold!=k),device=device)
        b=np.flatnonzero(fold==k)
        losses=[]
        start=perf_counter()
        for epoch in range(8):
            total=0
            for idx in a[torch.randperm(len(a),device=device)].split(64):
                inp=nn.functional.dropout1d(x[idx],p=.08,training=True)
                loss=nn.functional.binary_cross_entropy_with_logits(model(inp),y[idx])
                opt.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
                opt.step()
                total+=loss.item()*len(idx)
            losses.append(total/len(a))
        elapsed=perf_counter()-start
        file=ROOT/f"fold{k}.pt"
        torch.save(model.state_dict(),file)
        model.eval()
        batch=x[b]
        missing=batch.clone()
        missing[:,3]=0
        time=torch.arange(1000,device=device)/100
        with torch.no_grad():
            for j,test in enumerate([batch,missing,batch+.3*torch.sin(2*torch.pi*.3*time),batch.clamp(-1,1)]):
                pred[j,b]=model(test).sigmoid().cpu().numpy()
            restored=ParallelCNN()
            restored.load_state_dict(torch.load(file,map_location="cpu",weights_only=True))
            restored.eval()
            cpu=restored(batch.cpu()).sigmoid().numpy()
            start=perf_counter()
            for _ in range(10):
                model(batch).sigmoid().cpu()
            latency=(perf_counter()-start)/10
        info["folds"].append(dict(fold=k,loss=losses,train_seconds=elapsed,
            n=len(b),batch_seconds=latency,bytes=file.stat().st_size,
            sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
            max_cpu_delta=float(abs(cpu-pred[0,b]).max()),
            flips=int(((cpu>=.5)!=(pred[0,b]>=.5)).sum())))
        print(k,flush=True)
    if not np.isfinite(pred).all():
        raise ValueError("invalid predictions")
    np.save(ROOT/"scores.npy",pred)
    info["peak_cuda_bytes"]=torch.cuda.max_memory_allocated() if device=="cuda" else None
    Path("ai/evaluation/v32/ecg_training.json").write_text(json.dumps(info,indent=2)+"\n")


if __name__=="__main__":
    train()
