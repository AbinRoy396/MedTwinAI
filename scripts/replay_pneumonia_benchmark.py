"""Replay the checksum-pinned PneumoniaMNIST release and screen near duplicates."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from urllib.request import urlopen

import numpy as np
from PIL import Image
from sklearn.metrics import (accuracy_score, average_precision_score, brier_score_loss,
                             confusion_matrix, f1_score, precision_score, roc_auc_score)

from ai.model_artifacts import MODEL_ROOT, load_verified_joblib
from ai.train_public_diseases import PNEUMONIA_URL


def difference_hash(image):
    pixels = np.array(Image.fromarray(image).resize((9, 8), Image.Resampling.LANCZOS))
    return int.from_bytes(np.packbits(pixels[:, 1:] > pixels[:, :-1]).tobytes(), "big")


def main(local=None, output=None):
    report = json.loads((MODEL_ROOT / "public_disease_metrics.json").read_text(encoding="utf-8"))["pneumonia"]
    stream = local.open("rb") if local else urlopen(PNEUMONIA_URL, timeout=30)
    with stream:
        content = stream.read(6_000_001)
    digest = sha256(content).hexdigest()
    if len(content) > 6_000_000 or digest != report["dataset_version"]:
        raise ValueError("PneumoniaMNIST does not match the pinned release.")
    with np.load(BytesIO(content), allow_pickle=False) as archive:
        train = archive["train_images"]
        test = archive["test_images"]
        labels = archive["test_labels"].ravel()
    originals = {image.tobytes() for image in train}
    keep = np.array([image.tobytes() not in originals for image in test])
    if keep.sum() != report["split"]["evaluation_rows"]:
        raise ValueError("PneumoniaMNIST holdout differs from the release.")
    train_hashes = set(map(difference_hash, train))
    possible_overlaps = sum(
        any((test_hash ^ train_hash).bit_count() <= 2 for train_hash in train_hashes)
        for test_hash in map(difference_hash, test[keep])
    )
    artifact = load_verified_joblib(MODEL_ROOT / "pneumonia_public.joblib")
    truth = labels[keep]
    scores = artifact["model"].predict_proba(test[keep].reshape(-1, 784) / 255)[:, 1]
    predicted = scores >= artifact["threshold"]
    tn, fp, fn, tp = confusion_matrix(truth, predicted, labels=[0, 1]).ravel().tolist()
    result = {
        "source": PNEUMONIA_URL, "sha256": digest, "evaluated_rows": int(keep.sum()),
        "exact_training_image_matches_removed": int((~keep).sum()),
        "remaining_test_images_with_hash_distance_at_most_two": possible_overlaps,
        "accuracy": accuracy_score(truth, predicted), "precision": precision_score(truth, predicted),
        "specificity": tn/(tn+fp), "sensitivity": tp/(tp+fn), "f1": f1_score(truth, predicted),
        "auroc": roc_auc_score(truth, scores), "auprc_average_precision": average_precision_score(truth, scores),
        "brier": brier_score_loss(truth, scores), "confusion_matrix": [[tn, fp], [fn, tp]],
    }
    text = json.dumps(result, indent=2)
    if output:
        Path(output).write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    main(args.local, args.output)
