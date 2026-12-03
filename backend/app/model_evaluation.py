"""Offline aggregate evaluation of pinned disease-model releases and approved, local inputs."""

from dataclasses import dataclass
from hashlib import sha256
from importlib.metadata import version
import json
from math import isfinite
from pathlib import Path
import re
import warnings

from pydantic import TypeAdapter, ValidationError

from ai.diseases.feature_schemas import FEATURE_MODELS
from ai.model_artifacts import ArtifactVerificationError

from .disease_risk_readiness import artifact_integrity, model_contract
from .disease_risk_verification import MODEL_CLASSES


EVIDENCE = {"synthetic", "retrospective_benchmark", "external_site_holdout", "independent_external"}
MAX_DATASET_BYTES = 64 * 1024 * 1024
MODEL_UNITS = {
    "heart-disease": {"age": "year", "trestbps": "mmHg", "chol": "mg/dL"},
    "diabetes": {"glucose": "mg/dL", "blood_pressure": "mmHg", "skin_thickness": "mm",
                 "insulin": "uU/mL", "bmi": "kg/m2", "age": "year"},
    "chronic-kidney-disease": {"age": "year", "bp": "mmHg", "bgr": "mg/dL", "bu": "mg/dL",
                               "sc": "mg/dL", "sod": "mEq/L", "pot": "mEq/L"},
    "liver-disease": {"age": "year", "total_bilirubin": "mg/dL", "direct_bilirubin": "mg/dL",
                      "alkaline_phosphotase": "IU/L", "sgpt": "IU/L", "sgot": "IU/L",
                      "total_proteins": "g/dL", "albumin": "g/dL"},
    "pneumonia": {"pixels": "uint8"},
    "stroke-risk": {"age": "year", "bmi": "kg/m2", "systolic_bp": "mmHg", "cholesterol": "mg/dL"},
    "sepsis": {"age": "year", "temperature": "degC", "heart_rate": "bpm", "respiratory_rate": "breaths/min",
               "oxygen_saturation": "%", "map": "mmHg", "lactate": "mmol/L"},
}


class EvaluationError(ValueError):
    """A sanitized, stable evaluation failure code."""


@dataclass(frozen=True)
class DatasetApproval:
    dataset_id: str
    dataset_sha256: str
    model_id: str
    model_version: str
    artifact_sha256: str
    evidence_category: str
    approval_reference: str
    calibration_approved: bool = False
    # Optional digests of canonical ordered feature arrays from the training split.
    training_feature_hashes: tuple[str, ...] | None = None


def _ratio(num, denom):
    return num / denom if denom else None


def classification_metrics(labels, predicted, scores, *, calibration=False):
    """Compute fixed-policy summaries, retaining undefined values as null."""
    from sklearn.metrics import average_precision_score, roc_auc_score

    if not labels or not (len(labels) == len(predicted) == len(scores)):
        raise EvaluationError("invalid_metric_dimensions")
    if any(type(x) is not int or x not in (0, 1) for x in (*labels, *predicted)):
        raise EvaluationError("invalid_binary_labels")
    if any(type(x) not in (float, int) or not isfinite(x) or not 0 <= x <= 1 for x in scores):
        raise EvaluationError("invalid_scores")
    tn, fp, fn, tp = (sum((a, b) == pair for a, b in zip(labels, predicted))
                      for pair in ((0, 0), (0, 1), (1, 0), (1, 1)))
    mixed = len(set(labels)) == 2
    bins = []
    if calibration and mixed:
        groups = [[] for _ in range(10)]
        for label, score in zip(labels, scores):
            groups[min(int(score * 10), 9)].append((label, score))
        for i, group in enumerate(groups):
            if group:
                bins.append({"lower": i / 10, "upper": (i + 1) / 10, "n": len(group),
                             "mean_score": sum(score for _, score in group) / len(group),
                             "observed_fraction": sum(label for label, _ in group) / len(group)})
    return {
        "n": len(labels), "positive": tp + fn, "negative": tn + fp, "prevalence": _ratio(tp + fn, len(labels)),
        "confusion_matrix": [[tn, fp], [fn, tp]], "sensitivity": _ratio(tp, tp + fn),
        "specificity": _ratio(tn, tn + fp), "precision_ppv": _ratio(tp, tp + fp),
        "npv": _ratio(tn, tn + fn), "f1": _ratio(2 * tp, 2 * tp + fp + fn),
        "roc_auc": float(roc_auc_score(labels, scores)) if mixed else None,
        "average_precision_auprc": float(average_precision_score(labels, scores)) if mixed else None,
        "calibration": {"status": "descriptive" if bins else "not_eligible",
                        "brier": sum((s - y) ** 2 for s, y in zip(scores, labels)) / len(labels) if bins else None,
                        "reliability_bins": bins},
    }


