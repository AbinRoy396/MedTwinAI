"""Synthetic-safe, provenance-gated binary tabular development training.

No dataset reader, artifact write, independent-validation claim or runtime promotion.
The caller supplies authorized row metadata and keeps any returned bytes private.
"""

from dataclasses import asdict, dataclass
from hashlib import sha256
from io import BytesIO
import json
import math
from pathlib import Path
import re
import time

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss
from sklearn.model_selection import cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, RobustScaler

from scripts.v167_policy import LIMIT
from scripts.v167_policy import assess
from scripts.v5_partition_audit import audit_partitions, canonical_identity
from scripts.v5_split_contract import grouped_folds
from scripts.v5_study import select_cut
from scripts.v5_candidate_stage import original_row
from scripts import v5_experiment
from scripts.v32_stats import report


ROOT = Path(__file__).resolve().parents[1]
CODE = ("scripts/v5_training_contract.py", "scripts/v5_partition_audit.py",
        "scripts/v5_split_contract.py", "scripts/v5_study.py", "scripts/v167_policy.py")


@dataclass(frozen=True)
class Plan:
    model_id: int
    features: tuple[str, ...]
    numeric: tuple[str, ...]
    categorical: tuple[str, ...]
    limits: dict[str, tuple[float, float]]
    dataset_version: str
    folds: int = 3
    seed: int = 164
    chronological: bool = False


def _validate_plan(plan):
    row = original_row(plan.model_id)
    features = list(plan.features)
    if (row["modality"] != "tabular" or row["fitted_labels"] != [0, 1]
            or features != row["features"] or set(plan.numeric + plan.categorical) != set(features)
            or len(plan.numeric + plan.categorical) != len(features)
            or set(plan.limits) != set(features) or not plan.numeric
            or type(plan.folds) is not int or not 2 <= plan.folds <= 10
            or type(plan.seed) is not int or not 0 <= plan.seed <= 2**32-1
            or type(plan.chronological) is not bool
            or type(plan.dataset_version) is not str
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", plan.dataset_version)):
        raise ValueError("Incompatible binary tabular training plan")
    for bounds in plan.limits.values():
        if (not isinstance(bounds, tuple) or len(bounds) != 2
                or any(type(value) not in (int, float) or not math.isfinite(value)
                       for value in bounds) or bounds[0] > bounds[1]):
            raise ValueError("Invalid measurement bounds")
    return row, features


def _frame(rows, features, aliases):
    return (pd.DataFrame([record.measurements for record in rows], columns=features),
            np.asarray([record.label for record in rows], dtype=int),
            np.asarray([canonical_identity(record.subject, aliases)
                        for record in rows], dtype=str))


def _manifest_digest(rows):
    encoded = json.dumps([asdict(record) for record in rows], sort_keys=True,
                         default=lambda value: value.isoformat(), allow_nan=False)
    return sha256(encoded.encode()).hexdigest()


def _configuration(plan, features):
    return dict(model_id=plan.model_id, features=features,
                numeric=list(plan.numeric), categorical=list(plan.categorical),
                limits=plan.limits, folds=plan.folds, seed=plan.seed,
                chronological=plan.chronological, dataset_version=plan.dataset_version,
                preprocessing="fold-local median/mode imputation, robust numeric scaling, one-hot categories",
                feature_selection="fixed original schema; no data-selected features",
                candidates=[{"algorithm": "LogisticRegression", "C": 0.1, "max_iter": 1000},
                            {"algorithm": "HistGradientBoostingClassifier", "max_iter": 80,
                             "max_leaf_nodes": 12, "early_stopping": False}],
                selection="minimum grouped out-of-fold Brier on training partition",
                threshold="minimum task-margin on separate calibration partition")


def _pipeline(plan, classifier):
    numeric = make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), RobustScaler())
    blocks = [("numeric", numeric, list(plan.numeric))]
    if plan.categorical:
        categorical = make_pipeline(SimpleImputer(strategy="most_frequent", keep_empty_features=True),
                                    OneHotEncoder(handle_unknown="ignore", sparse_output=False))
        blocks.append(("categorical", categorical, list(plan.categorical)))
    return make_pipeline(ColumnTransformer(blocks), classifier)


