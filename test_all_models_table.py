"""Replay MedTwinAI release and research cohorts without writing model artifacts."""
import argparse
import csv
import json
import os
import platform
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from itertools import combinations
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import pandas as pd
import sklearn
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from sklearn.base import clone
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from threadpoolctl import threadpool_limits

from ai.model_artifacts import MODEL_ROOT, load_verified_joblib
from ai.train_all_diseases import synthetic_sepsis_data, synthetic_stroke_data
from ai.train_heart_benchmark import FEATURES, exclude_training_matches, load_site
from ai.train_public_diseases import PIMA_URL, diabetes, exclusion_counts, kidney, liver
from scripts import phase25_train_sepsis as sepsis25, phase25_train_stroke_status as stroke25
from scripts.replay_pneumonia_benchmark import difference_hash

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "ai/evaluation"
PREFIX = "MedTwinAI"
NA = "N/A — Not Reproducible"
PUBLIC = MODEL_ROOT / "public_disease_metrics.json"
HEART = MODEL_ROOT / "heart_disease_benchmark_metrics.json"
LEGACY = MODEL_ROOT / "all_metrics.json"
METRICS = ["Samples", "Accuracy", "Macro Precision", "Macro Recall", "Macro F1",
           "Weighted F1", "Positive Precision", "Positive Recall", "Positive F1", "ROC-AUC"]
MODELS = [
    ("CKD", "chronic-kidney-disease", "ckd", "UCI CKD"),
    ("Diabetes", "diabetes", "diabetes", "OpenML Pima Indians Diabetes"),
    ("Heart Disease", "heart-disease", "heart", "UCI Heart Disease"),
    ("Liver Disease", "liver-disease", "liver_disease", "UCI ILPD"),
    ("Pneumonia", "pneumonia", "pneumonia", "PneumoniaMNIST pediatric chest X-rays"),
    ("Sepsis", "sepsis", "sepsis", "Seeded synthetic demo rows"),
    ("Stroke", "stroke-risk", "stroke", "Seeded synthetic demo rows"),
]


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def disjoint(*groups):
    require(all(not (set(a) & set(b)) for a, b in combinations(groups, 2)),
            "Partition overlap detected")


def rates(actual, predicted, auc):
    matrix = confusion_matrix(actual, predicted, labels=[0, 1])
    precision, recall, f1, support = precision_recall_fscore_support(
        actual, predicted, labels=[0, 1], zero_division=0)
    require(matrix.sum() == len(actual), "Confusion matrix count differs")
    return dict(zip(METRICS, [len(actual), accuracy_score(actual, predicted),
                precision.mean(), recall.mean(), f1.mean(), np.average(f1, weights=support),
                precision[1], recall[1], f1[1], auc])) | {"Confusion matrix": json.dumps(matrix.tolist())}


def from_matrix(matrix, auc=None):
    counts = np.asarray(matrix).ravel()
    require(len(counts) == 4 and (counts >= 0).all() and (counts == counts.astype(int)).all()
            and counts.sum() > 0, "Invalid binary confusion matrix")
    return rates(np.repeat([0, 0, 1, 1], counts), np.repeat([0, 1, 0, 1], counts), auc)


def reconcile(result, saved):
    checks = {"Accuracy": ("accuracy",), "Positive F1": ("f1",),
              "Positive Recall": ("recall", "sensitivity"), "Positive Precision": ("precision",),
              "Samples": ("n", "rows"), "ROC-AUC": ("roc_auc", "auroc", "auc")}
    differences = []
    for field, keys in checks.items():
        for key in keys:
            if key in saved and saved[key] is not None:
                if not np.isclose(result[field], saved[key], atol=1e-10, rtol=0):
                    differences.append(f"{field}: fresh {result[field]:.8g}, saved {saved[key]:.8g}")
                break
    matrix = saved.get("confusion_matrix", saved.get("confusion"))
    if matrix is not None and json.loads(result["Confusion matrix"]) != matrix:
        differences.append(f"matrix: fresh {result['Confusion matrix']}, saved {matrix}")
    return "; ".join(differences) or "Matches available saved metrics and counts"


