"""Synthetic engineering measurements only. No training or real ECG data."""
import hashlib
import json
import time
from pathlib import Path
import torch
from scripts.v32_ecg import ParallelCNN, ROOT


@torch.inference_mode()
def run():
    torch.manual_seed(330)
    torch.set_num_threads(2)
    torch.backends.cudnn.allow_tf32=False
    torch.backends.cudnn.deterministic=True
    torch.use_deterministic_algorithms(True)
    x=torch.randn(32,12,1000)
    source=json.loads(Path("ai/evaluation/v32/ecg_training.json").read_text())
    rows=[]
    for fold in source["folds"]:
        path=ROOT/f"fold{fold['fold']}.pt"
        if hashlib.sha256(path.read_bytes()).hexdigest()!=fold["sha256"]:
            raise ValueError("artifact")
        model=ParallelCNN().eval()
        model.load_state_dict(torch.load(path,map_location="cpu",weights_only=True))
        single=torch.cat([model(row[None]).sigmoid() for row in x])
        row=dict(fold=fold["fold"],bytes=path.stat().st_size)
        for device in ("cpu","cuda"):
            fn=model.to(device)
            data=x.to(device)
            fn(data)
            if device=="cuda":
                torch.cuda.synchronize()
            start=time.perf_counter()
            for _ in range(20):
                scores=fn(data).sigmoid()
            scores=scores.cpu()
            row[device]=dict(batch_ms=(time.perf_counter()-start)*50,
                             max_error=float((scores-single).abs().max()),
                             flips=int(((scores>=.5)!=(single>=.5)).sum()))
        rows.append(row)
    with Path("ai/evaluation/v33/batch.json").open("x") as out:
        json.dump(dict(folds=rows,torch=torch.__version__,device=torch.cuda.get_device_name(),
                       peak=torch.cuda.max_memory_allocated()),out,indent=2)


if __name__=="__main__":
    run()
