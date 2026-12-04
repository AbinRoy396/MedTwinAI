"""Re-evaluate saved Phase 22 tabular checkpoints without fitting or training."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import joblib
import numpy as np
import torch

from scripts.phase19_imaging import cxr_parts, ecg_parts, network
from scripts.phase19_tabular import measure
from scripts.phase22_tabular import load_task, metrics, split_task


RUN_FILES = {
    "ckd": "phase22_ckd_run.json",
    "diabetes_529": "phase22_diabetes_run.json",
    "liver": "phase22_liver_run.json",
}
IMAGING_RUN_FILES = {
    "ecg": "phase22_ecg_run.json",
    "cxr": "phase22_cxr_run.json",
}


def assert_close_metrics(expected, actual):
    mismatches = {}
    for key, expected_value in expected.items():
        actual_value = actual[key]
        if isinstance(expected_value, list):
            matches = expected_value == actual_value
        elif isinstance(expected_value, (int, float)):
            matches = np.isclose(expected_value, actual_value, rtol=0, atol=1e-8)
        else:
            matches = expected_value == actual_value
        if not matches:
            mismatches[key] = {"logged": expected_value, "reproduced": actual_value}
    return mismatches


def validate(task, data_dir, artifacts_dir, metrics_dir):
    run = json.loads((metrics_dir / RUN_FILES[task]).read_text(encoding="utf-8-sig"))
    frame, features, dataset, groups = load_task(task, data_dir)
    if dataset["sha256"] != run["dataset"]["sha256"]:
        raise ValueError(f"{task}: source dataset checksum differs from the run record")
    train, _, test = split_task(task, frame, features, groups)
    artifact_path = artifacts_dir / Path(run["artifact"]).name
    artifact_hash = sha256(artifact_path.read_bytes()).hexdigest()
    if artifact_hash != run["artifact_sha256"]:
        raise ValueError(f"{task}: artifact checksum differs from the run record")
    artifact = joblib.load(artifact_path)
    if artifact["task"] != task or artifact["feature_order"] != features:
        raise ValueError(f"{task}: artifact task or ordered feature contract mismatch")
    labels = frame["target"].astype(int)
    test_frame = frame.iloc[test]
    if artifact["missingness_only"]:
        inputs = test_frame[features].isna().astype(float)
    else:
        inputs = test_frame[artifact["feature_order"]]
    probabilities = np.asarray(artifact["estimator"].predict_proba(inputs), dtype=float)
    if probabilities.shape != (len(test), 2) or not np.isfinite(probabilities).all():
        raise ValueError(f"{task}: artifact output shape or finiteness check failed")
    if ((probabilities < 0) | (probabilities > 1)).any():
        raise ValueError(f"{task}: artifact probabilities outside [0, 1]")
    reproduced = metrics(labels.iloc[test], probabilities[:, 1], artifact["threshold"])
    mismatches = assert_close_metrics(run["test_metrics"], reproduced)
    return {
        "task": task,
        "artifact": str(artifact_path),
        "artifact_sha256": artifact_hash,
        "dataset": dataset["name"],
        "dataset_sha256": dataset["sha256"],
        "split_method": run["split"]["method"],
        "train_count": len(train),
        "test_count": len(test),
        "feature_count": len(features),
        "feature_contract_matches": True,
        "probability_output_shape": list(probabilities.shape),
        "finite_and_bounded_probabilities": True,
        "logged_test_metrics": run["test_metrics"],
        "reproduced_test_metrics": reproduced,
        "metrics_match_run_log": not mismatches,
        "mismatches": mismatches,
        "training_performed": False,
    }


def validate_imaging(task, source, artifacts_dir, metrics_dir):
    run = json.loads((metrics_dir / IMAGING_RUN_FILES[task]).read_text(encoding="utf-8-sig"))
    artifact_path = artifacts_dir / f"phase22_{task}.pt"
    source_hash = sha256(source.read_bytes()).hexdigest()
    artifact_hash = sha256(artifact_path.read_bytes()).hexdigest()
    if source_hash != run["input_sha256"] or artifact_hash != run["checkpoint_sha256"]:
        raise ValueError(f"{task}: source or checkpoint checksum differs from the run record")
    with np.load(source, allow_pickle=False) as archive:
        parts, exclusions = (
            cxr_parts(archive) if task == "cxr" else ecg_parts(archive)
        )
    if exclusions != run["excluded"]:
        raise ValueError(f"{task}: filtered split counts differ from the run record")
    model = network(task)
    state = torch.load(artifact_path, map_location="cpu", weights_only=True)
    model.load_state_dict(state, strict=True)
    model.eval()
    values, labels = parts["test"]
    with torch.inference_mode():
        probabilities = np.concatenate([
            model(torch.from_numpy(batch)).sigmoid().cpu().numpy().reshape(-1)
            for batch in np.array_split(values, max(1, (len(values) + 63) // 64))
        ])
    if probabilities.shape != (len(labels),) or not np.isfinite(probabilities).all():
        raise ValueError(f"{task}: strict-loaded model returned invalid scores")
    if ((probabilities < 0) | (probabilities > 1)).any():
        raise ValueError(f"{task}: model scores outside [0, 1]")
    reproduced = measure(labels, probabilities, 0.5)
    mismatches = assert_close_metrics(run["test"], reproduced)
    return {
        "task": task,
        "artifact": str(artifact_path),
        "artifact_sha256": artifact_hash,
        "input_sha256": source_hash,
        "historical_training_device": run["device"],
        "verification_inference_device": "cpu",
        "state_dict_strict_load": True,
        "test_count": len(labels),
        "input_shape_per_sample": list(values.shape[1:]),
        "finite_and_bounded_scores": True,
        "logged_test_metrics": run["test"],
        "reproduced_test_metrics": reproduced,
        "metrics_match_run_log": not mismatches,
        "mismatches": mismatches,
        "training_performed": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase19-data", type=Path, required=True)
    parser.add_argument("--phase21-data", type=Path, required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    parser.add_argument("--metrics", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = [
        validate("ckd", args.phase19_data, args.artifacts, args.metrics),
        validate("diabetes_529", args.phase21_data, args.artifacts, args.metrics),
        validate("liver", args.phase19_data, args.artifacts, args.metrics),
        validate_imaging(
            "ecg", args.phase19_data / "ptbxl" / "benchmark-subset-v1.npz",
            args.artifacts, args.metrics,
        ),
        validate_imaging(
            "cxr", args.phase19_data / "pneumoniamnist.npz",
            args.artifacts, args.metrics,
        ),
    ]
    report = {
        "validation_only": True,
        "training_performed": False,
        "models": rows,
        "all_metrics_match": all(row["metrics_match_run_log"] for row in rows),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
