"""PTB-XL development only. No waveform or model leaves the local workspace."""

from pathlib import Path
import sys, json, time
import numpy as np

cache = Path("D:/MedTwinAI-v25")


def train(out=Path("D:/MedTwinAI-v31")):
    start = time.perf_counter()
    import torch
    from torch import nn

    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.deterministic = True
    torch.set_num_threads(2)

    class Block(nn.Module):
        def __init__(self, skip):
            super().__init__()
            self.skip = skip
            self.layer = nn.Sequential(
                nn.Conv1d(32, 32, 7, padding=3),
                nn.BatchNorm1d(32),
                nn.ReLU(),
                nn.Conv1d(32, 32, 7, padding=3),
                nn.BatchNorm1d(32),
            )

        def forward(self, x):
            z = self.layer(x)
            return torch.relu(z + x if self.skip else z)

    with np.load(cache / "signals.npz") as archive:
        z = {key: archive[key] for key in ("x","y","fold")}
    x = torch.tensor(z["x"], device=device, dtype=torch.float32)
    y = torch.tensor(z["y"], device=device, dtype=torch.float32)
    if (x.ndim!=3 or x.shape[1]!=12 or y.shape!=(len(x),) or z["fold"].shape!=(len(x),)
        or set(z["fold"])!=set(range(5)) or not torch.isfinite(x).all()
        or set(z["y"])!={0,1}):
        raise ValueError("invalid development folds")
    for skip in [False]:
        p = np.zeros((3,len(x)))
        for i in range(5):
            torch.manual_seed(250 + i)
            m = nn.Sequential(
                nn.Conv1d(12, 32, 11, stride=3),
                nn.BatchNorm1d(32),
                nn.ReLU(),
                Block(skip),
                nn.MaxPool1d(3),
                Block(skip),
                nn.AdaptiveAvgPool1d(1),
                nn.Flatten(),
                nn.Linear(32, 1),
            ).to(device)
            a = torch.tensor(np.flatnonzero(z["fold"] != i), device=device)
            b = np.flatnonzero(z["fold"] == i)
            opt = torch.optim.AdamW(m.parameters(), lr=0.002)
            for _ in range(8):
                for ids in a[torch.randperm(len(a), device=device)].split(64):
                    opt.zero_grad()
                    loss = nn.functional.binary_cross_entropy_with_logits(
                        m(x[ids] + 0.10 * torch.randn_like(x[ids])).flatten(), y[ids]
                    )
                    loss.backward()
                    opt.step()
            with torch.no_grad():
                m.eval()
                torch.manual_seed(531 + i)
                for j, data in enumerate([x[b], x[b]+0.25*torch.randn_like(x[b]), x[b]*0.75]):
                    p[j,b] = m(data).flatten().sigmoid().cpu().numpy()
            print(skip, i, flush=True)
        out.mkdir(exist_ok=True)
        with (out / ("aug.npy" if device=="cuda" else "aug_cpu.npy")).open("xb") as file:
            np.save(file,p)
        print(torch.__version__, torch.cuda.get_device_name() if device=="cuda" else device, torch.cuda.max_memory_allocated() if device=="cuda" else 0, time.perf_counter()-start)


def report():
    from scripts.v25_metrics import metrics
    z=np.load(cache/"signals.npz")
    y=z["y"]
    ref=np.load(cache/"plain.npy")
    p=np.load("D:/MedTwinAI-v31/aug.npy")
    if p.shape!=(3,len(y)) or not np.isfinite(p).all():
        raise ValueError("scores")
    result={k:metrics(y,v,.5,base=ref if k=="clean" else p[0]) for k,v in zip(["clean","noise","gain"],p)}
    result["quality_only"]=metrics(y[z["keep"]],p[0,z["keep"]],.5)
    Path("ai/evaluation/v31/candidates/ecg.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    {"train":train,"report":report}[sys.argv[1]]()
