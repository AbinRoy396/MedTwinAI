"""PTB-XL development only. No waveform or model leaves the local workspace."""

from pathlib import Path
import sys, json
import numpy as np

cache = Path("D:/MedTwinAI-v25")


def prepare():
    from scripts import v166_ecg as e
    from sklearn.model_selection import StratifiedKFold

    x, y, h, *_ = e.waves(False)
    assert h == e.OLD["ecg"]["development"]["hash"]
    fold = np.empty(len(y), int)
    for i, (_, b) in enumerate(
        StratifiedKFold(5, shuffle=True, random_state=230).split(x, y)
    ):
        fold[b] = i
    np.savez(
        cache / "signals.npz",
        x=e.clean(x).astype("float32"),
        y=y,
        fold=fold,
        keep=[e.accept(a) for a in x],
    )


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
    for skip in [False, True]:
        p = np.zeros(len(x))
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
                        m(x[ids]).flatten(), y[ids]
                    )
                    loss.backward()
                    opt.step()
            with torch.no_grad():
                p[b] = m.eval()(x[b]).flatten().sigmoid().cpu().numpy()
            print(skip, i, flush=True)
        np.save(cache / ("residual" if skip else "plain"), p)


def report():
    from scripts.v25_metrics import metrics

    data = np.load(cache / "signals.npz")
    y = data["y"]
    out = {}
    base = None
    for arm in ["plain", "residual"]:
        p = np.load(cache / (arm + ".npy"))
        out[arm] = metrics(y, p, 0.5, base=base)
        for margin in [0, 0.1, 0.2]:
            keep = data["keep"] & (abs(p - 0.5) >= margin)
            out[arm][str(margin)] = dict(
                coverage=float(keep.mean()),
                risk=float(((p[keep] >= 0.5) != y[keep]).mean()),
            )
        base = p
    Path("ai/evaluation/v25/architectures.json").write_text(
        json.dumps(out, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    {"prepare": prepare, "train": train, "report": report}[sys.argv[1]]()
