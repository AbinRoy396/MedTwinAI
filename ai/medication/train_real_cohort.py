from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GroupShuffleSplit

from ai.medication.cohort_loader import load_real_cohort, real_cohort_available
from ai.medication.medication_ml import (
    ADR_LABELS,
    DDI_LABELS,
    OUTCOME_LABELS,
    _generate_medication_dataset,
    train_medication_models,
)

MODEL_DIR = Path(__file__).resolve().parents[2] / "ai" / "models"
REAL_REPORT_PATH = MODEL_DIR / "medication_real_cohort_report.json"


def _cohort_feature_columns() -> List[str]:
    return [
        "age",
        "male",
        "female",
        "condition_count",
        "current_med_count",
        "egfr",
        "systolic_bp",
        "diastolic_bp",
        "heart_rate",
        "glucose",
        "potassium",
        "inr",
        "bilirubin",
        "albumin",
        "hemoglobin",
        "weight_kg",
        "systolic_bp_trend",
        "egfr_change",
        "bilirubin_trend",
        "glucose_trend",
        "drug_response_trend",
        "previous_adverse_event_count",
        "renal_impairment",
        "hepatic_impairment",
        "polypharmacy_signal",
        "prior_good_response",
        "prior_bad_response",
        "time_since_med_change_days",
        "metformin",
        "lisinopril",
        "atorvastatin",
        "warfarin",
        "furosemide",
        "metoprolol",
        "gabapentin",
        "insulin_glargine",
        "sertraline",
        "omeprazole",
        "prednisone",
        "levothyroxine",
        "graph_degree",
        "graph_neighbor_weight",
        "graph_path_strength",
        "graph_centrality",
        "co_prescribed_interaction_risk",
        "target_med_class_risk",
    ]


def _prepare_dataset(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series, pd.Series, pd.Series, List[str]]:
    data = df.copy()

    data["sex"] = data["sex"].fillna("not_recorded").astype(str).str.lower()
    data["male"] = (data["sex"] == "male").astype(int)
    data["female"] = (data["sex"] == "female").astype(int)
    data["condition_count"] = data.get("condition_count", 0).fillna(0).astype(float)
    data["current_med_count"] = data.get("current_med_count", 0).fillna(0).astype(float)
    data["age"] = pd.to_numeric(data.get("age", 60), errors="coerce").fillna(60)
    data["egfr"] = pd.to_numeric(data.get("egfr", 70), errors="coerce").fillna(70)
    data["systolic_bp"] = pd.to_numeric(data.get("systolic_bp", 128), errors="coerce").fillna(128)
    data["diastolic_bp"] = pd.to_numeric(data.get("diastolic_bp", 78), errors="coerce").fillna(78)
    data["heart_rate"] = pd.to_numeric(data.get("heart_rate", 74), errors="coerce").fillna(74)
    data["glucose"] = pd.to_numeric(data.get("glucose", 110), errors="coerce").fillna(110)
    data["potassium"] = pd.to_numeric(data.get("potassium", 4.2), errors="coerce").fillna(4.2)
    data["inr"] = pd.to_numeric(data.get("inr", 2.1), errors="coerce").fillna(2.1)
    data["bilirubin"] = pd.to_numeric(data.get("bilirubin", 0.9), errors="coerce").fillna(0.9)
    data["albumin"] = pd.to_numeric(data.get("albumin", 4.0), errors="coerce").fillna(4.0)
    data["hemoglobin"] = pd.to_numeric(data.get("hemoglobin", 12.8), errors="coerce").fillna(12.8)
    data["weight_kg"] = pd.to_numeric(data.get("weight_kg", 78), errors="coerce").fillna(78)
    data["systolic_bp_trend"] = pd.to_numeric(data.get("systolic_bp_trend", 0), errors="coerce").fillna(0)
    data["egfr_change"] = pd.to_numeric(data.get("egfr_change", 0), errors="coerce").fillna(0)
    data["bilirubin_trend"] = pd.to_numeric(data.get("bilirubin_trend", 0), errors="coerce").fillna(0)
    data["glucose_trend"] = pd.to_numeric(data.get("glucose_trend", 0), errors="coerce").fillna(0)
    data["drug_response_trend"] = pd.to_numeric(data.get("drug_response_trend", 0), errors="coerce").fillna(0)
    data["previous_adverse_event_count"] = pd.to_numeric(data.get("previous_adverse_event_count", 0), errors="coerce").fillna(0)
    data["renal_impairment"] = pd.to_numeric(data.get("renal_impairment", 0), errors="coerce").fillna(0).astype(int)
    data["hepatic_impairment"] = pd.to_numeric(data.get("hepatic_impairment", 0), errors="coerce").fillna(0).astype(int)
    data["polypharmacy_signal"] = pd.to_numeric(data.get("polypharmacy_signal", 0), errors="coerce").fillna(0).astype(int)
    data["prior_good_response"] = pd.to_numeric(data.get("prior_good_response", 0), errors="coerce").fillna(0).astype(int)
    data["prior_bad_response"] = pd.to_numeric(data.get("prior_bad_response", 0), errors="coerce").fillna(0).astype(int)
    data["time_since_med_change_days"] = pd.to_numeric(data.get("time_since_med_change_days", 30), errors="coerce").fillna(30)

    for med in [
        "metformin", "lisinopril", "atorvastatin", "warfarin", "furosemide",
        "metoprolol", "gabapentin", "insulin_glargine", "sertraline",
        "omeprazole", "prednisone", "levothyroxine",
    ]:
        if med not in data.columns:
            data[med] = 0
        data[med] = data[med].fillna(0).astype(int)

    for col in ["graph_degree", "graph_neighbor_weight", "graph_path_strength", "graph_centrality", "co_prescribed_interaction_risk", "target_med_class_risk"]:
        if col not in data.columns:
            data[col] = 0.0
        data[col] = pd.to_numeric(data[col], errors="coerce").fillna(0.0)

    features = _cohort_feature_columns()
    missing_features = [col for col in features if col not in data.columns]
    if missing_features:
        for col in missing_features:
            data[col] = 0.0

    outcome_y = data.get("outcome_label", "respond_well")
    adr_y = data.get("adr_label", "low")
    ddi_y = data.get("ddi_label", "none")

    return data[features], outcome_y, adr_y, ddi_y, features