class Evaluation:
    def __init__(self, args):
        self.args = args
        self.detail, self.benchmarks, self.audit, self.predictions = [], [], [], []
        self.log = [
            ("Python", platform.python_version()), ("scikit-learn", sklearn.__version__),
            ("NumPy", np.__version__), ("Seed", "42 for release splits and training-only CV; 2507 for Phase 25"),
            ("Date and time (IST)", datetime.now(timezone(timedelta(hours=5, minutes=30))).isoformat(timespec="seconds")),
            ("Command", f'.venv/Scripts/python.exe test_all_models_table.py --phase19 "{args.phase19}" '
                        f'--phase25 "{args.phase25}" --public-inputs "{args.public_inputs}"'),
        ]

    def hash_input(self, path):
        value = digest(path)
        self.log.append((f"SHA-256 {path}", value))
        return value

    def public_input(self, filename, url, expected):
        path = self.args.public_inputs / filename
        if not path.exists():
            with urlopen(url, timeout=25) as response:
                data = response.read(200_001)
            require(len(data) <= 200_000 and sha256(data).hexdigest() == expected,
                    f"Public dataset size or checksum differs: {url}")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        require(self.hash_input(path) == expected, f"Dataset checksum differs: {path}")
        return path

    def predict(self, metadata, labels, scores, predicted, saved=None, *, indices=None, destination=None):
        labels, scores, predicted = map(np.asarray, (labels, scores, predicted))
        require(np.isfinite(scores).all() and ((scores >= 0) & (scores <= 1)).all(), "Invalid probabilities")
        auc = roc_auc_score(labels, scores) if len(set(labels)) == 2 else None
        result = rates(labels, predicted, auc)
        check = from_matrix(json.loads(result["Confusion matrix"]), auc)
        require(check == result, "Prediction and matrix metrics differ")
        comparison = reconcile(result, saved) if saved else "New evaluation"
        row = metadata | result | {"Saved comparison": comparison}
        (self.detail if destination is None else destination).append(row)
        for ordinal, (truth, label, probability) in enumerate(zip(labels, predicted, scores)):
            self.predictions.append({
                "Disease": row["Disease"], "Model Version": row["Model Version"], "Split": row["Split"],
                "Row": ordinal if indices is None else int(indices[ordinal]), "Actual": int(truth),
                "Predicted": int(label), "Positive probability": float(probability),
            })

    @staticmethod
    def meta(disease, dataset, artifact, version, method, split, source):
        return dict(zip(["Disease", "Dataset", "Model artifact", "Model Version", "Evaluation method",
                         "Split", "Source file"], [disease, dataset, str(artifact), version, method, split, str(source)]))

    def missing(self, meta, reason, saved=None):
        self.detail.append(meta | {"Evaluation method": NA, "Saved comparison": reason})
        self.log.append((f"{meta['Disease']} {meta['Split']}", reason))
        if saved and saved.get("confusion_matrix"):
            auc = saved.get("roc_auc", saved.get("auroc"))
            self.benchmarks.append(meta | {"Evaluation method": "Saved evidence pending replay"} |
                                   from_matrix(saved["confusion_matrix"], auc))

    def tabular(self, key, payload, record, meta):
        if key == "diabetes":
            self.public_input("diabetes.arff", PIMA_URL, record["dataset_version"])
        loader, path = {
            "ckd": (kidney, self.args.phase19 / "ckd.csv"),
            "diabetes": (diabetes, self.args.public_inputs / "diabetes.arff"),
            "liver_disease": (liver, self.args.phase19 / "ilpd.csv"),
        }[key]
        require(self.hash_input(path) == record["dataset_version"], f"Dataset checksum differs: {path}")
        frame, _, _ = loader(local=path)
        features = payload["feature_names"]
        require(features == record["feature_names"], "Feature order differs from saved report")
        unique, counts = exclusion_counts(frame, features)
        require(counts == record["exclusions"], "Duplicate exclusions differ from saved report")
        split = record["split"]
        train, test = train_test_split(unique, test_size=split["test_fraction"], stratify=unique.target,
                                       random_state=split["seed"])
        disjoint(train.index, test.index)
        require((len(train), len(test)) == (split["training_rows"], split["evaluation_rows"]),
                "Partition sizes differ from saved report")
        scores = payload["model"].predict_proba(test[features])[:, 1]
        self.predict(meta("Test", path), test.target, scores, scores >= payload["threshold"],
                     record["evaluation"], indices=test.index.to_numpy())
        # Fixed 0.5 was declared for this experiment. Each fold refits preprocessing on its own training rows.
        cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
        scores = cross_val_predict(clone(payload["model"]), train[features], train.target,
                                   cv=cv, method="predict_proba")[:, 1]
        cv_meta = meta("Cross-Validation", path) | {
            "Model Version": "3.0 training-only CV v1",
            "Model artifact": "Five transient fold fits cloned from release pipeline",
            "Evaluation method": "New training-only 5-fold OOF, fixed threshold 0.5",
        }
        self.predict(cv_meta, train.target, scores, scores >= .5, indices=train.index.to_numpy())
        self.missing(meta("Validation", path), "Original release used training-only CV and a 25% Test holdout.")

    def pneumonia(self, payload, record, meta):
        path = self.args.phase19 / "pneumoniamnist.npz"
        require(self.hash_input(path) == record["dataset_version"], f"Dataset checksum differs: {path}")
        with np.load(path, allow_pickle=False) as archive:
            train = archive["train_images"]
            test = archive["test_images"]
            val = archive["val_images"]
            y_test = archive["test_labels"].ravel()
            y_val = archive["val_labels"].ravel()
        train_bytes = {image.tobytes() for image in train}
        test_keep = np.array([image.tobytes() not in train_bytes for image in test])
        test_bytes = {image.tobytes() for image in test[test_keep]}
        val_keep = np.array([image.tobytes() not in train_bytes | test_bytes for image in val])
        disjoint(train_bytes, test_bytes, {image.tobytes() for image in val[val_keep]})
        require(test_keep.sum() == record["split"]["evaluation_rows"], "Pneumonia test count differs")
        train_hashes = set(map(difference_hash, train))
        for split, inputs, labels, keep, saved in (
            ("Test", test, y_test, test_keep, record["evaluation"]),
            ("Validation", val, y_val, val_keep, None),
        ):
            scores = payload["model"].predict_proba(inputs[keep].reshape(-1, 784) / 255)[:, 1]
            method = "Fresh official Test replay" if saved else "Fresh official Validation partition, first scored here"
            self.predict(meta(split, path) | {"Evaluation method": method}, labels[keep], scores,
                         scores >= payload["threshold"], saved, indices=np.flatnonzero(keep))
            near = sum(any((value ^ train_hash).bit_count() <= 2 for train_hash in train_hashes)
                       for value in map(difference_hash, inputs[keep]))
            self.log.append((f"Pneumonia {split} overlap", f"{(~keep).sum()} exact exclusions. "
                             f"{near} retained images within dHash distance 2 of training images."))

    def heart(self, payload, record, meta):
        def site(name, saved):
            path = self.public_input(f"processed.{name}.data", saved["url"], saved["sha256"])
            return load_site(name, local=path)[0], path

        train, train_path = site("cleveland", record["cleveland"])
        require(not train.duplicated(FEATURES).any(), "Duplicate Cleveland profiles")
        cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
        scores = cross_val_predict(clone(payload["model"]), train[FEATURES], train.target,
                                   cv=cv, method="predict_proba")[:, 1]
        self.predict(meta("Cross-Validation", train_path) | {
            "Model Version": "3.0 benchmark fold fits",
            "Model artifact": "Five transient Cleveland fold fits",
            "Evaluation method": "Fresh Cleveland OOF replay at threshold selected on same OOF scores",
        }, train.target, scores, scores >= payload["threshold"], record["cleveland"],
            indices=train.index.to_numpy(), destination=self.benchmarks)
        self.missing(meta("Validation", train_path), "Cleveland used for fitting and threshold selection via CV.")
        for name, saved in record["site_holdouts"].items():
            split = "Test" if name == "hungarian" else f"External Test ({name})"
            try:
                frame, path = site(name, saved)
                frame, excluded = exclude_training_matches(frame, train)
                require(excluded == saved["exact_training_feature_matches_excluded"],
                        "Heart exact training match exclusions differ")
                scores = payload["model"].predict_proba(frame[FEATURES])[:, 1]
                self.predict(meta(split, path) | {
                    "Dataset": f"UCI Heart Disease ({name})", "Evaluation method": "Fresh external site replay",
                }, frame.target, scores, scores >= payload["threshold"], saved,
                    indices=frame.index.to_numpy())
                self.benchmarks.append(self.detail[-1])
            except (OSError, ValueError) as exc:
                self.missing(meta(split, HEART), str(exc), saved)

    def synthetic(self, key, payload, meta):
        generator = synthetic_sepsis_data if key == "sepsis" else synthetic_stroke_data
        features, labels, names = generator()
        require(names == payload["feature_names"], "Synthetic feature order differs")
        train, test = train_test_split(np.arange(len(labels)), test_size=.2, random_state=42, stratify=labels)
        disjoint(train, test)
        require(not set(map(tuple, features[train])) & set(map(tuple, features[test])),
                "Synthetic profiles overlap")
        np.testing.assert_allclose(np.median(features[train], axis=0), payload["imputer"].statistics_)
        np.testing.assert_allclose(features[train].mean(axis=0), payload["scaler"].mean_)
        transformed = payload["scaler"].transform(payload["imputer"].transform(features[test]))
        model = payload["model"]
        scores = model.predict_proba(transformed)[:, 1]
        self.log.append((f"{key} synthetic dataset SHA-256",
                         sha256(features.astype("<f8").tobytes() + labels.astype("<i8").tobytes()).hexdigest()))
        self.predict(meta("Test", LEGACY), labels[test], scores, model.predict(transformed),
                     payload["metrics"] | read(LEGACY)[key], indices=test)
        self.missing(meta("Validation", LEGACY),
                     "No independent original Validation set. The estimator's early-stopping subset "
                     "shares preprocessing fitted on its parent Training partition.")

    def active(self):
        registry = read(MODEL_ROOT / "registry.json")["models"]
        public, heart = read(PUBLIC), read(HEART)
        for disease, condition, key, dataset in MODELS:
            entry = registry[condition]
            artifact = MODEL_ROOT / entry["artifact"]
            version = entry["version"]
            source = ROOT / entry["metrics_file"]
            record = heart if key == "heart" else public.get(key)
            target = (record.get("target", "Angiographic disease, UCI target > 0") if record else
                      "Generated binary demo label, shuffled after generation")
            method = ("Cleveland full-cohort fit, external site holdouts" if key == "heart" else
                      record["split"]["method"] if record else "Stratified synthetic 80/20 split, seed 42")
            preprocess = ("28 × 28 flattened grayscale pixels divided by 255" if key == "pneumonia" else
                          "Embedded median/mode imputation, scaling and categorical one-hot where applicable"
                          if record else "Saved median imputer and standard scaler, then estimator predict")
            def meta(split, path):
                return self.meta(disease, dataset, artifact, version, "Fresh artifact replay", split, path)
            identity = "Unverified"
            failure = ""
            try:
                self.hash_input(artifact)
                payload = load_verified_joblib(artifact)
                identity = "Release SHA-256 verified"
                if record:
                    require(version == record["model_version"], "Saved version differs from registry")
                    require(payload["threshold"] == record["threshold_selection"]["threshold"],
                            "Artifact threshold differs from saved report")
                if key == "heart":
                    self.heart(payload, record, meta)
                elif key == "pneumonia":
                    self.pneumonia(payload, record, meta)
                elif record:
                    self.tabular(key, payload, record, meta)
                else:
                    self.synthetic(key, payload, meta)
            except (OSError, ValueError, AssertionError) as exc:
                failure = str(exc)
                existing = {row["Split"] for row in self.detail if row["Disease"] == disease}
                for split in ("Validation", "Test"):
                    if split not in existing:
                        saved = (record.get("evaluation") or record.get("site_holdouts", {}).get("hungarian")
                                 if record and split == "Test" else None)
                        self.missing(meta(split, source), failure, saved)
            tested = [row for row in self.detail if row["Disease"] == disease and row["Split"] == "Test"]
            status = "Fresh Test" if tested and "Samples" in tested[0] else NA
            if status == "Fresh Test" and tested[0]["Saved comparison"].startswith("Matches"):
                identity += "; published Test reproduced"
            note = failure or ("Separate Phase 25 task and artifact." if not record else
                               "Phase 22 uses a different artifact. Patient-level independence is unverified.")
            self.audit.append([disease, str(artifact), str(artifact) if status == "Fresh Test" else None,
                               dataset, target, preprocess, f"{method} | {source}", identity, status, note])

    def phase25(self, key, disease):
        root = self.args.phase25
        source = root / "metrics" / f"{key}.json"
        dataset = ("PhysioNet 2019 ICU patient-hours, first 48 hours" if key == "sepsis"
                   else "NHANES 2017–2018 adult respondents")
        target = ("Current-hour SepsisLabel" if key == "sepsis" else "MCQ160F self-reported prior stroke")
        version = sepsis25.VERSION if key == "sepsis" else stroke25.VERSION
        artifact = root / "artifacts" / key.replace("-", "_") / f"{version}.joblib"
        manifest = root / "manifests" / f"{key}-splits.json"
        preprocess = ("Causal current and trailing six-hour measurements plus missingness"
                      if key == "sepsis" else "One-to-one SEQN joins, age/BMI and sex/hypertension preprocessing")
        identity, status, note = "Unverified", NA, ""
        report = {}
        try:
            report = read(source)
            self.hash_input(source)
            self.hash_input(manifest)
            self.hash_input(artifact)
            payload = load_verified_joblib(artifact, deployment_digest=report["artifact_sha256"])
            require(payload["version"] == report["version"] == version, "Phase 25 version differs")
            require(payload["threshold"] == report["threshold"], "Phase 25 threshold differs")
            registered = read(MODEL_ROOT / "research_registry.json")["models"][version]["artifact"]
            require(registered["filename"] == artifact.name and registered["sha256"] == report["artifact_sha256"],
                    "Phase 25 research inventory differs from report")
            identity = "SHA-256 matches Phase 25 report and research inventory"
            expected = read(manifest)
            disjoint(*expected.values())
            if key == "sepsis":
                self.hash_input(root / "manifests/sepsis-files.json")
                records, _ = sepsis25.load_records(root)
                partitions = sepsis25.split_records(records)
                actual_ids = {name: [row.patient for row in rows] for name, rows in partitions.items()}
                data = {name: sepsis25.combine(rows) for name, rows in partitions.items() if name != "train"}
                for name, rows in partitions.items():
                    require(len(rows) == report["partitions"][name]["patients"], "Patient count differs")
            else:
                frame, hashes = stroke25.joined(root)
                require(hashes == report["files"], "NHANES source hashes differ")
                for component in hashes:
                    self.hash_input(root / "data/stroke" / f"{component}.xpt")
                partitions, _ = stroke25.partitions(frame)
                actual_ids = {name: frame.iloc[idx][stroke25.ID].astype(int).tolist()
                              for name, idx in partitions.items()}
                predictors = stroke25.NUM + stroke25.CAT
                profiles = pd.util.hash_pandas_object(frame[predictors], index=False)
                disjoint(*(profiles.iloc[idx] for idx in partitions.values()))
                data = {name: (frame.iloc[idx][predictors], frame.target.iloc[idx])
                        for name, idx in partitions.items() if name != "train"}
            require(expected == actual_ids, "Reconstructed cohort membership differs from manifest")
            self.log.append((f"{version} cohort separation", "Disjoint original groups. " +
                             ", ".join(f"{name}: {len(ids):,}" for name, ids in actual_ids.items())))
            replay_path = artifact.with_name("replay.npz")
            require(self.hash_input(replay_path) == report["replay_sha256"], "Phase 25 replay checksum differs")
            for name, (features, labels) in data.items():
                saved = (report["validation"][report["selected"]] if name == "validation" else report["held_out"])
                scores = payload["model"].predict_proba(features)[:, 1]
                if name == "test":
                    with np.load(replay_path, allow_pickle=False) as replay:
                        np.testing.assert_allclose(scores, replay["expected"], rtol=0, atol=1e-12)
                meta = self.meta(disease, dataset, artifact, version, "Fresh Phase 25 research replay",
                                 name.title(), source)
                self.predict(meta, labels, scores, scores >= payload["threshold"], saved,
                             destination=self.benchmarks)
            status = "Fresh Validation and Test"
            note = "Cohorts match saved manifest and are group-disjoint. Test probabilities match replay."
        except (OSError, ValueError, AssertionError) as exc:
            note = str(exc)
            self.log.append((f"{version} replay issue", note))
            for name in ("Validation", "Test"):
                if any(row["Model Version"] == version and row["Split"] == name for row in self.benchmarks):
                    continue
                saved = (report.get("validation", {}).get(report.get("selected"), {})
                         if name == "Validation" else report.get("held_out", {}))
                meta = self.meta(disease, dataset, artifact, version, "Saved Phase 25 research evidence",
                                 name, source)
                self.benchmarks.append(meta | {"Saved comparison": note} |
                                       (from_matrix(saved["confusion"], saved["auroc"]) if saved else {}))
        self.audit.append([f"{disease} (Phase 25 research)", "Separate research route", str(artifact),
                           dataset, target, preprocess, str(manifest), identity, status, note])

    def phase22(self):
        path = self.args.phase25 / "metrics/phase26-phase22-replay.json"
        if not path.is_file():
            self.log.append(("Phase 22 evidence unavailable", str(path)))
            return
        self.hash_input(path)
        categories = {"ckd": "CKD", "diabetes_529": "Diabetes", "liver": "Liver Disease",
                      "ecg": "ECG abnormality", "cxr": "Pneumonia"}
        for model in read(path)["models"]:
            task = model["task"]
            metrics = model["reproduced_test_metrics"]
            matrix = np.asarray(metrics.get("confusion_tn_fp_fn_tp", metrics.get("confusion"))).reshape(2, 2)
            result = from_matrix(matrix, metrics["auroc"])
            require(result["Samples"] == model["test_count"], f"Phase 22 count differs for {task}")
            meta = self.meta(categories[task], model.get("dataset", "PTB-XL" if task == "ecg" else "PneumoniaMNIST"),
                             model["artifact"], "Phase 22",
                             f"Saved Phase 26 replay. {model.get('split_method', 'Published grouped holdout')}",
                             "Test", path)
            self.benchmarks.append(meta | result | {"Saved comparison": reconcile(result, metrics)})
            self.log.append((f"Phase 22 recorded artifact SHA-256 ({task})", model["artifact_sha256"]))
            for key in ("dataset_sha256", "input_sha256"):
                if key in model:
                    self.log.append((f"Phase 22 recorded {key} ({task})", model[key]))


