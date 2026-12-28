"""Fine-tune a separate research CNN on the pinned public development training set."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import torch
from scripts.v5_attribution import images,verify,CXR_HASH
from scripts.v5_image_resolution import perturb
from scripts.phase19_imaging import network
from scripts.v170_stats import summary
from scripts.v167_policy import assess


@torch.inference_mode()
def evaluate(model,x,y,device):
    result={}
    clean=None
    for name,rows in perturb(x):
        p=torch.cat([model(z.to(device)).sigmoid().flatten().cpu() for z in rows.split(64)]).numpy()
        if clean is None:
            clean=p
        result[name]=dict(metrics=summary(y,p,.5,draws=500),flips=int(np.sum((p>=.5)!=(clean>=.5))))
    return result


def run(archive,checkpoint,artifact,output):
    if artifact.exists() or output.exists() or artifact.resolve().is_relative_to(Path.cwd().resolve()):
        raise ValueError("Separate fresh candidate and receipt required")
    row=json.loads(Path("ai/evaluation/v170/replay.json").read_text())["25"]
    verify(archive,CXR_HASH)
    verify(checkpoint,row["sha256"])
    torch.manual_seed(1110)
    np_rng=np.random.default_rng(1110)
    torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    torch.set_num_threads(2)
    device="cuda" if torch.cuda.is_available() else "cpu"
    with np.load(archive,allow_pickle=False) as src:
        x=torch.tensor(src["train_images"][:,None],dtype=torch.float32)/255
        y=torch.tensor(src["train_labels"].ravel(),dtype=torch.float32)
    if not set(y.tolist())=={0.,1.}:
        raise ValueError("binary source labels")
    model=network("cxr").to(device)
    model.load_state_dict(torch.load(checkpoint,map_location="cpu",weights_only=True))
    optimizer=torch.optim.AdamW(model.parameters(),lr=.0001,weight_decay=.001)
    losses=[]
    start=perf_counter()
    for epoch in range(2):
        model.train()
        running=[]
        for ix in np.array_split(np_rng.permutation(len(y)),(len(y)+63)//64):
            batch=x[ix].to(device)
            chosen=int(np_rng.integers(0,5))
            variant=list(perturb(batch))[chosen][1]
            optimizer.zero_grad(set_to_none=True)
            p=model(variant).flatten()
            loss=torch.nn.functional.binary_cross_entropy_with_logits(p,y[ix].to(device))
            if not torch.isfinite(loss):
                raise ValueError("nonfinite training loss")
            loss.backward()
            optimizer.step()
            running.append(float(loss.detach())*len(ix))
        losses.append(sum(running)/len(y))
    if device=="cuda":
        torch.cuda.synchronize()
    seconds=perf_counter()-start
    model.eval()
    tx,ty=images(archive)
    ref=network("cxr").to(device).eval()
    ref.load_state_dict(torch.load(checkpoint,map_location="cpu",weights_only=True))
    baseline=evaluate(ref,tx,ty,device)
    candidate=evaluate(model,tx,ty,device)
    clean=candidate["clean"]["metrics"]
    original=baseline["clean"]["metrics"]
    screens=assess(25,clean)
    advance=(not screens and clean["sensitivity"]>=original["sensitivity"] and
             clean["specificity"]>=original["specificity"] and clean["brier"]<=original["brier"] and
             all(candidate[k]["flips"]<baseline[k]["flips"] for k in baseline if k!="clean"))
    raw=BytesIO()
    torch.save(model.cpu().state_dict(),raw)
    payload=raw.getvalue()
    artifact.parent.mkdir(parents=True,exist_ok=True)
    with artifact.open("xb") as out:
        out.write(payload)
    receipt=dict(source=CXR_HASH,original_sha256=row["sha256"],candidate_sha256=sha256(payload).hexdigest(),
                 bytes=len(payload),device=device,training_n=len(y),evaluation_n=len(ty),training_seconds=seconds,
                 loss=losses,peak_gpu_bytes=torch.cuda.max_memory_allocated() if device=="cuda" else None,
                 screens=screens,advance=bool(advance),promoted=False,independent=False,clinical=False,
                 baseline=baseline,candidate=candidate)
    with output.open("x",encoding="utf8") as out:
        json.dump(receipt,out,indent=2,allow_nan=False,default=lambda x:x.tolist())
        out.write("\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--archive",type=Path,default=Path("D:/MedTwinAI-phase19/data/pneumoniamnist.npz"))
    parser.add_argument("--checkpoint",type=Path,default=Path(json.loads(Path("ai/evaluation/v170/replay.json").read_text())["25"]["artifact"]))
    parser.add_argument("--artifact",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    run(args.archive,args.checkpoint,args.artifact,args.out)