def fit_candidate(partitions, cutoffs, plan, *, aliases=None, encounter_aliases=None,
                  acquisition_aliases=None):
    """Return a frozen development candidate and redacted receipt, never a release decision."""
    original, features = _validate_plan(plan)
    if set(partitions) != {"train", "calibration", "evaluation"}:
        raise ValueError("Train, calibration and evaluation partitions are required")
    aliases = {} if aliases is None else aliases
    audit = audit_partitions(partitions, cutoffs, plan.limits,
                             chronological=plan.chronological, aliases=aliases,
                             encounter_aliases=encounter_aliases,
                             acquisition_aliases=acquisition_aliases)
    start = time.monotonic()
    train, calibration = partitions["train"], partitions["calibration"]
    x, y, groups = _frame(train, features, aliases)
    xc, yc, _ = _frame(calibration, features, aliases)
    folds = grouped_folds(y, groups, plan.folds, plan.seed)
    candidates = (
        _pipeline(plan, LogisticRegression(C=0.1, max_iter=1000, random_state=plan.seed)),
        _pipeline(plan, HistGradientBoostingClassifier(max_iter=80, max_leaf_nodes=12,
                                                       early_stopping=False, random_state=plan.seed)),
    )
    ranked = []
    for pipeline in candidates:
        oof = cross_val_predict(pipeline, x, y, cv=folds, method="predict_proba")[:, 1]
        ranked.append((brier_score_loss(y, oof), pipeline))
    brier, selected = min(ranked, key=lambda item: item[0])
    selected.fit(x, y)
    if list(selected.classes_) != [0, 1]:
        raise ValueError("Fitted class order mismatch")
    probabilities = selected.predict_proba(xc)[:, 1]
    threshold, margin = select_cut(yc, probabilities, np.zeros(len(yc)), LIMIT[plan.model_id])
    encoded = BytesIO()
    joblib.dump(dict(pipeline=selected, threshold=threshold, features=features,
                     research_only=True, original_sha256=original["sha256"]), encoded)
    raw = encoded.getvalue()
    restored = joblib.load(BytesIO(raw))  # Only bytes generated immediately above.
    if (restored["features"] != features or restored["threshold"] != threshold
            or not np.array_equal(selected.predict_proba(xc),
                                  restored["pipeline"].predict_proba(xc))):
        raise ValueError("Candidate serialization replay failed")
    source_digests = sorted(record.source_sha256 for partition in partitions.values()
                            for record in partition)
    config = _configuration(plan, features)
    receipt = dict(schema_version=1, original_sha256=original["sha256"],
                   dataset_version=plan.dataset_version,
                   configuration=config,
                   source_commit=v5_experiment.git_revision(ROOT),
                   code_sha256={path: sha256((ROOT / path).read_bytes()).hexdigest() for path in CODE},
                   environment=v5_experiment.environment(),
                   dataset_manifest_sha256=sha256("\n".join(source_digests).encode()).hexdigest(),
                   configuration_sha256=sha256(json.dumps(config, sort_keys=True).encode()).hexdigest(),
                   partition_manifest_sha256={name: _manifest_digest(rows)
                                              for name, rows in partitions.items()},
                   artifact_sha256=sha256(raw).hexdigest(), artifact_bytes=len(raw),
                   features=features, fitted_classes=[0, 1],
                   algorithm=type(selected[-1]).__name__, inner_oof_brier=float(brier),
                   threshold=threshold, calibration_margin=margin,
                   train_count=len(train), calibration_count=len(calibration),
                   evaluation_count=len(partitions["evaluation"]),
                   preprocessing="fold_local_imputation_and_encoding_v1",
                   sklearn_version=sklearn.__version__, numpy_version=np.__version__,
                   training_seconds=time.monotonic()-start, partition_audit=audit,
                   clinical=False, runtime_available=False, independent_validation=False,
                   decision="candidate_hold")
    receipt["experiment_id"] = sha256((receipt["configuration_sha256"] +
                                       receipt["dataset_manifest_sha256"] +
                                       receipt["artifact_sha256"]).encode()).hexdigest()
    return raw, receipt