def feature_digest(values):
    """Canonical exact input fingerprint, not a person or near-duplicate identifier."""
    def canonical(value):
        if isinstance(value, list):
            return [canonical(item) for item in value]
        return int(value) if type(value) is float and value.is_integer() else value

    raw = json.dumps([canonical(value) for value in values], separators=(",", ":"), allow_nan=False)
    return sha256(raw.encode("ascii")).hexdigest()


def _dataset(path, approval, contract):
    try:
        with Path(path).open("rb") as stream:
            raw = stream.read(MAX_DATASET_BYTES + 1)
        if len(raw) > MAX_DATASET_BYTES or sha256(raw).hexdigest() != approval.dataset_sha256:
            raise EvaluationError("dataset_integrity_failed")
        data = json.loads(raw)
    except (OSError, ValueError) as error:
        if isinstance(error, EvaluationError):
            raise
        raise EvaluationError("dataset_unavailable_or_malformed") from None
    if not isinstance(data, dict) or set(data) != {"feature_order", "units", "rows"}:
        raise EvaluationError("invalid_dataset_structure")
    if data["feature_order"] != list(contract.feature_order):
        raise EvaluationError("feature_order_mismatch")
    if data["units"] != MODEL_UNITS[contract.model_id]:
        raise EvaluationError("unit_contract_mismatch")
    if not isinstance(data["rows"], list) or not data["rows"]:
        raise EvaluationError("empty_or_invalid_dataset")

    fields = FEATURE_MODELS[contract.model_id].model_fields
    validators = [TypeAdapter(fields[name].rebuild_annotation()) for name in contract.feature_order]
    rows, labels, seen = [], [], {}
    overlaps, repeats = 0, 0
    known = set(approval.training_feature_hashes or ())
    for row in data["rows"]:
        if not isinstance(row, dict) or set(row) != {"features", "label"}:
            raise EvaluationError("invalid_row_or_missing_label")
        label = row["label"]
        if type(label) is not int or label not in (0, 1):
            raise EvaluationError("invalid_row_or_missing_label")
        values = row["features"]
        if not isinstance(values, list) or len(values) != len(validators):
            raise EvaluationError("invalid_input_dimensions")
        try:
            values = [validator.validate_python(value, strict=True) for validator, value in zip(validators, values)]
        except ValidationError:
            raise EvaluationError("invalid_feature_values") from None
        if contract.model_id == "diabetes" and any(values[contract.feature_order.index(name)] == 0
                                                   for name in ("skin_thickness", "insulin")):
            raise EvaluationError("preprocessing_would_impute")
        digest = feature_digest(values)
        if digest in seen:
            if seen[digest] != label:
                raise EvaluationError("conflicting_duplicate_labels")
            repeats += 1
        seen[digest] = label
        overlaps += digest in known
        rows.append(dict(zip(contract.feature_order, values)))
        labels.append(label)
    return rows, labels, repeats, overlaps


def _score(contract, rows):
    import numpy as np
    from sklearn.exceptions import InconsistentVersionWarning
    from ai.diseases import models

    with warnings.catch_warnings():
        warnings.simplefilter("error", InconsistentVersionWarning)
        estimator = getattr(models, MODEL_CLASSES[contract.model_id])()
    model = estimator.model
    width = 784 if contract.model_id == "pneumonia" else len(contract.feature_order)
    if (tuple(estimator.feature_names) != contract.feature_order or model.n_features_in_ != width
            or tuple(model.classes_) != (0, 1) or getattr(estimator, "threshold", None) != contract.threshold):
        raise EvaluationError("artifact_contract_mismatch")

    if contract.model_id == "pneumonia":
        matrix = np.concatenate([estimator._pixels(row) for row in rows])
    elif contract.threshold is not None:
        matrix = estimator._frame(rows)
    else:
        matrix = np.concatenate([estimator._features(row) for row in rows])
    probabilities = np.asarray(model.predict_proba(matrix), dtype=float)
    if (probabilities.shape != (len(rows), 2) or not np.isfinite(probabilities).all()
            or (probabilities < 0).any() or (probabilities > 1).any()
            or not np.allclose(probabilities.sum(axis=1), 1)):
        raise EvaluationError("unexpected_inference_output")
    scores = probabilities[:, 1]
    if contract.threshold is None:
        predicted = np.asarray(model.predict(matrix))
        if predicted.shape != (len(rows),) or not np.isin(predicted, (0, 1)).all():
            raise EvaluationError("unexpected_inference_output")
    else:
        predicted = scores >= contract.threshold
    return predicted.astype(int).tolist(), scores.tolist()