DETAIL_COLUMNS = ["Disease", "Dataset", "Model artifact", "Model Version", "Evaluation method", "Split",
                  *METRICS, "Confusion matrix", "Source file", "Saved comparison"]
AUDIT_COLUMNS = ["Disease", "Active model path", "Evaluated model path", "Dataset", "Target definition",
                 "Preprocessing version", "Split source", "Model identity", "Reproducibility", "Audit notes"]
SUMMARY_COLUMNS = ["Disease", "Model Version", *(f"{split} {metric}" for split in ("Validation", "Test")
                   for metric in METRICS[:5]), "Evaluation Status"]


def summarize(detail):
    for disease, *_ in MODELS:
        validation, test = (next(row for row in detail if row["Disease"] == disease and row["Split"] == split)
                            for split in ("Validation", "Test"))
        status = f"Validation: {validation['Evaluation method']}. Test: {test['Evaluation method']}."
        yield [disease, test["Model Version"], *(row.get(metric) for row in (validation, test)
                    for metric in METRICS[:5]), status]


def analysis_rows(evaluation):
    rows = [
        ("Interpretation", "Public, historical and synthetic benchmark results describe the listed cohorts and models. "
         "Clinical validation requires intended-use populations, prospective evidence and workflow assessment."),
        ("Validation design", "CKD, Diabetes and Liver use training-only five-fold cross-validation v1 at fixed 0.5. "
         "Each fold refits preprocessing. The release uses a separately selected threshold, so these CV scores "
         "cannot be subtracted from Test scores to estimate a generalization gap."),
        ("Heart Disease", "Cleveland OOF predictions were used for threshold selection. Hungarian is the primary "
         "external Test. Switzerland and VA offer additional site comparisons. Changes in prevalence and feature "
         "missingness across sites can change accuracy and positive predictive value."),
        ("Leakage checks", "Public tabular replays remove duplicate and conflicting feature profiles before splitting. "
         "Clinical patient IDs and collection timing are unavailable. CKD diagnostic inputs and missingness may "
         "encode clinical workup. Image hash screening cannot establish independent patients."),
        ("Class imbalance", "Accuracy weights each row equally. A majority-class classifier can score well while "
         "missing most positive cases. Check positive recall, precision, and the confusion matrix alongside macro F1."),
        ("Synthetic labels", "The active Sepsis and Stroke demo generators shuffle labels after generation. "
         "Scores describe seeded synthetic rows and cannot estimate performance on patients."),
        ("Phase 25 cohorts", "The Sepsis task classifies current hourly status. Hours from a single ICU stay are "
         "correlated. Stroke uses self-reported prior status in NHANES adults and has no incident outcomes or follow-up."),
        ("Phase 25 validation", "Validation informed candidate and threshold choice. The disjoint Test cohorts "
         "provide the appropriate fixed-model comparison. The data are retrospective and cohort-specific."),
        ("Confusion matrix", "Rows are actual 0 and 1. Columns are predicted 0 and 1. AUC uses positive probabilities."),
    ]
    for row in [*evaluation.detail, *evaluation.benchmarks]:
        if row["Split"] == "Test" and "Samples" in row and row["Model Version"] != "Phase 22":
            matrix = json.loads(row["Confusion matrix"])
            positives = sum(matrix[1])
            missed = matrix[1][0]
            entry = (f"{row['Samples']:,} rows with {positives:,} positives. Accuracy {row['Accuracy']:.1%}, "
                     f"positive recall {row['Positive Recall']:.1%}, precision {row['Positive Precision']:.1%}, "
                     f"and {missed:,} missed positive{'s' if missed != 1 else ''}.")
            if any(topic == f"{row['Disease']} Test ({row['Model Version']})" for topic, _ in rows):
                continue
            rows.append((f"{row['Disease']} Test ({row['Model Version']})", entry))
    rows.append(("Synthetic operating points", "The Sepsis demo predicted every Test row negative. "
                 "The Stroke demo predicted every Test row positive, yielding 88% accuracy on an 88% positive split "
                 "and 0% specificity."))
    for disease, version, source in (
        ("Pneumonia", "3.0", evaluation.detail),
        ("Sepsis", sepsis25.VERSION, evaluation.benchmarks),
        ("Stroke", stroke25.VERSION, evaluation.benchmarks),
    ):
        splits = {row["Split"]: row for row in source if row["Disease"] == disease
                  and row["Model Version"] == version and "Samples" in row}
        if "Validation" in splits and "Test" in splits:
            val, test = splits["Validation"], splits["Test"]
            rows.append((f"{disease} Validation to Test ({version})",
                         f"Macro F1 moved from {val['Macro F1']:.1%} to {test['Macro F1']:.1%} "
                         f"({100 * (test['Macro F1'] - val['Macro F1']):+.1f} percentage points). "
                         f"Positive recall moved from {val['Positive Recall']:.1%} to {test['Positive Recall']:.1%}."))
    for row in [*evaluation.detail, *evaluation.benchmarks]:
        comparison = row.get("Saved comparison", "")
        if "fresh " in comparison and ", saved " in comparison:
            if row["Model Version"] == sepsis25.VERSION and row["Split"] == "Validation":
                comparison += (". The confusion matrix matches. The original validation score vector was not saved. "
                               "Numerical differences among near-tied scores could explain the AUC difference, "
                               "but the original score ordering cannot be verified.")
            rows.append((f"{row['Disease']} {row['Split']} replay discrepancy", comparison))
    return rows