def evaluate_frozen(raw, receipt, evaluation, plan):
    """Score only the exact predeclared synthetic development evaluation partition.

    `raw` must come from this process's `fit_candidate`; joblib is not safe for
    arbitrary downloaded bytes. This function never calls a release registry.
    """
    original, features = _validate_plan(plan)
    environment = v5_experiment.environment()
    if (receipt.get("schema_version") != 1 or receipt.get("original_sha256") != original["sha256"]
            or receipt.get("dataset_version") != plan.dataset_version
            or receipt.get("configuration") != _configuration(plan, features)
            or receipt.get("configuration_sha256") !=
            sha256(json.dumps(_configuration(plan, features), sort_keys=True).encode()).hexdigest()
            or receipt.get("code_sha256") !=
            {path: sha256((ROOT / path).read_bytes()).hexdigest() for path in CODE}
            or any(receipt.get("environment", {}).get(key) != environment[key]
                   for key in ("scikit_learn", "numpy", "joblib"))
            or receipt.get("features") != features
            or receipt.get("partition_manifest_sha256", {}).get("evaluation") != _manifest_digest(evaluation)
            or receipt.get("artifact_sha256") != sha256(raw).hexdigest()
            or receipt.get("decision") != "candidate_hold"
            or any(receipt.get(flag) is not False for flag in
                   ("clinical", "runtime_available", "independent_validation"))):
        raise ValueError("Frozen candidate or evaluation manifest mismatch")
    payload = joblib.load(BytesIO(raw))  # Self-produced bytes only.
    if (payload.get("features") != features or payload.get("threshold") != receipt["threshold"]
            or payload.get("original_sha256") != original["sha256"]
            or payload.get("research_only") is not True
            or list(payload["pipeline"].classes_) != [0, 1]):
        raise ValueError("Serialized candidate contract mismatch")
    x, y, groups = _frame(evaluation, features, {})
    probabilities = payload["pipeline"].predict_proba(x)[:, 1]
    metrics = report(y, probabilities, groups, receipt["threshold"])
    return dict(model_id=plan.model_id, dataset_version=plan.dataset_version,
                artifact_sha256=receipt["artifact_sha256"],
                evaluation_manifest_sha256=receipt["partition_manifest_sha256"]["evaluation"],
                metrics=metrics, screen_failures=assess(plan.model_id, metrics),
                scope="synthetic development evaluation only", independent_validation=False,
                clinical=False, candidate_promoted=False)


def compare_evaluations(first, second):
    """Give descriptive deltas only for the same declared development cohort."""
    if (first.get("model_id") != second.get("model_id") or
            first.get("dataset_version") != second.get("dataset_version") or
            first.get("evaluation_manifest_sha256") != second.get("evaluation_manifest_sha256") or
            first.get("scope") != "synthetic development evaluation only" or
            second.get("scope") != first["scope"] or
            any(result.get("clinical") is not False or
                result.get("independent_validation") is not False or
                result.get("candidate_promoted") is not False
                for result in (first, second))):
        raise ValueError("Incomparable development evaluations")
    return dict(model_id=first["model_id"],
                evaluation_manifest_sha256=first["evaluation_manifest_sha256"],
                delta={key: second["metrics"][key]-first["metrics"][key]
                       for key in ("sensitivity", "specificity", "auroc", "auprc", "brier")},
                paired_inference_available=False, candidate_promoted=False,
                scope="descriptive synthetic development comparison only")
