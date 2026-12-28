"""Run pinned model 16 against exposed validation images without reading test labels."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path

import numpy as np

from ai.diseases.models import PneumoniaModel
from ai.model_artifacts import MODEL_ROOT
from ai.model_registry import get_model_metadata
from ai.pixel_attribution import decompose, explain_image
from scripts.replay_pneumonia_benchmark import difference_hash

OUT = Path("ai/evaluation/v5")


def run(archive):
    row = json.loads((OUT/"model_registry.json").read_text())[15]
    name = get_model_metadata("pneumonia")["artifact"]
    if (row["id"] != 16 or name != Path(row["artifact"]).name
            or sha256((MODEL_ROOT/name).read_bytes()).hexdigest() != row["sha256"]):
        raise ValueError("model identity mismatch")
    with archive.open("rb") as source:
        raw = source.read(6_000_001)
    digest = sha256(raw).hexdigest()
    pin = json.loads((MODEL_ROOT/"public_disease_metrics.json").read_text())["pneumonia"]
    if len(raw) > 6_000_000 or digest != pin["dataset_version"]:
        raise ValueError("archive mismatch")
    adapter = PneumoniaModel()
    with np.load(io.BytesIO(raw), allow_pickle=False) as data:
        train, val = data["train_images"], data["val_images"]
        hashes = set(map(difference_hash, train))
        keep = [all((h ^ other).bit_count() > 2 for other in hashes)
                for h in map(difference_hash, val)]
        rows = val[keep].reshape(-1, 784)
        ref = train.reshape(len(train), 784).mean(0, keepdims=True)/255
    if rows.shape != (393, 784):
        raise ValueError("development split drift")
    x = rows.astype(float)/255
    black = np.zeros_like(ref)
    a, _, e1 = decompose(adapter.model, x, black)
    b, _, e2 = decompose(adapter.model, x, ref)
    noisy = np.clip(x+np.random.default_rng(508).normal(0, .01, x.shape), 0, 1)
    c, _, e3 = decompose(adapter.model, noisy, black)

    def regions(maps):
        return maps.reshape(-1, 2, 14, 2, 14).sum(axis=(2, 4)).reshape(-1, 4)

    def top(maps):
        return np.argmax(abs(regions(maps)), axis=1)

    demo = explain_image(adapter, rows[0].tolist())
    if (not np.allclose(list(demo["quadrant_changes"].values()), regions(a)[0])
            or not np.array_equal(a, decompose(adapter.model, x, black)[0])):
        raise ValueError("single and batch explanations disagree")
    # Test signed regional contributions against actual region deletion.
    edited = x.reshape(-1, 28, 28).copy()
    delta = adapter.model.decision_function(x)
    for k in range(4):
        i, j = divmod(k, 2)
        edited[top(a) == k, i*14:(i+1)*14, j*14:(j+1)*14] = 0
    observed = delta-adapter.model.decision_function(edited.reshape(-1, 784))
    residual = float(np.max(np.abs(observed-regions(a)[np.arange(len(x)), top(a)])))
    if not residual < 1e-9:
        raise ValueError("regional deletion disagrees")
    return dict(id=16, sha256=row["sha256"], archive=digest, n=len(rows), independent=False,
                seed=508, max_reconstruction_error=max(e1, e2, e3), repeat_equal=True,
                max_region_deletion_error=residual,
                different_top_with_training_mean=int(sum(top(a) != top(b))),
                different_top_under_noise=int(sum(top(a) != top(c))),
                mean_abs_quadrant_changes=np.abs(regions(a)).mean(0).tolist())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("--out", type=Path, default=OUT/"pixel_explanation.json")
    args = parser.parse_args()
    result = run(args.archive)
    with args.out.open("x") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")
