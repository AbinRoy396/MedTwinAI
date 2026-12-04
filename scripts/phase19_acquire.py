"""Fetch only the preapproved, size-limited public Phase 19 datasets."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import urlopen

from ai.model_artifacts import MODEL_ROOT
from ai.train_public_diseases import CKD_URL, LIVER_URL, PNEUMONIA_URL

SOURCES = {
    "ckd": ("ckd.csv", CKD_URL, 100_000),
    "liver_disease": ("ilpd.csv", LIVER_URL, 100_000),
    "pneumonia": ("pneumoniamnist.npz", PNEUMONIA_URL, 6_000_000),
}


def acquire(root):
    if root.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
        raise ValueError("Dataset destination must be outside the repository.")
    root.mkdir(parents=True, exist_ok=True)
    release = json.loads((MODEL_ROOT / "public_disease_metrics.json").read_text(encoding="utf-8"))
    results = []
    for name, (filename, url, limit) in SOURCES.items():
        destination = root / filename
        if destination.exists():
            with destination.open("rb") as stream:
                content = stream.read(limit + 1)
        else:
            with urlopen(url, timeout=35) as stream:
                content = stream.read(limit + 1)
        checksum = sha256(content).hexdigest()
        if len(content) > limit or checksum != release[name]["dataset_version"]:
            raise ValueError(f"{name}: size or release checksum mismatch")
        if not destination.exists():
            with destination.open("xb") as stream:
                stream.write(content)
        results.append({"name": name, "url": url, "bytes": len(content),
                        "sha256": checksum, "path": str(destination)})
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    print(json.dumps(acquire(parser.parse_args().destination), indent=2))
