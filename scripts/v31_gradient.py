"""Synthetic CPU/CUDA parity and input attribution. No dataset or model updates."""
import hashlib
import json
from pathlib import Path
from statistics import median
from time import perf_counter

import torch
from scripts.phase19_imaging import network


def ig(model, x, steps):
    # Midpoint integration of the logit from an all-zero reference.
    total = torch.zeros_like(x)
    for chunk in torch.arange(steps, device=x.device).split(16):
        alpha = ((chunk + 0.5) / steps).reshape(-1, *([1] * (x.ndim - 1)))
        sample = (x * alpha).requires_grad_()
        grad, = torch.autograd.grad(model(sample).sum(), sample)
        total += grad.sum(dim=0, keepdim=True)
    return total * x / steps


def measure(key, row, task, shape):
    path = Path(row["artifact"])
    if hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
        raise ValueError("model drift")
    model = network(task)
    model.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
    model.eval()
    data = torch.rand((16, *shape), generator=torch.Generator().manual_seed(310 + key))
    if task == "ecg":
        data = data * 2 - 1
    scores = {}
    result = dict(sha256=row["sha256"], batch=16, synthetic_only=True, devices={})
    for device in (["cpu", "cuda"] if torch.cuda.is_available() else ["cpu"]):
        x = data.to(device)
        model.to(device)
        if device == "cuda":
            torch.cuda.reset_peak_memory_stats()
        with torch.no_grad():
            scores[device] = model(x).sigmoid().cpu()
            times = []
            for _ in range(20):
                start = perf_counter()
                check = model(x).sigmoid().cpu()
                times.append((perf_counter()-start)*1000)
                torch.testing.assert_close(check, scores[device], rtol=0, atol=1e-6)
            delta = (model(x[:1])-model(torch.zeros_like(x[:1]))).item()
        low, high = [ig(model, x[:1], n) for n in (128,512)]
        groups = high.abs().reshape(12,10,100).sum((0,2)) if task=="ecg" else high.abs().reshape(2,14,2,14).sum((1,3)).flatten()
        result["devices"][device] = dict(
            median_ms=median(times), logit_delta=delta,
            residual=abs(high.sum().item()-delta),
            step_change_l1=(low-high).abs().sum().item(),
            absolute_mass=groups.tolist(),
            peak_cuda_bytes=torch.cuda.max_memory_allocated() if device=="cuda" else None)
    if "cuda" in scores:
        result["threshold_flips"]=int(((scores["cpu"]>=.5)!=(scores["cuda"]>=.5)).sum())
        result["max_absolute_delta"]=(scores["cpu"]-scores["cuda"]).abs().max().item()
    return result


if __name__=="__main__":
    torch.set_num_threads(2)
    torch.backends.cudnn.allow_tf32=False
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.deterministic=True
    rows=json.loads(Path("ai/evaluation/v170/replay.json").read_text())
    output={k:measure(k,rows[str(k)],task,shape) for k,task,shape in
            [(25,"cxr",(1,28,28)),(26,"ecg",(12,1000))]}
    Path("ai/evaluation/v31/gradient.json").write_text(json.dumps(output,indent=2,allow_nan=False)+"\n")
