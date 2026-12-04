"""Offline classification of self-reported prior stroke in NHANES 2017-2018."""
from hashlib import sha256
import json
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.utils.class_weight import compute_sample_weight
from threadpoolctl import threadpool_limits

from scripts.phase25_train_sepsis import ROOT, SEED, metrics, threshold_from_validation

ID = "SEQN"
TARGET = "MCQ160F"
NUM = ["RIDAGEYR", "BMXBMI"]
CAT = ["RIAGENDR", "BPQ020"]
VERSION = "stroke_status_research_v1"
SOURCES = {"MCQ_J": [TARGET], "DEMO_J": ["RIDAGEYR", "RIAGENDR"], "BMX_J": ["BMXBMI"], "BPQ_J": ["BPQ020"]}


def joined(root):
    source = root / "data/stroke"
    frame, manifest = None, {}
    for name, columns in SOURCES.items():
        path = source / f"{name}.xpt"
        digest = sha256(path.read_bytes()).hexdigest()
        incoming = pd.read_sas(path, format="xport")[[ID, *columns]]
        if incoming[ID].isna().any() or incoming[ID].duplicated().any():
            raise ValueError("duplicate_or_missing_respondent_identifier")
        manifest[name] = {"sha256": digest, "bytes": path.stat().st_size, "component_rows": len(incoming)}
        frame = incoming if frame is None else frame.merge(incoming, on=ID, how="left", validate="one_to_one")
    frame = frame.loc[frame[TARGET].isin([1, 2]) & (frame["RIDAGEYR"] >= 20)].copy()
    frame["target"] = (frame.pop(TARGET) == 1).astype(int)
    frame["BPQ020"] = frame["BPQ020"].where(frame["BPQ020"].isin([1, 2]))
    return frame, manifest


def partitions(frame):
    inputs = frame[NUM + CAT]
    groups = pd.util.hash_pandas_object(inputs, index=False)
    folds = list(StratifiedGroupKFold(n_splits=7, random_state=SEED, shuffle=True).split(
        inputs, frame.target, groups))
    test, val = folds[0][1], folds[1][1]
    train = np.setdiff1d(np.arange(len(frame)), np.r_[test, val])
    split = {"train": train, "validation": val, "test": test}
    if any(frame.iloc[idx].target.nunique() != 2 for idx in split.values()):
        raise ValueError("a_partition_lacks_one_outcome_class")
    return split, int(groups.duplicated().sum())


def run(root):
    start = perf_counter()
    frame, downloaded = joined(root)
    split, duplicates = partitions(frame)
    (root / "manifests/stroke-status-files.json").write_text(json.dumps(downloaded, indent=2), encoding="utf-8")
    (root / "manifests/stroke-status-splits.json").write_text(json.dumps({
        key: frame.iloc[ids][ID].astype(int).tolist() for key, ids in split.items()
    }), encoding="utf-8")
    joined_features = frame[NUM + CAT]
    x, y = joined_features.iloc[split["train"]], frame.target.iloc[split["train"]]
    vx, vy = joined_features.iloc[split["validation"]], frame.target.iloc[split["validation"]]
    tx, ty = joined_features.iloc[split["test"]], frame.target.iloc[split["test"]]
    pre = ColumnTransformer([
        ("numeric", make_pipeline(SimpleImputer(add_indicator=True), StandardScaler()), NUM),
        ("categorical", make_pipeline(SimpleImputer(strategy="most_frequent"), OneHotEncoder(
            handle_unknown="ignore", sparse_output=False,
        )), CAT),
    ])
    classifiers = {
        "logistic_balanced": LogisticRegression(class_weight="balanced", random_state=SEED),
        "forest_balanced": RandomForestClassifier(n_estimators=150, min_samples_leaf=12,
                                                   class_weight="balanced", n_jobs=2, random_state=SEED),
        "hist_gradient_boosting": HistGradientBoostingClassifier(max_iter=60, max_leaf_nodes=8,
                                                                 early_stopping=False, random_state=SEED),
    }
    fitted, validation, thresholds, times = {}, {}, {}, {}
    with threadpool_limits(limits=2):
        for name, clf in classifiers.items():
            clock = perf_counter()
            model = make_pipeline(clone(pre), clf)
            extra = {"histgradientboostingclassifier__sample_weight": compute_sample_weight("balanced", y)
                     } if name.startswith("hist") else {}
            model.fit(x, y, **extra)
            scores = model.predict_proba(vx)[:, 1]
            thresholds[name] = float(threshold_from_validation(vy, scores))
            validation[name] = metrics(vy, scores, thresholds[name])
            fitted[name] = model
            times[name] = perf_counter() - clock
        chosen = max(validation, key=lambda name: validation[name]["auprc"])
        scores = fitted[chosen].predict_proba(tx)[:, 1]
        quality = metrics(ty, scores, thresholds[chosen], calibration=True)
    artifact = root / "artifacts/stroke_status" / f"{VERSION}.joblib"
    joblib.dump({"version": VERSION, "feature_order": NUM + CAT, "threshold": thresholds[chosen],
                 "model": fitted[chosen]}, artifact)
    replay = artifact.with_name("replay.npz")
    np.savez_compressed(replay, inputs=tx.to_numpy(), expected=scores)
    report = {"version": VERSION, "seed": SEED, "features": NUM + CAT, "target": TARGET,
              "candidate_fit_seconds": times, "selected": chosen, "threshold": thresholds[chosen],
              "validation": validation, "held_out": quality,
              "partitions": {key: {"n": len(ids), "positives": int(frame.iloc[ids].target.sum())}
                             for key, ids in split.items()}, "files": downloaded,
              "exact_profile_repeats": duplicates, "missing_features": joined_features.isna().sum().to_dict(),
              "artifact_sha256": sha256(artifact.read_bytes()).hexdigest(), "replay_sha256": sha256(replay.read_bytes()).hexdigest(),
              "wall_seconds": perf_counter() - start}
    (root / "metrics/stroke-status.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def verify(root, digest):
    from ai.model_artifacts import load_verified_joblib
    path = root / "artifacts/stroke_status" / f"{VERSION}.joblib"
    payload = load_verified_joblib(path, deployment_digest=digest)
    metadata = json.loads((root / "metrics/stroke-status.json").read_text(encoding="utf-8"))
    assert payload["version"] == VERSION and payload["feature_order"] == NUM + CAT
    replay_file = path.with_name("replay.npz")
    if sha256(replay_file.read_bytes()).hexdigest() != metadata["replay_sha256"]:
        raise ValueError("replay_checksum_mismatch")
    with np.load(replay_file, allow_pickle=False) as replay:
        scores = payload["model"].predict_proba(pd.DataFrame(replay["inputs"], columns=NUM + CAT))[:, 1]
        np.testing.assert_allclose(scores, replay["expected"], rtol=0, atol=1e-12)
    return {"verified": True, "rows": len(scores), "artifact_sha256": digest}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-sha256")
    args = parser.parse_args()
    print(json.dumps(verify(ROOT, args.verify_sha256) if args.verify_sha256 else run(ROOT), indent=2))
