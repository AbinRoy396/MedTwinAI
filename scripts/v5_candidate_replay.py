"""Verify archived tabular candidates on synthetic rows after checking their digests."""

import argparse
from importlib.metadata import version
import json
from pathlib import Path
import warnings

import numpy as np
import pandas as pd
from sklearn.exceptions import InconsistentVersionWarning

from ai.model_artifacts import load_verified_joblib
from ai.research_binary_contract import binary_score, checked_threshold
from scripts.v5_candidate_registry import build


def replay(row, path):
    with warnings.catch_warnings():
        warnings.simplefilter("error", InconsistentVersionWarning)
        artifact = load_verified_joblib(path, deployment_digest=row["artifact_sha256"])
    features = artifact["features"]
    estimator = artifact["model"]
    threshold = checked_threshold(estimator.classes_, artifact["threshold"])
    if (threshold != row["threshold"] or not features or len(set(features)) != len(features)
            or estimator.n_features_in_ != len(features)):
        raise ValueError("Artifact feature or threshold contract mismatch")
    fixture = np.zeros((2, len(features)))
    if hasattr(estimator, "feature_names_in_"):
        if list(estimator.feature_names_in_) != list(features):
            raise ValueError("Fitted feature order mismatch")
        fixture = pd.DataFrame(fixture, columns=features)
    scores = estimator.predict_proba(fixture)
    if scores.shape != (2, 2) or not np.array_equal(scores, estimator.predict_proba(fixture)):
        raise ValueError("Synthetic output failed replay")
    for score in scores:
        binary_score(score.reshape(1, 2))
    return {"artifact_version": artifact["version"], "features": features, "threshold": threshold,
            "class_order": [0, 1], "preprocessing": [type(step).__name__ for _, step in estimator.steps[:-1]]
            if hasattr(estimator, "steps") else []}


def run(roots):
    results = []
    for row in build():
        name = row["name"]
        if not name.startswith(("v164_", "v17_")):
            continue
        paths = [root/row["artifact"] for root in roots]
        matches = [path for path in paths if path.is_file() and not path.is_symlink() and path.resolve().parent in roots]
        if len(matches) != 1:
            raise ValueError("Expected exactly one explicitly supplied archived artifact")
        results.append({"name": name, "sha256": row["artifact_sha256"], **replay(row, matches[0])})
    return {"environment": {p: version(p) for p in ("numpy", "scikit-learn", "joblib")},
            "synthetic_only": True, "clinical": False, "results": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-root", action="append", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    result = run([path.resolve(strict=True) for path in args.artifact_root])
    with args.out.open("x", encoding="utf-8") as outfile:
        json.dump(result, outfile, indent=2, allow_nan=False)
