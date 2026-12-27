"""Offline aggregate attribution and counterfactual ablation on exposed development rows."""
import argparse
from collections import defaultdict
from pathlib import Path
from time import perf_counter
import json

import numpy as np
import torch
from scripts.phase19_imaging import network
from scripts.replay_pneumonia_benchmark import difference_hash
from scripts.v5_stress import A, verify, ParallelCNN, DATA, ROOT
from scripts.v170_stats import summary

CXR_HASH = "e1792d3f03751cb101e99f19a63b3c1941436c988665f47853417b05be250cd8"


def integrated(model, x, steps=32):
    """Midpoint integral from zero for one binary logit per input."""
    if steps < 1 or model.training or not torch.isfinite(x).all():
        raise ValueError("invalid attribution request")
    total = torch.zeros_like(x)
    for chunk in torch.arange(steps, device=x.device).split(8):
        scale = ((chunk + .5) / steps).reshape(-1, *([1] * x.ndim))
        points = (scale * x).flatten(0, 1).requires_grad_()
        out = model(points)
        if out.numel() != len(points) or not torch.isfinite(out).all():
            raise ValueError("expected finite binary logits")
        gradients, = torch.autograd.grad(out.sum(), points)
        total += gradients.reshape(len(chunk), *x.shape).sum(0)
    attr = total * x / steps
    if not torch.isfinite(attr).all():
        raise ValueError("invalid gradient")
    return attr


def cam(model, x):
    # Phase 22 CXR only. Feature maps immediately after the final convolution.
    features = model[:4](x.requires_grad_())
    grad, = torch.autograd.grad(model[4:](features).sum(), features)
    return (grad.mean((2, 3), keepdim=True) * features.detach()).sum(1).relu()


def group(x, axis):
    if axis == "lead":
        return x
    if axis == "time":
        return x.reshape(len(x), 12, 10, 100).transpose(1, 2)
    if axis == "tile":
        return x.reshape(len(x), 4, 7, 4, 7).transpose(2, 3)
    raise ValueError("unknown axis")