def write_csv(path, headers, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(headers)
        writer.writerows(rows)


def write_workbook(path, tables):
    book = Workbook()
    book.remove(book.active)
    book.calculation.calcMode = "autoNoTable"
    book.calculation.iterate = True
    book.calculation.iterateCount = 100
    book.calculation.iterateDelta = .001
    for title, columns, rows in tables:
        sheet = book.create_sheet(title)
        sheet.append(columns)
        for row in rows:
            sheet.append(row)
        sheet.freeze_panes = "B2"
        sheet.auto_filter.ref = sheet.dimensions
        sheet.sheet_view.showGridLines = False
        for column, label in enumerate(columns, 1):
            content = [str(row[column - 1]) for row in rows if row[column - 1] is not None]
            width = min(82, max(12, len(label) + 3, min(72, max(map(len, content), default=0) + 2)))
            sheet.column_dimensions[get_column_letter(column)].width = width
        for cells in sheet.iter_rows():
            row = cells[0].row
            lines = 1
            for cell in cells:
                width = sheet.column_dimensions[cell.column_letter].width
                if row == 1:
                    cell.fill = PatternFill("solid", fgColor="21354B")
                    cell.font = Font(name="Helvetica Neue", color="FFFFFF", bold=True, size=10)
                else:
                    cell.fill = PatternFill("solid", fgColor="F1F5F9" if row % 2 == 0 else "FFFFFF")
                    cell.font = Font(name="Helvetica Neue", color="172B42", size=10)
                    if isinstance(cell.value, (int, float)) and "Samples" not in columns[cell.column - 1]:
                        cell.number_format = "0.00%"
                    if isinstance(cell.value, str):
                        lines = max(lines, int(len(cell.value) / max(1, width - 5)) + 1)
                cell.alignment = Alignment(vertical="center", wrap_text=True)
            sheet.row_dimensions[row].height = max(24, 14 * lines + 7)
    book.save(path)

    reopened = load_workbook(path)
    try:
        require(reopened.sheetnames == [title for title, _, _ in tables], "Workbook sheet names differ")
        for title, columns, rows in tables:
            actual = list(reopened[title].values)
            require(actual[0] == tuple(columns) and len(actual) == len(rows) + 1,
                    f"Workbook dimensions differ for {title}")
            for row_number, (values, expected) in enumerate(zip(actual[1:], rows), 2):
                for index, (value, wanted) in enumerate(zip(values, expected)):
                    if isinstance(wanted, (int, float)):
                        require(isinstance(value, (int, float)) and np.isclose(value, wanted, atol=1e-14),
                                f"Workbook numeric value differs for {title}")
                        if "Samples" not in columns[index]:
                            cell = reopened[title].cell(row_number, index + 1)
                            require(cell.number_format == "0.00%", "Workbook percentage format differs")
                    else:
                        require(value == (wanted or None), f"Workbook text value differs for {title}")
    finally:
        reopened.close()


def export(evaluation):
    OUT.mkdir(exist_ok=True)
    analysis = analysis_rows(evaluation)
    summary = list(summarize(evaluation.detail))
    details = sorted(evaluation.detail, key=lambda row: (
        [model[0] for model in MODELS].index(row["Disease"]),
        {"Validation": 0, "Test": 1, "Cross-Validation": 2}.get(row["Split"], 3)))
    detail_values = [[row.get(column) for column in DETAIL_COLUMNS] for row in details]
    benchmark_values = [[row.get(column) for column in DETAIL_COLUMNS] for row in evaluation.benchmarks]
    result_csv = OUT / f"{PREFIX}_Final_Model_Evaluation.csv"
    audit_csv = OUT / f"{PREFIX}_Model_Consistency_Audit.csv"
    write_csv(result_csv, DETAIL_COLUMNS, detail_values)
    write_csv(audit_csv, AUDIT_COLUMNS, evaluation.audit)
    if evaluation.predictions:
        path = OUT / f"{PREFIX}_Evaluation_Predictions.csv"
        columns = list(evaluation.predictions[0])
        write_csv(path, columns, ([row[column] for column in columns] for row in evaluation.predictions))
        evaluation.log.append(("Prediction export", f"{path}. Row index or within-cohort ordinal. No raw features or participant IDs."))
    def legacy_value(value, index):
        if value is None:
            return "N/A"
        return str(value) if index == 0 else f"{value:.2%}"

    tests = {row["Disease"]: row for row in details if row["Split"] == "Test"}
    legacy_rows = [[row[0], "Macro F1 Score" if i == 4 else label,
                    legacy_value(row[2 + i], i), legacy_value(row[7 + i], i),
                    tests[row[0]]["Dataset"], tests[row[0]]["Source file"]]
                   for row in summary for i, label in enumerate(METRICS[:5])]
    write_csv(OUT / "all_models_evaluation_table.csv",
              ["Model", "Metric", "Validation", "Test", "Test Cohort", "Source"], legacy_rows)
    evaluation.log.extend([("Detailed CSV", str(result_csv)), ("Audit CSV", str(audit_csv))])
    tables = [
        ("Active Models Summary", SUMMARY_COLUMNS, summary),
        ("Detailed Evaluation", DETAIL_COLUMNS, detail_values),
        ("Research Benchmarks", DETAIL_COLUMNS, benchmark_values),
        ("Model Consistency Audit", AUDIT_COLUMNS, evaluation.audit),
        ("Research Analysis", ["Topic", "Interpretation"], analysis),
        ("Reproducibility Log", ["Item", "Value"], evaluation.log),
    ]
    write_workbook(OUT / f"{PREFIX}_Final_Model_Evaluation.xlsx", tables)
    names = {model[0] for model in MODELS}
    for path in (result_csv, audit_csv):
        with path.open(encoding="utf-8-sig", newline="") as file:
            require(names <= {row["Disease"] for row in csv.DictReader(file)}, f"Missing disease in {path}")
    report = ["# MedTwinAI model evaluation", "", "## Active model results", "",
              "| Disease | Version | Validation n | Test n | Test accuracy | Test macro F1 |",
              "|---|---|---:|---:|---:|---:|"]
    for row in summary:
        report.append(f"| {row[0]} | {row[1]} | {row[2] or 'N/A'} | {row[7] or 'N/A'} | "
                      f"{format(row[8], '.2%') if row[8] is not None else 'N/A'} | "
                      f"{format(row[11], '.2%') if row[11] is not None else 'N/A'} |")
    report.extend(["", "## Analysis", ""])
    for topic, interpretation in analysis:
        report.extend([f"### {topic}", "", interpretation, ""])
    report.extend(["## Validation availability and source checks", ""])
    for row in details:
        report.append(f"- **{row['Disease']} {row['Split']}** — {row['Evaluation method']}. "
                      f"{row['Saved comparison'].rstrip('.')}.")
    report.extend(["", "## Reproduction", "", f"`{evaluation.log[5][1]}`", "",
                   "The workbook logs input and model hashes, cohort checks and source paths. "
                   "The small Pima and UCI Heart source files are fetched on cache misses and checked against their "
                   "release hashes. Phase 19 inputs are ckd.csv, ilpd.csv and pneumoniamnist.npz.",
                   "",
                   "The prediction CSV records hard labels, positive probabilities, and cohort row positions.", ""])
    (OUT / f"{PREFIX}_Evaluation_Research_Report.md").write_text("\n".join(report), encoding="utf-8")
    print(f"Verified six workbook sheets and all seven diseases in both CSVs. Output: {OUT}")
    for row in summary:
        print(row[0], row[2], row[7], row[-1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase19", type=Path, default=Path("D:/MedTwinAI-phase19/data"))
    parser.add_argument("--phase25", type=Path, default=Path("D:/MedTwinAI-phase25"))
    parser.add_argument("--public-inputs", type=Path,
                        default=Path(os.environ.get("TEMP", ".")) / "medtwin-eval-sources")
    evaluation = Evaluation(parser.parse_args())
    for source in (PUBLIC, HEART, LEGACY, MODEL_ROOT / "registry.json",
                   MODEL_ROOT / "release_manifest.json", MODEL_ROOT / "research_registry.json",
                   ROOT / "docs/PHASE23_MODEL_VALIDATION.md"):
        evaluation.hash_input(source)
    with threadpool_limits(limits=2):
        evaluation.active()
        evaluation.phase25("sepsis", "Sepsis")
        evaluation.phase25("stroke-status", "Stroke")
        evaluation.phase22()
    export(evaluation)


if __name__ == "__main__":
    main()