def _safe_roc_auc(y_true: pd.Series, y_prob: np.ndarray, labels: List[str]) -> float:
    if len(np.unique(y_true)) < 2:
        return 0.0
    try:
        return float(roc_auc_score(y_true, y_prob, multi_class="ovr", average="weighted", labels=labels))
    except ValueError:
        return 0.0


def _calibration_summary(y_true: pd.Series, y_prob: np.ndarray) -> Dict[str, float]:
    try:
        fraction_of_positives, mean_predicted_value = calibration_curve(y_true == y_true.unique()[-1], y_prob, n_bins=5)
        return {
            "mean_abs_calibration_gap": float(np.mean(np.abs(fraction_of_positives - mean_predicted_value))),
            "brier_score": float(brier_score_loss(y_true == y_true.unique()[-1], y_prob)),
        }
    except Exception:
        return {"mean_abs_calibration_gap": 0.0, "brier_score": 0.0}


def _class_balance_summary(y_true: pd.Series, y_pred: np.ndarray, labels: List[str]) -> Dict[str, float]:
    if y_true.empty:
        return {"label_distribution": {}, "prediction_distribution": {}, "minority_ratio": 0.0}
    label_distribution = {
        str(label): float(np.mean(y_true == label))
        for label in labels
    }
    prediction_distribution = {
        str(label): float(np.mean(y_pred == label))
        for label in labels
    }
    minority_ratio = min(label_distribution.values()) if label_distribution else 0.0
    return {
        "label_distribution": label_distribution,
        "prediction_distribution": prediction_distribution,
        "minority_ratio": round(minority_ratio, 4),
    }


