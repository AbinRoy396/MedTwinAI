"""Exposed CNN border sensitivity and positive-logit Grad-CAM diagnostics."""

import json
import time
from hashlib import sha256
import numpy as np
import torch
from scripts.v170_cnn import ROOT, net, cxr_parts
from pathlib import Path


def run():
    start = time.monotonic()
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
    noisy, changed = explain(
        x + torch.randn(x.shape, generator=torch.Generator().manual_seed(201)) * 0.025
    )
    good = valid & (changed.sum((1, 2)) > 0)
    cosine = torch.nn.functional.cosine_similarity(cam.flatten(1), changed.flatten(1))
    t = state["threshold"]
    result = dict(
        hash=info["sha256"],
        source=info["source"],
        excluded=excluded,
        n=len(y),
        map_nonzero=int(valid.sum()),
        rim_area=24 / 49,
        mean_rim_mass=float(
            (1 - cam[valid, 1:-1, 1:-1].sum((1, 2)) / mass[valid]).mean()
        ),
        noisy_pairs=int(good.sum()),
        noisy_cosine=float(cosine[good].mean()),
        noise_flips=int(((p >= t) != (noisy >= t)).sum()),
    )
    border = torch.ones((28, 28), dtype=torch.bool)
    border[2:-2, 2:-2] = False
    masked = x.clone()
    masked[:, :, border] = 0
    q, _ = explain(masked)
    result.update(
        border_flips=int(((p >= t) != (q >= t)).sum()),
        border_fp=int(((q >= t) & (y == 0)).sum()),
        border_fn=int(((q < t) & (y == 1)).sum()),
        seconds=time.monotonic() - start,
    )
    Path("ai/evaluation/v2/study_image.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    torch.set_num_threads(2)
    run()
