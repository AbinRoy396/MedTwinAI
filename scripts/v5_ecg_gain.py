"""Fixed gain and missing-lead stress on pinned exposed binary development folds."""
import argparse
import hashlib
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import torch
from scripts.v32_ecg import DATA, ROOT, ParallelCNN
from scripts.v170_stats import summary

FACTORS = (.5, .8, 1.2, 1.5, 2.)


def verify(path, expected):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError("source mismatch")


@torch.inference_mode()
def run(data_path, model_root):
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    device = "cuda" if torch.cuda.is_available() else "cpu"
    pin = json.loads(Path("ai/evaluation/v32/ecg_training.json").read_text())
    verify(data_path, pin["source"])
    with np.load(data_path, allow_pickle=False) as source:
        x = torch.tensor(source["x"], dtype=torch.float32)
        y, fold = source["y"], source["fold"]
    names = ["clean", *[str(v) for v in FACTORS], "lead_I_zero"]
    outputs = {name: np.full(len(y), np.nan) for name in names}
    parity = 0
    max_error = 0.
    elapsed = 0.
    for row in pin["folds"]:
        k = row["fold"]
        path = model_root/f"fold{k}.pt"
        verify(path, row["sha256"])
        model = ParallelCNN().eval()
        model.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
        indices = np.flatnonzero(fold == k)
        cpu = torch.cat([model(x[j]).sigmoid().flatten() for j in np.array_split(indices, max(1, (len(indices)+63)//64))]).numpy()
        model.to(device)
        if device == "cuda":
            torch.cuda.synchronize()
        start = perf_counter()
        for j in np.array_split(indices, max(1, (len(indices)+63)//64)):
            batch = x[j].to(device)
            for name in names:
                if name == "lead_I_zero":
                    shifted = batch.clone()
                    shifted[:, 0] = 0
                else:
                    shifted = batch if name == "clean" else batch*float(name)
                outputs[name][j] = model(shifted).sigmoid().flatten().cpu().numpy()
        if device == "cuda":
            torch.cuda.synchronize()
        elapsed += perf_counter()-start
        clean = outputs["clean"][indices]
        parity += int(np.sum((clean >= .5) != (cpu >= .5)))
        max_error = max(max_error, float(np.max(np.abs(clean-cpu))))
    if any(not np.isfinite(v).all() or np.any((v < 0)|(v > 1)) for v in outputs.values()):
        raise ValueError("invalid scores")
    result = {name: dict(metrics=summary(y, v, .5, draws=500),
                        flips=int(np.sum((v>=.5)!=(outputs["clean"]>=.5)))) for name,v in outputs.items()}
    return dict(n=len(y), independent=False, clinical=False, device=device,
                torch=torch.__version__, seconds=elapsed, cpu_parity_flips=parity,
                max_cpu_score_error=max_error,
                peak_gpu_bytes=torch.cuda.max_memory_allocated() if device=="cuda" else None,
                results=result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--models", type=Path, default=ROOT)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    data = run(args.data, args.models)
    with args.out.open("x", encoding="utf8") as out:
        json.dump(data, out, indent=2, allow_nan=False, default=lambda v:v.tolist())
        out.write("\n")
