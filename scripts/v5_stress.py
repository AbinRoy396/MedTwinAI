"""Fixed checkpoint stress. No clinical claims, model fitting or test partition use."""
import hashlib
import json
from pathlib import Path
import time
import numpy as np
import torch
from scripts.v32_ecg import DATA, ROOT, ParallelCNN
from scripts.phase19_imaging import network,cxr_parts
from scripts.v170_stats import summary

A=Path("ai/evaluation")


def verify(path,h):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=h:
        raise ValueError("source drift")


def paired(model,x,z):
    start=time.perf_counter()
    cpu=model.eval()
    scores=cpu(x).sigmoid().flatten().numpy()
    cpu_time=time.perf_counter()-start
    gpu=model.cuda()
    gpu(x[:1].cuda())
    torch.cuda.synchronize()
    start=time.perf_counter()
    clean=gpu(x.cuda()).sigmoid().flatten().cpu().numpy()
    gpu_time=time.perf_counter()-start
    shift=gpu(z.cuda()).sigmoid().flatten().cpu().numpy()
    if not np.isfinite([scores,clean,shift]).all():
        raise ValueError("invalid scores")
    return clean,shift,dict(cpu_seconds=cpu_time,cuda_seconds=gpu_time,
                          parity_flips=int(((scores>=.5)!=(clean>=.5)).sum()),
                          max_error=float(np.max(abs(scores-clean))))


def describe(y,clean,shift,timings):
    return dict(clean=summary(y,clean,.5,draws=500),shift=summary(y,shift,.5,draws=500),
                flips=int(((clean>=.5)!=(shift>=.5)).sum()),timings=timings)


@torch.inference_mode()
def run():
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    info=json.loads((A/"v32/ecg_training.json").read_text())
    verify(DATA,info["source"])
    with np.load(DATA) as data:
        x=torch.tensor(data["x"],dtype=torch.float32)
        y,fold=data["y"],data["fold"]
    clean,shift=np.full((2,len(y)),np.nan)
    times=[]
    for row in info["folds"]:
        k=row["fold"]
        file=ROOT/f"fold{k}.pt"
        verify(file,row["sha256"])
        model=ParallelCNN()
        model.load_state_dict(torch.load(file,map_location="cpu",weights_only=True))
        mask=fold==k
        batch=x[mask]
        swapped=batch.clone()
        swapped[:,[6,7]]=batch[:,[7,6]]
        clean[mask],shift[mask],stats=paired(model,batch,swapped)
        times.append(stats)
    result=dict(ecg_channel_swap=describe(y,clean,shift,times))
    source=Path("D:/MedTwinAI-phase19/data/pneumoniamnist.npz")
    verify(source,json.loads(Path("D:/MedTwinAI-v170/cnn.json").read_text())["source"])
    row=json.loads((A/"v170/replay.json").read_text())["25"]
    path=Path(row["artifact"])
    verify(path,row["sha256"])
    model=network("cxr")
    model.load_state_dict(torch.load(path,map_location="cpu",weights_only=True))
    with np.load(source) as data:
        x,y=cxr_parts(data)[0]["val"]
    x=torch.from_numpy(x)
    clean,shift,stats=paired(model,x,x.square())
    result.update(cxr_gamma2=describe(y,clean,shift,[stats]),gpu=torch.cuda.get_device_name(),
                  peak_bytes=torch.cuda.max_memory_allocated(),torch=torch.__version__)
    with (A/"v5/stress.json").open("x") as out:
        json.dump(result,out,indent=2,allow_nan=False,default=lambda x:x.tolist())


if __name__=="__main__":
    run()