def evaluate_release(path, approval: DatasetApproval):
    """Load only approved local data and aggregate results without writing predictions."""
    identifiers = (approval.dataset_id, approval.model_id, approval.model_version,
                   approval.approval_reference, approval.evidence_category)
    if (any(not isinstance(item, str) or not item.strip() for item in identifiers)
            or approval.evidence_category not in EVIDENCE or type(approval.calibration_approved) is not bool
            or (approval.training_feature_hashes is not None
                and not isinstance(approval.training_feature_hashes, (tuple, list)))):
        raise EvaluationError("invalid_dataset_approval")
    digests = (approval.dataset_sha256, approval.artifact_sha256, *(approval.training_feature_hashes or ()))
    if any(not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest) for digest in digests):
        raise EvaluationError("invalid_dataset_approval")
    try:
        contract = model_contract(approval.model_id)
    except KeyError:
        raise EvaluationError("unsupported_model_release") from None
    if approval.model_version != contract.version:
        raise EvaluationError("unsupported_model_release")
    if contract.evidence_status == "synthetic_demo" and approval.evidence_category != "synthetic":
        raise EvaluationError("synthetic_model_evidence_only")
    digest, error = artifact_integrity(contract)
    if error or digest != approval.artifact_sha256:
        raise EvaluationError(error or "artifact_digest_mismatch")
    rows, labels, repeats, overlaps = _dataset(path, approval, contract)
    if approval.evidence_category != "synthetic" and overlaps:
        raise EvaluationError("training_feature_overlap")
    can_calibrate = (approval.calibration_approved and approval.evidence_category != "synthetic"
                     and bool(approval.training_feature_hashes) and not repeats)
    try:
        runtime = version("scikit-learn")
        if runtime != "1.7.2":
            raise EvaluationError("incompatible_framework_version")
        predicted, scores = _score(contract, rows)
        metrics = classification_metrics(labels, predicted, scores, calibration=can_calibrate)
    except EvaluationError:
        raise
    except (ImportError, FileNotFoundError, ArtifactVerificationError):
        raise EvaluationError("runtime_or_artifact_unavailable") from None
    except Exception:
        raise EvaluationError("evaluation_runtime_failed") from None
    if approval.evidence_category == "synthetic":
        # Fixture labels measure neither disease discrimination nor calibration.
        metrics = {key: metrics[key] for key in ("n", "positive", "negative", "prevalence")}
    return {
        "report_version": 1, "model_id": contract.model_id, "model_version": contract.version,
        "artifact_sha256": digest, "dataset_id": approval.dataset_id,
        "dataset_sha256": approval.dataset_sha256, "approval_reference": approval.approval_reference,
        "evidence_category": approval.evidence_category, "threshold": contract.threshold,
        "feature_order": list(contract.feature_order), "scikit_learn": runtime, "sample_count": len(rows),
        "metrics": metrics, "calibration_status": ("technical_fixture_only" if approval.evidence_category == "synthetic"
                                                     else metrics["calibration"]["status"]),
        "exact_duplicate_rows_retained": repeats,
        "training_feature_matches": overlaps if approval.training_feature_hashes is not None else None,
        "limitations": ["no_subject_temporal_or_near_duplicate_overlap_assessment", "no_clinical_validation"],
        "readiness_blockers": list(contract.unresolved),
    }

def reliability_figure(report, path):
    """Write an aggregate reliability diagram for an eligible evaluation."""
    bins = report.get("metrics", {}).get("calibration", {}).get("reliability_bins", [])
    if not bins:
        raise EvaluationError("calibration_not_eligible")
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    figure = Figure(figsize=(6, 6), layout="constrained")
    FigureCanvasAgg(figure)
    axes = figure.subplots()
    axes.plot([0, 1], [0, 1], "--", color="gray", label="Perfect agreement")
    axes.scatter([item["mean_score"] for item in bins], [item["observed_fraction"] for item in bins],
                 label="Nonempty probability bins")
    for item in bins:
        axes.annotate(str(item["n"]), (item["mean_score"], item["observed_fraction"]),
                      xytext=(4, 4), textcoords="offset points")
    axes.set(xlim=(0, 1), ylim=(0, 1), xlabel="Mean model score", ylabel="Observed positive fraction",
             title="Reliability by score bin (labels show case counts)")
    axes.legend()
    with Path(path).open("xb") as stream:
        figure.savefig(stream, format="png", dpi=150)