def ablate(x, attr, axis, top):
    """Erase one lead, one 100-sample window or one 7x7 tile per input."""
    scores = group(attr.abs(), axis)
    if axis == "tile":
        scores = scores.sum((-1, -2)).flatten(1)
    else:
        scores = scores.flatten(2).sum(-1)
    chosen = scores.argmax(1) if top else scores.argmin(1)
    z = x.clone()
    batches = torch.arange(len(x), device=x.device)
    view = group(z, axis)
    if axis == "tile":
        view[batches, chosen // 4, chosen % 4] = 0
    else:
        view[batches, chosen] = 0
    return z


def images(source):
    with np.load(source, allow_pickle=False) as data:
        prior = set(map(difference_hash, data["train_images"]))
        rows = data["val_images"]
        keep = [all((difference_hash_value ^ h).bit_count() > 2 for h in prior)
                for difference_hash_value in map(difference_hash, rows)]
        return torch.tensor(rows[keep, None], dtype=torch.float32)/255, data["val_labels"].ravel()[keep]


def evaluate(parts, device, image):
    metrics = defaultdict(list)
    labels = []
    start = perf_counter()

    def log(name, value):
        metrics[name].append(value.detach().cpu())

    for model, control, x, y in parts:
        labels.extend(y)
        cpu = model.eval()(x).detach().flatten()
        log("cpu", cpu)
        model.to(device).requires_grad_(False)
        control.eval().to(device).requires_grad_(False)
        for batch in x.split(32):
            b = batch.to(device)
            pred = model(b).flatten()
            log("clean", pred)
            noisy = b + torch.randn_like(b) * .01
            if image:
                noisy = noisy.clamp(0, 1)
                z = b.clone()
                z[:, :, 2:-2, 2:-2] = 0
                log("shift", model(b-z).flatten())
            else:
                log("shift", model(b.clamp(-1, 1)).flatten())
            a = integrated(model, b)
            log("residual", (pred-model(torch.zeros_like(b)).flatten()-a.flatten(1).sum(1)).abs())
            for name, other in [("noise", integrated(model, noisy)), ("random", integrated(control, b))]:
                log(name, torch.cosine_similarity(a.flatten(1), other.flatten(1)))
            if image:
                mass = a.abs().flatten(1).sum(1)
                log("border_fraction", 1-a[:, :, 2:-2, 2:-2].abs().flatten(1).sum(1)/mass)
                c = cam(model, b.clone())
                log("blank_cam", (c.flatten(1).sum(1)==0).float())
                log("cam_noise", torch.cosine_similarity(c.flatten(1), cam(model, noisy.clone()).flatten(1)))
            for axis in (["tile"] if image else ["lead", "time"]):
                for top in [True, False]:
                    erased = ablate(b, a, axis, top)
                    log(axis+("_top" if top else "_bottom"), (pred-model(erased).flatten()).abs())
        model.cpu()
    rows = {k: torch.cat(v) for k,v in metrics.items()}
    if not all(torch.isfinite(t).all() for t in rows.values()):
        raise ValueError("nonfinite explanation")
    clean, shifted, cpu = (rows.pop(key) for key in ("clean","shift","cpu"))
    return dict(n=len(clean), seconds=perf_counter()-start,
                mean={k: float(v.mean()) for k,v in rows.items()},
                p95_absolute_logit_residual=float(torch.quantile(rows["residual"], .95)),
                max_cpu_delta=float((clean-cpu).abs().max()),
                cpu_flips=int(((clean>=0)!=(cpu>=0)).sum()),
                stress_flips=int(((clean>=0)!=(shifted>=0)).sum()),
                clean=summary(np.asarray(labels),clean.sigmoid().numpy(),.5,draws=500),
                stressed=summary(np.asarray(labels),shifted.sigmoid().numpy(),.5,draws=500))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ecg-data",type=Path,default=DATA)
    parser.add_argument("--ecg-models",type=Path,default=ROOT)
    parser.add_argument("--cxr-data",type=Path,required=True)
    parser.add_argument("--cxr-model",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    torch.manual_seed(505)
    torch.set_num_threads(2)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.use_deterministic_algorithms(True)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    source = json.loads((A/"v32/ecg_training.json").read_text())
    verify(args.ecg_data,source["source"])
    parts = []
    with np.load(args.ecg_data) as data:
        x,y,fold = torch.tensor(data["x"],dtype=torch.float32),data["y"],data["fold"]
    for row in source["folds"]:
        k = row["fold"]
        path = args.ecg_models/f"fold{k}.pt"
        verify(path,row["sha256"])
        model = ParallelCNN()
        model.load_state_dict(torch.load(path,map_location="cpu",weights_only=True))
        parts.append((model,ParallelCNN(),x[fold==k],y[fold==k]))
    result = dict(seed=505, device=torch.cuda.get_device_name() if device=="cuda" else device,
                  torch=torch.__version__, independent=False, ecg_clip=evaluate(parts,device,False))
    row = json.loads((A/"v170/replay.json").read_text())["25"]
    verify(args.cxr_model,row["sha256"])
    verify(args.cxr_data,CXR_HASH)
    model = network("cxr")
    model.load_state_dict(torch.load(args.cxr_model,map_location="cpu",weights_only=True))
    result["cxr_sha256"] = CXR_HASH
    result["cxr_border"] = evaluate([(model,network("cxr"),*images(args.cxr_data))],device,True)
    result["peak_gpu_bytes"] = torch.cuda.max_memory_allocated() if device=="cuda" else None
    output = json.dumps(result,indent=2,allow_nan=False,default=lambda value:value.tolist())
    with args.out.open("x") as out:
        out.write(output+"\n")


if __name__=="__main__":
    main()
