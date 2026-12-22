"""Synthetic saliency stability under noise and weight randomization."""
import hashlib
import json
from pathlib import Path
import time
import torch
from scripts.v31_gradient import ig,network


def test_model(task,shape,row):
    path=Path(row["artifact"])
    if hashlib.sha256(path.read_bytes()).hexdigest()!=row["sha256"]:
        raise ValueError("artifact")
    model=network(task)
    model.load_state_dict(torch.load(path,map_location="cpu",weights_only=True))
    control=network(task).eval()
    model.eval()
    inputs=torch.rand(8,*shape)
    if task=="ecg":
        inputs=2*inputs-1
    noisy=(inputs+.01*torch.randn_like(inputs)).clamp(-1 if task=="ecg" else 0,1)
    result={}
    reference=None
    for device in ("cpu","cuda") if torch.cuda.is_available() else ("cpu",):
        model.to(device)
        control.to(device)
        x=inputs.to(device)
        z=noisy.to(device)
        if device=="cuda":
            torch.cuda.reset_peak_memory_stats()
        with torch.no_grad():
            model(x)
            if device=="cuda":
                torch.cuda.synchronize()
            start=time.perf_counter()
            for _ in range(30):
                scores=model(x).sigmoid()
            scores=scores.cpu()
            latency=(time.perf_counter()-start)/30
        if reference is None:
            reference=scores
        result[device]=dict(batch_seconds=latency,
                            max_delta=float((scores-reference).abs().max()),
                            flips=int(((scores>=.5)!=(reference>=.5)).sum()),
                            peak=torch.cuda.max_memory_allocated() if device=="cuda" else None)
        # Adaptive pooling has no deterministic CUDA backward implementation.
        if device=="cpu":
            vectors=[torch.cat([ig(m,s[None],32).flatten(1) for s in batch]) for m,batch in
                     [(model,x),(model,z),(control,x)]]
            cos=[torch.cosine_similarity(vectors[0],v) for v in vectors[1:]]
            result[device].update(noise_cosine=float(cos[0].mean()),random_cosine=float(cos[1].mean()),
                                  min_noise_cosine=float(cos[0].min()))
    return result


if __name__=="__main__":
    torch.manual_seed(380)
    torch.set_num_threads(2)
    torch.backends.cudnn.allow_tf32=False
    torch.backends.cuda.matmul.allow_tf32=False
    torch.use_deterministic_algorithms(True)
    rows=json.loads(Path("ai/evaluation/v170/replay.json").read_text())
    result={k:test_model(task,shape,rows[k]) for k,task,shape in
            [("25","cxr",(1,28,28)),("26","ecg",(12,1000))]}
    with Path("ai/evaluation/v38/stability.json").open("x") as out:
        json.dump(result,out,indent=2,allow_nan=False)
