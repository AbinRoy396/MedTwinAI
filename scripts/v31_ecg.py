"""PTB-XL development only. No waveform or model leaves the local workspace."""

from pathlib import Path
import sys, json
import numpy as np

cache = Path("D:/MedTwinAI-v25")


def train():
    import torch
    from torch import nn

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

    z = np.load(cache / "signals.npz")
    x = torch.tensor(z["x"], device="cuda")
    y = torch.tensor(z["y"], device="cuda", dtype=torch.float32)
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
            ).cuda()
            a = torch.tensor(np.flatnonzero(z["fold"] != i), device="cuda")
            b = np.flatnonzero(z["fold"] == i)
            opt = torch.optim.AdamW(m.parameters(), lr=0.002)
            for _ in range(8):
                for ids in a[torch.randperm(len(a), device="cuda")].split(64):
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
        import time
        out = Path("D:/MedTwinAI-v31")
        out.mkdir(exist_ok=True)
        np.save(out / "aug.npy",p)
        print(torch.__version__, torch.cuda.get_device_name(), torch.cuda.max_memory_allocated(), time.perf_counter()-start)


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
    import time
    start=time.perf_counter()
    {"train":train,"report":report}[sys.argv[1]]()