def _drift_summary(X_train: pd.DataFrame, X_test: pd.DataFrame, feature_names: List[str]) -> Dict[str, Any]:
    feature_drift = {}
    max_gap = 0.0
    worst_feature = None
    for feature in feature_names:
        if feature not in X_train.columns or feature not in X_test.columns:
            continue
        train_mean = float(X_train[feature].mean())
        test_mean = float(X_test[feature].mean())
        gap = abs(train_mean - test_mean)
        feature_drift[feature] = round(gap, 6)
        if gap > max_gap:
            max_gap = gap
            worst_feature = feature
    return {
        "feature_mean_gap": feature_drift,
        "mean_absolute_shift": round(float(np.mean(list(feature_drift.values()))) if feature_drift else 0.0, 6),
        "max_shift_feature": worst_feature,
        "max_shift_value": round(max_gap, 6),
    }


def _fairness_summary(y_true: pd.Series, y_pred: np.ndarray, sex_values: pd.Series, positive_label: str) -> Dict[str, Any]:
    if sex_values.empty:
        return {"protected_group": "not_recorded", "recall_by_group": {}, "positive_rate_by_group": {}}
    groups = ["male", "female", "not_recorded"]
    recall_by_group: Dict[str, float] = {}
    positive_rate_by_group: Dict[str, float] = {}
    for group in groups:
        mask = sex_values.astype(str).str.lower() == group
        if not mask.any():
            continue
        group_true = y_true[mask]
        group_pred = y_pred[mask]
        recall_by_group[group] = round(float(recall_score(group_true, group_pred, average="weighted", zero_division=0)), 4)
        positive_rate_by_group[group] = round(float(np.mean(group_pred == positive_label)), 4)
    return {
        "protected_group": "sex",
        "recall_by_group": recall_by_group,
        "positive_rate_by_group": positive_rate_by_group,
        "warning": "Fairness checks are descriptive only and do not replace a formal subgroup audit.",
    }


