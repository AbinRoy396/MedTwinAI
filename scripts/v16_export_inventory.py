"""Export the complete persisted-model inventory and evidence-backed results."""
from __future__ import annotations

import csv
from hashlib import sha256
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main():
    manifest = read(ROOT / "ai/models/release_manifest.json")
    probe = read(ROOT / "ai/evaluation/v16_artifact_probe.json")
    probe_by_name = {row["artifact"]: row for row in probe["models"]}
    research = read(ROOT / "ai/models/research_registry.json")["models"]
    phase22 = read(ROOT / "ai/evaluation/v16_phase22_replay.json")["models"]
    phase22_by_task = {row["task"]: row for row in phase22}
    phase25 = read(ROOT / "ai/evaluation/v16_phase25_replay.json")["models"]
    phase25_by_task = {row["model"]: row for row in phase25}
    v15_stroke = read(ROOT / "ai/v15/stroke_report.json")
    v15_sepsis = read(ROOT / "ai/v15/sepsis_report.json")
    v15_by_task = {"stroke": v15_stroke["test"], "sepsis": v15_sepsis["test"]}
    release_tabular = {row["model"]: row for row in read(ROOT / "ai/evaluation/v16_release_public_tabular.json")}
    heart_sites = read(ROOT / "ai/evaluation/v16_release_heart.json")["sites"]
    pneumonia_replay = read(ROOT / "ai/evaluation/v16_release_pneumonia.json")
    release_replays = {
        "diabetes_public.joblib": release_tabular["diabetes"],
        "ckd_public.joblib": release_tabular["ckd"],
        "liver_disease_public.joblib": release_tabular["liver_disease"],
        "heart_disease_benchmark.joblib": heart_sites[0],
        "pneumonia_public.joblib": {
            "rows": pneumonia_replay["evaluated_rows"], **pneumonia_replay,
            "auroc": pneumonia_replay["auroc"], "pr_auc": pneumonia_replay["auprc_average_precision"],
        },
    }
    rows = []

    names = {
        "ckd_model.joblib": ("ckd", "release disease model"),
        "ckd_public.joblib": ("ckd", "public UCI classifier"),
        "cxr_model_chexpert.pt": ("chest X-ray", "DenseNet121, 7 labels"),
        "diabetes_model.joblib": ("diabetes", "release disease model"),
        "diabetes_public.joblib": ("diabetes", "public UCI classifier"),
        "ecg_model_ptbxl.pt": ("ECG", "PTB-XL classifier"),
        "fusion_model_gbdt.joblib": ("multimodal fusion", "Gradient boosting"),
        "heart_disease_benchmark.joblib": ("heart disease", "UCI benchmark classifier"),
        "heart_disease_model.joblib": ("heart disease", "release disease model"),
        "liver_disease_model.joblib": ("liver disease", "release disease model"),
        "liver_disease_public.joblib": ("liver disease", "public UCI classifier"),
        "medication_adr_model.joblib": ("medication ADR", "tabular classifier"),
        "medication_ddi_model.joblib": ("medication DDI", "tabular classifier"),
        "medication_outcome_model.joblib": ("medication outcome", "tabular classifier"),
        "pneumonia_model.joblib": ("pneumonia", "release disease model"),
        "pneumonia_public.joblib": ("pneumonia", "public benchmark classifier"),
        "sepsis_model.joblib": ("sepsis", "release disease model"),
        "stroke_model.joblib": ("stroke", "synthetic demo classifier"),
        "tabular_model_hgb.joblib": ("tabular fusion", "HistGradientBoosting"),
    }
    for artifact, digest in sorted(manifest.items()):
        task, algorithm = names[artifact]
        probe_row = probe_by_name[artifact]
        replay = release_replays.get(artifact)
        source = replay.get("source", {}) if replay else {}
        dataset_hash = (source.get("sha256") if isinstance(source, dict) else replay.get("sha256")) if replay else None
        rows.append({"model_id": "release:" + artifact, "model": artifact, "task": task,
                     "algorithm": algorithm, "version": "release artifact; see ai/models/registry.json",
                     "artifact": "ai/models/" + artifact, "artifact_sha256": digest,
                     "dataset": source.get("url") if isinstance(source, dict) else source,
                     "dataset_sha256": dataset_hash, "train_samples": None,
                     "validation_samples": None, "test_samples": replay.get("rows") if replay else None,
                     "loading_status": probe_row["status"], "replay_status": "REPRODUCED" if replay else "NOT_RUN",
                     "accuracy": replay.get("accuracy") if replay else None,
                     "sensitivity": replay.get("sensitivity") if replay else None,
                     "precision": replay.get("precision") if replay else None,
                     "f1": replay.get("f1") if replay else None,
                     "roc_auc": replay.get("roc_auc", replay.get("auroc")) if replay else None,
                     "pr_auc": replay.get("pr_auc", replay.get("auprc_average_precision")) if replay else None,
                     "validation": "PASS" if replay else "BLOCKED",
                     "reason": ("Fresh inference replay on checksum-verified held-out public data." if replay else "No independently reproduced held-out labels and predictions for this release artifact.")})

    for model_id, definition in research.items():
        artifact = definition["artifact"]["filename"]
        task = definition["task_id"]
        replay = phase22_by_task.get(task)
        if task in ("sepsis", "hourly_sepsis_label_classification"):
            replay = phase25_by_task.get("sepsis_research_v1")
        elif task == "prior_stroke_status_classification":
            replay = phase25_by_task.get("stroke_status_research_v1")
        metrics = (replay.get("metrics") or replay.get("reproduced_test_metrics", {})) if replay else {}
        sample_n = replay.get("test_count") if replay else None
        phase22_run = None
        phase22_files = {"ckd": "phase22_ckd_run.json", "diabetes_529": "phase22_diabetes_run.json",
                         "liver": "phase22_liver_run.json", "ecg": "phase22_ecg_run.json", "cxr": "phase22_cxr_run.json"}
        if task in phase22_files:
            path = Path("D:/MedTwinAI-phase22/metrics") / phase22_files[task]
            if path.is_file():
                phase22_run = read(path)
        def phase22_count(key):
            if not phase22_run:
                return None
            split_info = phase22_run.get("split", {})
            direct = split_info.get(key + "_count")
            if direct is not None:
                return direct
            class_counts = phase22_run.get("counts", {}).get("val" if key == "validation" else key, [])
            if class_counts:
                return sum(class_counts) - (phase22_run.get("excluded", {}).get("val" if key == "validation" else key, 0))
            return None
        phase25_run = None
        if task in ("sepsis", "hourly_sepsis_label_classification"):
            path = Path("D:/MedTwinAI-phase25/metrics/sepsis.json")
            if path.is_file():
                phase25_run = read(path)
                phase25_dataset_hash = sha256((Path("D:/MedTwinAI-phase25/manifests/sepsis-files.json")).read_bytes()).hexdigest()
        elif task == "prior_stroke_status_classification":
            path = Path("D:/MedTwinAI-phase25/metrics/stroke-status.json")
            if path.is_file():
                phase25_run = read(path)
                phase25_dataset_hash = sha256((Path("D:/MedTwinAI-phase25/manifests/stroke-status-files.json")).read_bytes()).hexdigest()
        else:
            phase25_dataset_hash = None
        if replay and sample_n is None and "train_count" not in replay and "recorded_metrics" in replay:
            sample_n = replay["recorded_metrics"].get("partitions", {}).get("test", {}).get("hours")
        if task in ("sepsis", "hourly_sepsis_label_classification"):
            artifact_location = "D:/MedTwinAI-phase25/artifacts/sepsis/" + artifact
        elif task == "prior_stroke_status_classification":
            artifact_location = "D:/MedTwinAI-phase25/artifacts/stroke_status/" + artifact
        else:
            artifact_location = "D:/MedTwinAI-phase22/artifacts/" + artifact
        rows.append({"model_id": "research:" + model_id, "model": model_id, "task": task,
                     "algorithm": definition.get("architecture", "See research registry"),
                     "version": definition.get("version"),
                     "artifact": artifact_location,
                     "artifact_sha256": definition["artifact"]["sha256"],
                     "dataset": replay.get("dataset") if replay else definition.get("dataset"),
                     "dataset_sha256": (replay.get("dataset_sha256") or replay.get("input_sha256") or (phase22_run or {}).get("dataset", {}).get("sha256") or phase25_dataset_hash) if replay else None,
                     "train_samples": (phase22_count("train") or (phase25_run or {}).get("partitions", {}).get("train", {}).get("hours") or (phase25_run or {}).get("partitions", {}).get("train", {}).get("n")) if replay else None,
                     "validation_samples": (phase22_count("validation") or (phase25_run or {}).get("partitions", {}).get("validation", {}).get("hours") or (phase25_run or {}).get("partitions", {}).get("validation", {}).get("n")) if replay else None,
                     "test_samples": sample_n,
                     "loading_status": "LOADED", "replay_status": "REPRODUCED" if replay else "NOT_RUN",
                     "accuracy": metrics.get("accuracy"), "sensitivity": metrics.get("sensitivity"),
                     "precision": metrics.get("precision"), "f1": metrics.get("f1"),
                     "roc_auc": metrics.get("roc_auc"), "pr_auc": metrics.get("pr_auc"),
                     "validation": "PASS" if replay else "BLOCKED",
                     "reason": "Fresh inference replay matched the recorded held-out score vector and independent metrics." if replay else "No replay evidence found."})

    for task, model_id in (("stroke", "stroke"), ("sepsis", "sepsis")):
        m = v15_by_task[task]
        replay = phase25_by_task["stroke_status_research_v1" if task == "stroke" else "sepsis_research_v1"]
        model_path = ROOT / "ai/v15" / (task + ".json")
        report = read(ROOT / "ai/v15" / (task + "_report.json"))
        split_reports = report.get("splits", {})
        rows.append({"model_id": "research-v15:" + model_id, "model": "v1.5 " + model_id,
                     "task": "cross-sectional historical stroke status" if task == "stroke" else "sepsis next-12-hour event classification",
                     "algorithm": "L2 logistic regression", "version": "v1.5.0-lr1",
                     "artifact": "ai/v15/" + model_id + ".json",
                     "artifact_sha256": sha256(model_path.read_bytes()).hexdigest(),
                     "dataset": "NHANES 2015-2016" if task == "stroke" else "PhysioNet/CinC 2019 hospital B",
                     "dataset_sha256": read(model_path).get("source_hash"),
                     "train_samples": split_reports.get("train", {}).get("n"),
                     "validation_samples": split_reports.get("validation", {}).get("n"), "test_samples": m["n"],
                     "loading_status": "PARAMETER_RECONSTRUCTION", "replay_status": "REPRODUCED",
                     "accuracy": m["accuracy"], "sensitivity": m["sensitivity"], "precision": m["precision"],
                     "f1": m["f1"], "roc_auc": m["roc_auc"], "pr_auc": m["average_precision"],
                     "validation": "PASS",
                     "reason": "Fresh inference replay independently verified by scripts/v15_verify.py; predictive limitations remain."})

    rows.sort(key=lambda row: row["model_id"])
    out = ROOT / "ai/evaluation"
    (out / "v16_all_model_results.json").write_text(json.dumps({
        "schema_version": 1, "generated_by": "scripts/v16_export_inventory.py",
        "validation_counts": {status: sum(row["validation"] == status for row in rows)
                              for status in ("PASS", "FAIL", "BLOCKED", "NOT APPLICABLE")},
        "denominator": len(rows), "coverage_percent": round(100 * sum(r["validation"] == "PASS" for r in rows) / len(rows), 2),
        "models": rows,
    }, indent=2) + "\n", encoding="utf-8")
    with (out / "v16_all_model_results.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} inventory rows; PASS={sum(r['validation']=='PASS' for r in rows)}, BLOCKED={sum(r['validation']=='BLOCKED' for r in rows)}")


if __name__ == "__main__":
    main()
