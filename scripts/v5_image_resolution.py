"""Fixed spatial perturbation on the exposed pinned pediatric research CNN."""
import argparse
import json
from pathlib import Path
from time import perf_counter
import numpy as np
import torch
from torch.nn import functional as F
from scripts.v5_attribution import images,verify,CXR_HASH
from scripts.phase19_imaging import network
from scripts.v170_stats import summary


def perturb(x):
    yield "clean",x
    for size in (14,21):
        yield f"resize_{size}",F.interpolate(F.interpolate(x,size=(size,size),mode="bilinear",align_corners=False),
                                            size=(28,28),mode="bilinear",align_corners=False)
    yield "shift_left",F.pad(x[:,:,:,1:],(0,1,0,0),mode="replicate")
    yield "shift_right",F.pad(x[:,:,:,:-1],(1,0,0,0),mode="replicate")


@torch.inference_mode()
def run(archive,checkpoint):
    row=json.loads(Path("ai/evaluation/v170/replay.json").read_text())["25"]
    verify(archive,CXR_HASH)
    verify(checkpoint,row["sha256"])
    x,y=images(archive)
    if len(y)!=393:
        raise ValueError("development split drift")
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    model=network("cxr").eval()
    model.load_state_dict(torch.load(checkpoint,map_location="cpu",weights_only=True))
    cpu=torch.cat([model(z).sigmoid().flatten() for z in x.split(64)]).numpy()
    device="cuda" if torch.cuda.is_available() else "cpu"
    model.to(device)
    values={}
    for name,shift in perturb(x):
        if device=="cuda":
            torch.cuda.synchronize()
        start=perf_counter()
        p=torch.cat([model(z.to(device)).sigmoid().flatten().cpu() for z in shift.split(64)]).numpy()
        values[name]=dict(metrics=summary(y,p,.5,draws=500),seconds=perf_counter()-start,
                          flips=int(np.sum((p>=.5)!=(cpu>=.5))))
    return dict(n=len(y),device=device,independent=False,clinical=False,sha256=row["sha256"],
                cpu_parity_flips=values["clean"]["flips"],
                peak_gpu_bytes=torch.cuda.max_memory_allocated() if device=="cuda" else None,
                results=values)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--archive",type=Path,default=Path("D:/MedTwinAI-phase19/data/pneumoniamnist.npz"))
    parser.add_argument("--checkpoint",type=Path,default=Path(json.loads(Path("ai/evaluation/v170/replay.json").read_text())["25"]["artifact"]))
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    result=run(args.archive,args.checkpoint)
    with args.out.open("x",encoding="utf8") as out:
        json.dump(result,out,indent=2,allow_nan=False,default=lambda x:x.tolist())
        out.write("\n")