def _stability_summary(y_prob: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    return {
        "risk_probability_mean": round(float(np.mean(y_prob)), 4),
        "risk_probability_std": round(float(np.std(y_prob)), 4),
        "prediction_rate": round(float(np.mean(y_pred == y_pred[-1])) if len(y_pred) else 0.0, 4),
    }


def _clinician_safe_explanation(model: RandomForestClassifier, X_ref: pd.DataFrame, feature_names: List[str], top_n: int = 5) -> Dict[str, Any]:
    importances = model.feature_importances_
    ranked = sorted(zip(feature_names, importances), key=lambda item: item[1], reverse=True)[:top_n]
    top_drivers = [
        {"feature": feature, "importance": round(float(weight), 6)}
        for feature, weight in ranked
    ]
    return {
        "top_drivers": top_drivers,
        "requires_clinician_review": True,
        "warning": "This explanation is model-derived only. It does not diagnose, prescribe, or replace clinician judgment.",
        "allow_demo_usage": True,
    }


def _evaluate_model(model: RandomForestClassifier, X_test: pd.DataFrame, y_test: pd.Series, labels: List[str], binary_target: bool = False, sex_values: pd.Series | None = None) -> Dict[str, Any]:
    prob = model.predict_proba(X_test)
    pred = model.predict(X_test)
    positive_label = labels[-1] if labels else "positive"
    risk_prob = prob[:, -1] if binary_target else prob[:, 1] if len(labels) > 1 else prob[:, 0]
    metric = {
        "accuracy": round(float(accuracy_score(y_test, pred)), 4),
        "f1_weighted": round(float(f1_score(y_test, pred, average="weighted", zero_division=0)), 4),
        "precision_weighted": round(float(precision_score(y_test, pred, average="weighted", zero_division=0)), 4),
        "recall_weighted": round(float(recall_score(y_test, pred, average="weighted", zero_division=0)), 4),
        "average_precision_weighted": round(float(average_precision_score(pd.get_dummies(y_test, categories=labels).reindex(columns=labels, fill_value=0).to_numpy(), prob, average="weighted")), 4) if not binary_target else round(float(average_precision_score(y_test == labels[-1], prob[:, -1])), 4),
        "roc_auc_weighted": round(_safe_roc_auc(y_test, prob, labels), 4) if not binary_target else round(float(roc_auc_score(y_test == labels[-1], prob[:, -1])), 4),
        "calibration": _calibration_summary(y_test, risk_prob),
        "class_balance": _class_balance_summary(y_test, pred, labels),
        "stability": _stability_summary(risk_prob, pred),
    }
    if sex_values is not None:
        metric["fairness"] = _fairness_summary(y_test, pred, sex_values, positive_label)
    return metric


def train_real_cohort_models(dataset: pd.DataFrame | None = None) -> Dict[str, Any]:
    """Train a real-world chronic-disease cohort model when the credentialed data exists.

    If the credentialed environment is absent, the function falls back to the synthetic
    baseline used elsewhere in the project so the workflow still runs in local/demo setups.
    """
    if dataset is None:
        if real_cohort_available():
            dataset = load_real_cohort()
        else:
            baseline = train_medication_models()
            report = {
                "source": "synthetic_fallback",
                "warning": "No real cohort credential gate was active; using the existing synthetic baseline.",
                "baseline": baseline,
            }
            MODEL_DIR.mkdir(parents=True, exist_ok=True)
            REAL_REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
            return report

    X, outcome_y, adr_y, ddi_y, feature_names = _prepare_dataset(dataset)
    if X.shape[0] == 0:
        raise ValueError("The real cohort dataset was empty after feature preprocessing.")

    patient_ids = dataset.get("patient_id", np.arange(len(dataset))).to_numpy()
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
    train_idx, test_idx = next(splitter.split(X, y=None, groups=patient_ids))

    outcome_model = RandomForestClassifier(n_estimators=400, random_state=42, class_weight="balanced_subsample", min_samples_leaf=2)
    outcome_model.fit(X.iloc[train_idx], outcome_y.iloc[train_idx])
    adr_model = RandomForestClassifier(n_estimators=400, random_state=42, class_weight="balanced_subsample", min_samples_leaf=2)
    adr_model.fit(X.iloc[train_idx], adr_y.iloc[train_idx])
    ddi_model = RandomForestClassifier(n_estimators=350, random_state=42, class_weight="balanced_subsample", min_samples_leaf=2)
    ddi_model.fit(X.iloc[train_idx], ddi_y.iloc[train_idx])

    X_train = X.iloc[train_idx]
    X_test = X.iloc[test_idx]
    sex_values = dataset.get("sex", pd.Series(["unknown"] * len(dataset), index=dataset.index)).iloc[0:len(dataset)]
    outcome_report = _evaluate_model(outcome_model, X_test, outcome_y.iloc[test_idx], OUTCOME_LABELS, sex_values=sex_values.iloc[test_idx] if isinstance(sex_values, pd.Series) else None)
    adr_report = _evaluate_model(adr_model, X_test, adr_y.iloc[test_idx], ADR_LABELS, sex_values=sex_values.iloc[test_idx] if isinstance(sex_values, pd.Series) else None)
    ddi_report = _evaluate_model(ddi_model, X_test, ddi_y.iloc[test_idx], DDI_LABELS, sex_values=sex_values.iloc[test_idx] if isinstance(sex_values, pd.Series) else None)

    clinician_explanation = {
        "outcome": _clinician_safe_explanation(outcome_model, X_train, feature_names),
        "adr": _clinician_safe_explanation(adr_model, X_train, feature_names),
        "ddi": _clinician_safe_explanation(ddi_model, X_train, feature_names),
    }

    report = {
        "source": "real_cohort",
        "records": int(len(dataset)),
        "patients": int(patient_ids.nunique()),
        "train_size": int(len(train_idx)),
        "test_size": int(len(test_idx)),
        "feature_names": feature_names,
        "validation_policy": {
            "leakage_guard": "patient_level_group_split",
            "requires_clinician_review": True,
            "allow_demo_usage": bool(clinician_explanation),
            "warning": "Model outputs used in demos or evaluation must include clinician-safe explanation metadata and clinician review before any clinical interpretation.",
        },
        "drift": {
            "outcome": _drift_summary(X_train, X_test, feature_names),
            "adr": _drift_summary(X_train, X_test, feature_names),
            "ddi": _drift_summary(X_train, X_test, feature_names),
        },
        "outcome_metrics": outcome_report,
        "adr_metrics": adr_report,
        "ddi_metrics": ddi_report,
        "clinician_safe_explanation": clinician_explanation,
        "synthetic_baseline": train_medication_models(),
    }
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    REAL_REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    print(json.dumps(train_real_cohort_models(), indent=2))
