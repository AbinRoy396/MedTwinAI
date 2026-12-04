"""Fit, select, evaluate and package a patient-split sepsis research baseline."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter
import warnings

import joblib
import numpy as np
import sklearn
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, brier_score_loss,
                             confusion_matrix, f1_score, precision_score, roc_auc_score, roc_curve)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.utils.class_weight import compute_sample_weight
from threadpoolctl import threadpool_limits

from ai.phase25_sepsis import FEATURES, MAX_HOURS, MEASUREMENTS, WINDOW, parse_record

ROOT = Path("D:/MedTwinAI-phase25")
SEED = 2507
VERSION = "sepsis_research_v1"


def split_records(records):
    if not records or len({row.patient for row in records}) != len(records):
        raise ValueError("empty_or_duplicate_record_groups")
    if len({row.payload_digest for row in records}) != len(records):
        raise ValueError("duplicate_record_bytes")
    indices = np.arange(len(records))
    strata = np.array([f"{row.site}:{int(row.target.any())}" for row in records])
    dev, test = train_test_split(indices, test_size=.15, random_state=SEED, stratify=strata)
    train, val = train_test_split(dev, test_size=3/17, random_state=SEED, stratify=strata[dev])
    return {name: [records[i] for i in ids] for name, ids in (("train", train), ("validation", val), ("test", test))}


def combine(rows):
    return np.concatenate([row.features for row in rows]), np.concatenate([row.target for row in rows])


def threshold_from_validation(y, scores):
    fpr, tpr, thresholds = roc_curve(y, scores, drop_intermediate=False)
    allowed = (fpr <= .15) & np.isfinite(thresholds)
    if not allowed.any():
        return float(np.nextafter(np.max(scores), np.inf))
    return max(zip(tpr[allowed], -fpr[allowed], thresholds[allowed]))[2]


def metrics(y, scores, threshold, *, calibration=False):
    predictions = scores >= threshold
    tn, fp, fn, tp = confusion_matrix(y, predictions, labels=[0, 1]).ravel().tolist()
    sensitivity, specificity = tp / (tp + fn), tn / (tn + fp)
    result = {"n": len(y), "positive_hours": int(y.sum()), "accuracy": accuracy_score(y, predictions),
              "balanced_accuracy": (sensitivity + specificity) / 2, "sensitivity": sensitivity,
              "specificity": specificity, "precision": precision_score(y, predictions, zero_division=0),
              "f1": f1_score(y, predictions), "auroc": roc_auc_score(y, scores),
              "auprc": average_precision_score(y, scores), "brier": brier_score_loss(y, scores),
              "confusion": [[tn, fp], [fn, tp]]}
    if calibration:
        p = np.clip(scores, 1e-6, 1 - 1e-6)
        diagnostic = LogisticRegression(penalty=None).fit(np.log(p / (1-p)).reshape(-1, 1), y)
        result["calibration_intercept"] = float(diagnostic.intercept_[0])
        result["calibration_slope"] = float(diagnostic.coef_[0, 0])
    return result


def confidence(rows, y, scores, threshold):
    positions = np.split(np.arange(len(y)), np.cumsum([len(row.target) for row in rows])[:-1])
    rng = np.random.default_rng(SEED)
    collected = []
    for _ in range(120):
        idx = np.concatenate([positions[i] for i in rng.integers(0, len(rows), len(rows))])
        if np.unique(y[idx]).size == 2:
            collected.append(metrics(y[idx], scores[idx], threshold))
    return {name: np.quantile([row[name] for row in collected], [.025, .975]).tolist()
            for name in ("auroc", "auprc", "sensitivity", "specificity", "balanced_accuracy")}


def load_records(root):
    files = json.loads((root / "manifests/sepsis-files.json").read_text(encoding="utf-8"))["records"]
    rows, excluded = [], Counter()
    seen = set()
    for row in files:
        content = (root / "data/sepsis" / row["file"]).read_bytes()
        digest = sha256(content).hexdigest()
        if digest != row["sha256"]:
            raise ValueError("dataset_checksum_mismatch")
        site, name = row["file"].split("/")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            try:
                record = parse_record(content, name, site[-1])
            except ValueError:
                excluded["invalid_record_schema_or_hours"] += 1
                continue
        if not len(record.target) or digest in seen:
            excluded["empty_window_or_duplicate_payload"] += 1
            continue
        seen.add(digest)
        rows.append(record)
    return rows, excluded


def run(root):
    start = perf_counter()
    records, excluded = load_records(root)
    split = split_records(records)
    x, y = combine(split["train"])
    xv, yv = combine(split["validation"])
    xt, yt = combine(split["test"])
    candidates = {
        "logistic_balanced": make_pipeline(SimpleImputer(keep_empty_features=True),
            StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=300, random_state=SEED)),
        "hist_gradient_boosting": HistGradientBoostingClassifier(max_iter=70, max_leaf_nodes=15,
                                                                 early_stopping=False, random_state=SEED),
    }
    validation, thresholds, times = {}, {}, {}
    with threadpool_limits(limits=2):
        for name, estimator in candidates.items():
            clock = perf_counter()
            options = {"sample_weight": compute_sample_weight("balanced", y)} if name.startswith("hist") else {}
            estimator.fit(x, y, **options)
            vs = estimator.predict_proba(xv)[:, 1]
            thresholds[name] = threshold_from_validation(yv, vs)
            validation[name] = metrics(yv, vs, thresholds[name])
            times[name] = perf_counter() - clock
        selected = max(validation, key=lambda name: validation[name]["auprc"])
        model = candidates[selected]
        threshold = float(thresholds[selected])
        scores = model.predict_proba(xt)[:, 1]
        final = metrics(yt, scores, threshold, calibration=True)
        intervals = confidence(split["test"], yt, scores, threshold)
    artifact = root / "artifacts/sepsis" / f"{VERSION}.joblib"
    joblib.dump({"version": VERSION, "feature_order": FEATURES, "threshold": threshold, "model": model}, artifact)
    checks = root / "artifacts/sepsis/replay.npz"
    np.savez_compressed(checks, inputs=xt, expected=scores)
    manifest = {name: [row.patient for row in subset] for name, subset in split.items()}
    (root / "manifests/sepsis-splits.json").write_text(json.dumps(manifest), encoding="utf-8")
    report = {"version": VERSION, "seed": SEED, "device": "CPU (2 worker threads)", "scikit_learn": sklearn.__version__,
              "window_hours": MAX_HOURS, "history_hours": WINDOW, "features": FEATURES,
              "source_measurements": MEASUREMENTS, "excluded": dict(excluded),
              "available_record_stats": {"patients": len(records), "rows": sum(row.source_rows for row in records),
                "source_positive_hours": sum(row.source_positive_hours for row in records),
                "source_positive_patients": sum(row.source_positive_hours > 0 for row in records),
                "measurement_missing_hours": dict(zip(MEASUREMENTS, map(int, np.sum(
                    [row.source_missing for row in records], axis=0))))},
              "partitions": {name: {"patients": len(subset), "positive_patients_in_48h": sum(bool(r.target.any()) for r in subset),
                                    "hours": sum(len(r.target) for r in subset),
                                    "positive_hours": sum(int(r.target.sum()) for r in subset)}
                             for name, subset in split.items()},
              "validation": validation, "thresholds": thresholds, "selected": selected, "threshold": threshold,
              "held_out": final, "group_bootstrap_95": intervals, "fit_seconds": times,
              "artifact_sha256": sha256(artifact.read_bytes()).hexdigest(),
              "replay_sha256": sha256(checks.read_bytes()).hexdigest(),
              "wall_seconds": perf_counter() - start}
    (root / "metrics/sepsis.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def verify(root, expected_digest):
    from ai.model_artifacts import load_verified_joblib
    artifact = root / "artifacts/sepsis" / f"{VERSION}.joblib"
    payload = load_verified_joblib(artifact, deployment_digest=expected_digest)
    if payload["version"] != VERSION or tuple(payload["feature_order"]) != FEATURES:
        raise ValueError("unsupported_version_or_features")
    metadata = json.loads((root / "metrics/sepsis.json").read_text(encoding="utf-8"))
    replay_path = artifact.with_name("replay.npz")
    if sha256(replay_path.read_bytes()).hexdigest() != metadata["replay_sha256"]:
        raise ValueError("replay_checksum_mismatch")
    with threadpool_limits(limits=2), np.load(replay_path, allow_pickle=False) as replay:
        scores = payload["model"].predict_proba(replay["inputs"])[:, 1]
        if not np.isfinite(scores).all():
            raise ValueError("nonfinite_replay_scores")
        np.testing.assert_allclose(scores, replay["expected"], rtol=0, atol=1e-12)
    return {"verified": True, "rows": len(scores), "artifact_sha256": expected_digest}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-sha256")
    args = parser.parse_args()
    print(json.dumps(verify(ROOT, args.verify_sha256) if args.verify_sha256 else run(ROOT), indent=2))
