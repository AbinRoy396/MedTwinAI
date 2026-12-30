"""Aggregate sensitivity on exposed panels only. No refits or threshold changes."""

from scripts.v2_study import ROOT, cohort, v
from scripts.v2_study_image import ROOT as CACHE, net, cxr_parts, sha256
import json
import numpy as np
import torch
from pathlib import Path

OUT = Path("ai/evaluation/v22")


def delta(y, p, q, t):
    return dict(
        change=float(abs(p - q).mean()),
        flips=int(((p >= t) != (q >= t)).sum()),
        fn=int(((q < t) & (y == 1)).sum()),
        fp=int(((q >= t) & (y == 0)).sum()),
    )


def image():
    info = json.loads((ROOT / "cnn.json").read_text())
    src = ROOT.parent / "MedTwinAI-phase19/data/pneumoniamnist.npz"
    path = ROOT / "cxr.pt"
    if (
        sha256(path.read_bytes()).hexdigest() != info["sha256"]
        or sha256(src.read_bytes()).hexdigest() != info["source"]
    ):
        raise ValueError("input digest")
    parts, excluded = cxr_parts(np.load(src))
    state = torch.load(path, map_location="cpu", weights_only=True)
    x = (torch.tensor(parts["test"][0]) - state["mean"]) / state["sd"]
    y = parts["test"][1]
    model = net()
    model.load_state_dict(state["state"])
    model.eval()

    def explain(x):
        h = model[:-3](x)
        logits = model[-3:](h).flatten()
        grad = torch.autograd.grad(logits.sum(), h)[0]
        cam = (grad.mean((2, 3), keepdim=True) * h).sum(1).relu().detach()
        return logits.sigmoid().detach().numpy(), cam

    p, cam = explain(x)
    z = np.load(ROOT / "cnn.npz")
    np.testing.assert_allclose(p, z["scores"], atol=1e-5)
    np.testing.assert_array_equal(y, z["truth"])
    mass = cam.sum((1, 2))
    valid = mass > 0

    t = state["threshold"]
    tiles = []
    for i in range(0, 28, 4):
        for j in range(0, 28, 4):
            masked = x.clone()
            masked[:, :, i : i + 4, j : j + 4] = 0
            q, _ = explain(masked)
            tiles.append(delta(y, p, q, t))
    return dict(
        n=len(y),
        base=delta(y, p, p, t),
        tiles=tiles,
        valid=int(valid.sum()),
        cam=(cam[valid] / mass[valid, None, None]).mean(0).tolist(),
    )


def ecg():
    from scripts import v166_ecg as e

    lock = v.read(OUT.parent / "v168/ecg_lock.json")
    model = v.verified(e.ROOT / "v166_ecg.joblib", lock["weights"])["model"]
    rows, manifest = cohort()
    waves = []
    for r, _ in rows:
        k = r["filename_lr"]
        files = [ROOT / (k + ext) for ext in (".hea", ".dat")]
        for path in files:
            v.require(v.sha(path) == manifest[k + path.suffix], "waveform")
        waves.append(e.pt.decode(*(path.read_bytes() for path in files)))
    x = np.stack(waves)
    y = np.array([int("NORM" not in labs) for _, labs in rows])
    z = np.load(ROOT / "replication.npz")
    np.testing.assert_array_equal(y, z["truth"])
    t = lock["threshold"]

    def score(a):
        return model.predict_proba(e.summary(e.clean(a)))[:, 1]

    p = score(x)
    np.testing.assert_allclose(p, z["candidate"], atol=1e-6)
    results = dict(n=len(y), base=delta(y, p, p, t))
    for name, count in [("lead", 12), ("second", 10)]:
        results[name] = []
        for i in range(count):
            a = x.copy()
            if name == "lead":
                a[:, i] = 0
            else:
                a[:, :, 100 * i : 100 * i + 100] = 0
            results[name].append(delta(y, p, score(a), t))
    return results


def temporal():
    gru = np.load(CACHE / "gru.npz")
    orig = np.load(CACHE / "27.npz")
    y = gru["truth"].ravel()
    np.testing.assert_array_equal(y, orig["truth"].ravel())
    lengths = gru["lengths"]
    assert sum(lengths) == len(y)
    results = {}
    for name, data, t in [("original", orig, 0.6099507782063838), ("gru", gru, 0.094)]:
        results[name] = {}
        for cooldown in (0, 6, 12):
            alerts = false = hits = 0
            start = 0
            for size in lengths:
                end = start + int(size)
                last = -100
                detected = False
                for h in np.flatnonzero(data["scores"].ravel()[start:end] >= t):
                    if h - last < cooldown:
                        continue
                    last = h
                    alerts += 1
                    if y[start + h] == 1:
                        detected = True
                    else:
                        false += 1
                hits += int(detected)
                start = end
            results[name][cooldown] = dict(
                alerts=alerts, false=false, hits=hits, false_per_day=false * 24 / len(y)
            )
    return results


if __name__ == "__main__":
    torch.set_num_threads(2)
    for fn in (image, ecg, temporal):
        (OUT / (fn.__name__ + ".json")).write_text(
            json.dumps(fn(), indent=2, allow_nan=False) + "\n"
        )
