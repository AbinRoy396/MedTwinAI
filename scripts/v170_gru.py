"""Causal GRU for retrospective hourly labels. Whole stays never cross partitions."""

import json
import hashlib
from copy import deepcopy
import numpy as np
import torch
from torch import nn
from scripts.phase25_train_sepsis import load_records
from scripts.v170_fetch import ROOT


class GRU(nn.Module):
    def __init__(self, width):
        super().__init__()
        self.sequence = nn.GRU(width, 32, batch_first=True)
        self.logit = nn.Linear(32, 1)

    def forward(self, x):
        h, _ = self.sequence(x)
        return self.logit(h).squeeze(-1)


def run():
    torch.manual_seed(170)
    torch.set_num_threads(2)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    src = ROOT.parent / "MedTwinAI-phase25"
    split = json.loads((src / "manifests/sepsis-splits.json").read_text())
    ids = sum(split.values(), [])
    rows = load_records(src)[0]
    by = {r.patient: r for r in rows}
    if (
        len(set(ids)) != len(ids)
        or set(ids) != set(by)
        or len({r.payload_digest for r in rows}) != len(rows)
    ):
        raise ValueError("patient or content overlap")
    train = np.concatenate([by[k].features for k in split["train"]])
    mean = np.nanmean(train, axis=0)
    sd = np.nanstd(train, axis=0).clip(0.001)
    if not np.isfinite(mean).all():
        raise ValueError("empty feature")

    def tensor(name):
        rs = [by[k] for k in split[name]]
        x = np.zeros((len(rs), 48, len(mean)), np.float32)
        y = np.full((len(rs), 48), -1, np.float32)
        for j, r in enumerate(rs):
            x[j, : len(r.target)] = np.nan_to_num((r.features - mean) / sd).clip(-8, 8)
            y[j, : len(r.target)] = r.target
        return torch.tensor(x, device=device), torch.tensor(y, device=device)

    x, y = tensor("train")
    a, b = tensor("validation")
    net = GRU(len(mean)).to(device)
    opt = torch.optim.AdamW(net.parameters(), lr=0.003)
    weight = ((y == 0).sum() / (y == 1).sum()).sqrt()
    loss = nn.BCEWithLogitsLoss(pos_weight=weight)
    losses = []
    for epoch in range(15):
        for ids in torch.randperm(len(y), device=device).split(64):
            opt.zero_grad(set_to_none=True)
            mask = y[ids] >= 0
            l = loss(net(x[ids])[mask], y[ids][mask])
            l.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 2.0)
            opt.step()
        with torch.no_grad():
            logits = net(a)[b >= 0]
            value = loss(logits, b[b >= 0]).item()
        if not losses or value < min(losses):
            best = epoch
            state = deepcopy(net.state_dict())
            p = logits.sigmoid().cpu().numpy()
        losses.append(value)
        print(epoch, value, flush=True)
        if epoch - best == 4:
            break
    target = b[b >= 0].cpu().numpy()

    def rank(t):
        return min(
            np.mean(p[target == 1] >= t) - 0.75, np.mean(p[target == 0] < t) - 0.90
        )

    t = float(max(np.arange(1, 1000) / 1000, key=rank))
    path = ROOT / "gru.pt"
    torch.save(
        dict(weights=state, mean=torch.tensor(mean), sd=torch.tensor(sd), threshold=t),
        path,
    )
    h = hashlib.sha256(path.read_bytes()).hexdigest()
    net.load_state_dict(
        torch.load(path, weights_only=True, map_location=device)["weights"]
    )
    xt, yt = tensor("test")
    with torch.no_grad():
        q = net(xt)[yt >= 0].sigmoid().cpu().numpy()
        cpu = net.cpu()(xt.cpu())[yt.cpu() >= 0].sigmoid().numpy()
    np.savez(
        ROOT / "gru.npz",
        scores=q,
        truth=yt[yt >= 0].cpu().numpy(),
        lengths=(yt >= 0).sum(1).cpu().numpy(),
        val_scores=p,
        val_truth=target,
        val_lengths=(b >= 0).sum(1).cpu().numpy(),
    )
    info = dict(
        sha256=h,
        parent=27,
        device=device,
        torch=torch.__version__,
        seed=170,
        threshold=t,
        validation_loss=losses,
        weight=float(weight),
        best_epoch=best,
        exposed=True,
        subject_overlap=0,
        cpu_call_changes=int(((q >= t) != (cpu >= t)).sum()),
        max_delta=float(abs(q - cpu).max()),
    )
    (ROOT / "gru.json").write_text(json.dumps(info))


if __name__ == "__main__":
    run()
