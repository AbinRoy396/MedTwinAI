"""Precision audit of the frozen exposed GRU. No refitting or threshold changes."""

import hashlib, json, time
from pathlib import Path
import numpy as np
import torch
from scripts.v170_gru import GRU, ROOT, load_records


@torch.inference_mode()
def run(report="v2/precision.json"):
    out = Path("ai/evaluation")
    info = json.loads((out / "v170/gru.json").read_text())
    path = ROOT / "gru.pt"
    if hashlib.sha256(path.read_bytes()).hexdigest() != info["sha256"]:
        raise ValueError("checkpoint drift")
    torch.set_num_threads(2)
    ck = torch.load(path, map_location="cpu", weights_only=True)
    src = ROOT.parent / "MedTwinAI-phase25"
    by = {r.patient: r for r in load_records(src)[0]}
    ids = json.loads((src / "manifests/sepsis-splits.json").read_text())["test"]
    rec = [by[i] for i in ids]
    mean, sd = ck["mean"].numpy(), ck["sd"].numpy()
    x = np.zeros((len(rec), 48, len(mean)), np.float32)
    mask = np.zeros(x.shape[:2], bool)
    for j, r in enumerate(rec):
        n = len(r.target)
        x[j, :n] = np.nan_to_num((r.features - mean) / sd).clip(-8, 8)
        mask[j, :n] = True
    z = np.load(ROOT / "gru.npz")
    np.testing.assert_array_equal(np.concatenate([r.target for r in rec]), z["truth"])
    np.testing.assert_array_equal(mask.sum(1), z["lengths"])
    t = info["threshold"]
    if t != ck["threshold"]:
        raise ValueError("threshold drift")
    results = dict(
        parent=27,
        sha256=info["sha256"],
        threshold=t,
        exposed=True,
        torch=torch.__version__,
        cuda=torch.version.cuda,
        hardware=torch.cuda.get_device_name(),
        runs={},
    )
    scores = {}
    for device, dtype in [
        ("cpu", torch.float64),
        ("cpu", torch.float32),
        ("cuda", torch.float32),
        ("cuda", torch.float64),
    ]:
        net = GRU(len(mean))
        net.load_state_dict(ck["weights"])
        net.to(device=device, dtype=dtype).eval()
        data = torch.tensor(x, device=device, dtype=dtype)
        idx = torch.tensor(mask, device=device)

        def infer():
            return net(data)[idx].sigmoid().cpu().numpy()

        p = infer()
        if device == "cuda":
            torch.cuda.reset_peak_memory_stats()
        times = []
        for _ in range(10):
            start = time.perf_counter()
            q = infer()
            times.append(1000 * (time.perf_counter() - start))
            np.testing.assert_array_equal(q >= t, p >= t)
        key = device + str(dtype).split(".")[-1]
        scores[key] = p
        ref = scores["cpufloat64"]
        results["runs"][key] = dict(
            median_batch_ms=float(np.median(times)),
            peak_cuda_bytes=torch.cuda.max_memory_allocated()
            if device == "cuda"
            else None,
            flips_vs_cpu64=int(((p >= t) != (ref >= t)).sum()),
            max_abs_delta=float(np.max(abs(p - ref))),
            flips_vs_archive=int(((p >= t) != (z["scores"] >= t)).sum()),
        )
    a, c = scores["cpufloat32"], scores["cudafloat32"]
    change = (a >= t) != (c >= t)
    results.update(
        changes=int(change.sum()),
        max_margin_changed=float(abs(a[change] - t).max(initial=0)),
        positive_hours_changed=int(z["truth"][change].sum()),
    )
    (out / report).write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    run()
