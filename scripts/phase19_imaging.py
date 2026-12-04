"""Compact offline ECG and pediatric CXR training under bounded local resource use."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from scripts.phase19_tabular import measure
from scripts.replay_pneumonia_benchmark import difference_hash

SEED = 1907


def device_for(request):
    if request == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA was requested but is unavailable")
    return torch.device("cuda" if request == "cuda" or
                        (request == "auto" and torch.cuda.is_available()) else "cpu")


def cxr_parts(archive):
    """Filter evaluation against earlier partitions without using labels."""
    prior = set()
    parts, exclusions = {}, {}
    for name in ("train", "val", "test"):
        images = archive[f"{name}_images"]
        labels = archive[f"{name}_labels"].ravel()
        if images.shape[1:] != (28, 28) or images.dtype != np.uint8:
            raise ValueError("Expected 28x28 uint8 grayscale images")
        hashes = list(map(difference_hash, images))
        keep = np.ones(len(images), dtype=bool) if name == "train" else np.array([
            not any((existing ^ current).bit_count() <= 2 for existing in prior) for current in hashes
        ])
        prior.update(item for item, retain in zip(hashes, keep) if retain)
        parts[name] = (images[keep, None].astype(np.float32) / 255, labels[keep])
        exclusions[name] = int((~keep).sum())
    return parts, exclusions


def ecg_parts(archive):
    parts = {}
    for name in ("train", "val", "test"):
        signals = archive[f"{name}_x"]
        labels = archive[f"{name}_y"]
        if signals.shape[1:] != (12, 1000) or not np.isfinite(signals).all():
            raise ValueError("Expected finite 12-lead, 100 Hz ten-second waveforms")
        parts[name] = (signals.astype(np.float32), labels)
    return parts, {}


def network(task):
    if task == "cxr":
        return nn.Sequential(nn.Conv2d(1, 12, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
                             nn.Conv2d(12, 24, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
                             nn.Flatten(), nn.Linear(24 * 7 * 7, 1))
    return nn.Sequential(nn.Conv1d(12, 16, 9, stride=2, padding=4), nn.BatchNorm1d(16),
                         nn.ReLU(), nn.MaxPool1d(4), nn.Conv1d(16, 24, 7, padding=3),
                         nn.ReLU(), nn.AdaptiveAvgPool1d(8), nn.Flatten(), nn.Linear(24 * 8, 1))


def train(task, source, output, device, epochs):
    torch.manual_seed(SEED)
    torch.set_num_threads(2)
    start = perf_counter()
    with np.load(source, allow_pickle=False) as data:
        parts, exclusions = cxr_parts(data) if task == "cxr" else ecg_parts(data)
    for name, (features, labels) in parts.items():
        if len(features) != len(labels) or set(np.unique(labels)) != {0, 1}:
            raise ValueError(f"Invalid class counts for {name}")
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()
    model = network(task).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=.001)
    loss = nn.BCEWithLogitsLoss()
    inputs, labels = parts["train"]
    loader = DataLoader(TensorDataset(torch.from_numpy(inputs), torch.as_tensor(labels, dtype=torch.float32)),
                        batch_size=32, shuffle=True, generator=torch.Generator().manual_seed(SEED))

    def scores(values):
        model.eval()
        with torch.inference_mode():
            batches = torch.from_numpy(values).split(64)
            return torch.cat([model(batch.to(device)).sigmoid().cpu().flatten() for batch in batches]).numpy()

    best, best_state, no_improvement = None, None, 0
    fit_start = perf_counter()
    for epoch in range(1, epochs + 1):
        model.train()
        for batch, target in loader:
            optimizer.zero_grad(set_to_none=True)
            loss(model(batch.to(device)).flatten(), target.to(device)).backward()
            optimizer.step()
        metric = measure(parts["val"][1], scores(parts["val"][0]), .5)
        if best is None or metric["auroc"] > best["auroc"]:
            best = {**metric, "epoch": epoch}
            best_state = deepcopy(model.state_dict())
            no_improvement = 0
        else:
            no_improvement += 1
            if no_improvement == 3:
                break
    model.load_state_dict(best_state)
    truth = parts["test"][1]
    training_labels = parts["train"][1]
    test = measure(truth, scores(parts["test"][0]), .5)
    fit_seconds = perf_counter() - fit_start
    checkpoint = {key: value.detach().cpu() for key, value in model.state_dict().items()}
    torch.save(checkpoint, output)
    peak = torch.cuda.max_memory_allocated() if device.type == "cuda" else None
    del model, optimizer, best_state
    if device.type == "cuda":
        torch.cuda.empty_cache()
    return {"task": task, "device": str(device), "torch": torch.__version__, "seed": SEED,
            "counts": {key: [len(y), int(y.sum())] for key, (_, y) in parts.items()}, "excluded": exclusions,
            "validation": best, "test": test,
            "prior_baseline": measure(truth, np.full(len(truth), training_labels.mean()), .5),
            "epochs_executed": epoch, "fit_and_evaluation_seconds": fit_seconds, "wall_seconds": perf_counter() - start,
            "cuda_peak_allocated_bytes": peak, "input_sha256": sha256(source.read_bytes()).hexdigest(),
            "checkpoint_sha256": sha256(output.read_bytes()).hexdigest()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=("cxr", "ecg"))
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    parser.add_argument("--epochs", type=int, choices=range(1, 13), default=8)
    args = parser.parse_args()
    if args.output.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
        parser.error("Checkpoint must be outside the repository.")
    print(json.dumps(train(args.task, args.source, args.output, device_for(args.device), args.epochs), indent=2))
