"""Small residual CNN on exposed PneumoniaMNIST. No clinical use."""

import hashlib
import json
from copy import deepcopy
from pathlib import Path
import numpy as np
import torch
from torch import nn
from scripts.phase19_imaging import cxr_parts
from scripts.v169_report import load

ROOT = Path("D:/MedTwinAI-v170")


class Block(nn.Module):
    def __init__(self, width):
        super().__init__()
        self.body = nn.Sequential(
            nn.Conv2d(width, width, 3, padding=1, bias=False),
            nn.BatchNorm2d(width),
            nn.ReLU(),
            nn.Conv2d(width, width, 3, padding=1, bias=False),
            nn.BatchNorm2d(width),
        )

    def forward(self, x):
        return torch.relu(x + self.body(x))


def net():
    return nn.Sequential(
        nn.Conv2d(1, 16, 3, padding=1),
        Block(16),
        nn.MaxPool2d(2),
        nn.Conv2d(16, 32, 3, padding=1),
        Block(32),
        nn.MaxPool2d(2),
        Block(32),
        nn.AdaptiveAvgPool2d(1),
        nn.Flatten(),
        nn.Linear(32, 1),
    )


def run():
    torch.manual_seed(170)
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic = True
    device = "cuda" if torch.cuda.is_available() else "cpu"
    path = ROOT.parent / "MedTwinAI-phase19/data/pneumoniamnist.npz"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != load("fresh_evaluation_results")["25"]["dataset_sha256"]:
        raise ValueError("source")
    parts, excluded = cxr_parts(np.load(path))
    x, y = parts["train"]
    _, idx, n = np.unique(
        x.reshape(len(y), -1), axis=0, return_index=True, return_counts=True
    )
    x = torch.tensor(x[idx[n == 1]], device=device)
    y = torch.tensor(y[idx[n == 1]], device=device, dtype=torch.float32)
    mean, sd = x.mean(), x.std()
    x = (x - mean) / sd
    val = (torch.tensor(parts["val"][0], device=device) - mean) / sd
    vy = torch.tensor(parts["val"][1], device=device, dtype=torch.float32)
    model = net().to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=0.002)
    criterion = nn.BCEWithLogitsLoss()
    scaler = torch.amp.GradScaler(device, enabled=device == "cuda")
    losses = []
    for epoch in range(18):
        model.train()
        for ids in torch.randperm(len(y), device=device).split(96):
            opt.zero_grad(set_to_none=True)
            with torch.autocast(device, enabled=device == "cuda"):
                batch = x[ids] + torch.randn_like(x[ids]) * 0.025
                loss = criterion(model(batch).flatten(), y[ids])
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
        model.eval()
        with torch.no_grad():
            logits = model(val).flatten()
            loss = criterion(logits, vy).item()
        if not losses or loss < min(losses):
            state = deepcopy(model.state_dict())
            best = epoch
            pv = logits.sigmoid().cpu().numpy()
        losses.append(loss)
        print(epoch, loss, flush=True)
        if epoch - best >= 4:
            break

    def rank(t):
        labels = parts["val"][1]
        return min(
            np.mean(pv[labels == 1] >= t) - 0.90, np.mean(pv[labels == 0] < t) - 0.65
        )

    cut = float(max(np.arange(1, 100) / 100, key=rank))
    dest = ROOT / "cxr.pt"
    torch.save(dict(state=state, threshold=cut, mean=float(mean), sd=float(sd)), dest)
    h = hashlib.sha256(dest.read_bytes()).hexdigest()
    frozen = torch.load(dest, map_location="cpu", weights_only=True)
    cpu = net()
    cpu.load_state_dict(frozen["state"])
    cpu.eval()
    model.load_state_dict(frozen["state"])
    xt = (torch.tensor(parts["test"][0]) - frozen["mean"]) / frozen["sd"]
    with torch.no_grad():
        p = cpu(xt).flatten().sigmoid().numpy()
        alt = model(xt.to(device)).flatten().sigmoid().cpu().numpy()
    np.savez(
        ROOT / "cnn.npz",
        truth=parts["test"][1],
        scores=p,
        val_truth=parts["val"][1],
        val_scores=pv,
    )
    info = dict(
        parent=25,
        sha256=h,
        source=digest,
        seed=170,
        torch=torch.__version__,
        device=device,
        hardware=torch.cuda.get_device_name() if device == "cuda" else "CPU",
        training=len(y),
        validation_loss=losses,
        best_epoch=best,
        threshold=cut,
        exclusions=excluded,
        exposed=True,
        max_score_difference=float(abs(p - alt).max()),
        decision_difference=int(((p >= cut) != (alt >= cut)).sum()),
    )
    (ROOT / "cnn.json").write_text(json.dumps(info))


if __name__ == "__main__":
    run()
