from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from ai.model_artifacts import load_verified_joblib
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, average_precision_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split

from ai.drugs.drug_database import DRUG_INTERACTIONS
from ai.drugs.knowledge_graph import build_drug_knowledge_graph, graph_risk_features

MODEL_DIR = Path(__file__).resolve().parents[2] / 'ai' / 'models'
OUTCOME_MODEL_PATH = MODEL_DIR / 'medication_outcome_model.joblib'
ADR_MODEL_PATH = MODEL_DIR / 'medication_adr_model.joblib'
DDI_MODEL_PATH = MODEL_DIR / 'medication_ddi_model.joblib'

MEDICATION_FEATURES = [
    'metformin', 'lisinopril', 'atorvastatin', 'warfarin', 'furosemide',
    'metoprolol', 'gabapentin', 'insulin_glargine', 'sertraline',
    'omeprazole', 'prednisone', 'levothyroxine'
]

OUTCOME_LABELS = ['respond_well', 'limited_or_no_response', 'worsening_or_intolerance']
ADR_LABELS = ['low', 'moderate', 'high']
DDI_LABELS = ['none', 'minor', 'moderate', 'major']

OUTCOME_FEATURE_COLUMNS = [
    'age', 'male', 'female', 'condition_count', 'current_med_count', 'egfr',
    'systolic_bp', 'diastolic_bp', 'heart_rate', 'glucose', 'potassium',
    'inr', 'bilirubin', 'albumin', 'hemoglobin', 'weight_kg',
    'systolic_bp_trend', 'egfr_change', 'bilirubin_trend', 'glucose_trend',
    'drug_response_trend', 'previous_adverse_event_count', 'renal_impairment',
    'hepatic_impairment', 'polypharmacy_signal', 'prior_good_response',
    'prior_bad_response', 'time_since_med_change_days',
    *MEDICATION_FEATURES,
]

ADR_FEATURE_COLUMNS = OUTCOME_FEATURE_COLUMNS.copy()
DDI_FEATURE_COLUMNS = [
    'age', 'condition_count', 'current_med_count', 'egfr', 'systolic_bp',
    'bilirubin', 'polypharmacy_signal', 'previous_adverse_event_count',
    'renal_impairment', 'hepatic_impairment', 'co_prescribed_interaction_risk',
    'time_since_med_change_days', 'target_med_class_risk',
    'graph_degree', 'graph_neighbor_weight', 'graph_path_strength', 'graph_centrality'
]


@dataclass
class MedicationModelPrediction:
    outcome_label: str
    outcome_probabilities: Dict[str, float]
    adr_label: str
    adr_probabilities: Dict[str, float]
    combined_risk_score: int
    interaction_risk: str
    ddi_findings: List[Dict[str, Any]]
    feature_importance: Dict[str, float]


def _normalize_name(value: str) -> str:
    return value.lower().strip().replace(' ', '_').replace('-', '_')


def _canonical_drug_name(drug_name: str) -> str:
    cleaned = _normalize_name(drug_name)
    aliases = {
        'metformin_hydrochloride': 'metformin',
        'metformin': 'metformin',
        'lisinopril': 'lisinopril',
        'atorvastatin': 'atorvastatin',
        'atorvastatin_calcium': 'atorvastatin',
        'warfarin_sodium': 'warfarin',
        'warfarin': 'warfarin',
        'furosemide': 'furosemide',
        'metoprolol': 'metoprolol',
        'gabapentin': 'gabapentin',
        'insulin_glargine': 'insulin_glargine',
        'sertraline': 'sertraline',
        'omeprazole': 'omeprazole',
        'prednisone': 'prednisone',
        'levothyroxine': 'levothyroxine',
    }
    return aliases.get(cleaned, cleaned)


def _generate_demographic_profile(rng: np.random.Generator) -> Dict[str, Any]:
    age = int(rng.integers(18, 90))
    sex = rng.choice(['male', 'female', 'not_recorded'])
    condition_count = int(rng.integers(1, 6))
    current_med_count = int(rng.integers(0, 5))
    return {
        'age': age,
        'male': int(sex == 'male'),
        'female': int(sex == 'female'),
        'condition_count': condition_count,
        'current_med_count': current_med_count,
        'sex': sex,
    }


def _generate_medication_dataset(n_samples: int = 2400, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows: List[Dict[str, Any]] = []
    med_names = list(MEDICATION_FEATURES)

    for _ in range(n_samples):
        profile = _generate_demographic_profile(rng)
        age = profile['age']
        current_med_count = profile['current_med_count']
        egfr = float(np.clip(rng.normal(72, 24), 15, 120))
        systolic_bp = float(np.clip(rng.normal(128, 18), 80, 190))
        diastolic_bp = float(np.clip(rng.normal(78, 12), 50, 110))
        heart_rate = float(np.clip(rng.normal(74, 16), 45, 130))
        glucose = float(np.clip(rng.normal(110, 35), 60, 260))
        potassium = float(np.clip(rng.normal(4.2, 0.7), 2.5, 6.5))
        inr = float(np.clip(rng.normal(2.1, 1.1), 1.0, 5.0))
        bilirubin = float(np.clip(rng.normal(0.9, 0.5), 0.3, 3.2))
        albumin = float(np.clip(rng.normal(4.0, 0.6), 2.2, 5.2))
        hemoglobin = float(np.clip(rng.normal(12.8, 2.1), 7.0, 17.0))
        weight_kg = float(np.clip(rng.normal(78, 19), 40, 150))

        prior_bad_response = int(rng.random() < 0.18)
        prior_good_response = int(rng.random() < 0.34)
        previous_adverse_event_count = int(rng.integers(0, 3))
        renal_impairment = int(egfr < 50)
        hepatic_impairment = int(bilirubin > 1.8 or albumin < 3.2)
        polypharmacy_signal = int(current_med_count >= 3)
        drug_response_trend = float(np.clip(rng.normal(0.0, 1.2), -3, 3))
        systolic_bp_trend = float(np.clip(rng.normal(4.0, 12.0), -20, 30))
        egfr_change = float(np.clip(rng.normal(-3.0, 8.0), -25, 10))
        bilirubin_trend = float(np.clip(rng.normal(0.2, 0.9), -1.5, 2.0))
        glucose_trend = float(np.clip(rng.normal(2.0, 12.0), -25, 40))
        time_since_med_change_days = float(rng.integers(0, 180))

        target_med = rng.choice(med_names)
        graph_features = graph_risk_features(target_med, [med for med in med_names if med != target_med][:current_med_count], build_drug_knowledge_graph())
        row = {
            'age': age,
            'male': profile['male'],
            'female': profile['female'],
            'condition_count': profile['condition_count'],
            'current_med_count': current_med_count,
            'egfr': egfr,
            'systolic_bp': systolic_bp,
            'diastolic_bp': diastolic_bp,
            'heart_rate': heart_rate,
            'glucose': glucose,
            'potassium': potassium,
            'inr': inr,
            'bilirubin': bilirubin,
            'albumin': albumin,
            'hemoglobin': hemoglobin,
            'weight_kg': weight_kg,
            'systolic_bp_trend': systolic_bp_trend,
            'egfr_change': egfr_change,
            'bilirubin_trend': bilirubin_trend,
            'glucose_trend': glucose_trend,
            'drug_response_trend': drug_response_trend,
            'previous_adverse_event_count': previous_adverse_event_count,
            'renal_impairment': renal_impairment,
            'hepatic_impairment': hepatic_impairment,
            'polypharmacy_signal': polypharmacy_signal,
            'prior_good_response': prior_good_response,
            'prior_bad_response': prior_bad_response,
            'time_since_med_change_days': time_since_med_change_days,
            **graph_features,
        }

        for med in med_names:
            row[med] = int(med == target_med)

        # Outcome label from a clinically meaningful risk score.
        outcome_score = 0.52
        outcome_score += 0.10 * (age >= 70)
        outcome_score += 0.08 * renal_impairment
        outcome_score += 0.09 * hepatic_impairment
        outcome_score += 0.07 * polypharmacy_signal
        outcome_score += 0.06 * prior_bad_response
        outcome_score += 0.10 * (previous_adverse_event_count >= 1)
        outcome_score += 0.12 * (target_med in {'warfarin', 'furosemide', 'gabapentin'})
        outcome_score -= 0.08 * prior_good_response
        outcome_score -= 0.07 * (egfr >= 60 and target_med in {'metformin', 'lisinopril', 'atorvastatin'})
        outcome_score += 0.13 * (glucose < 80 and target_med == 'metformin')
        outcome_score += 0.12 * (potassium > 5.1 and target_med == 'lisinopril')
        outcome_score += 0.14 * (inr > 3.2 and target_med == 'warfarin')
        if drug_response_trend < -1.0:
            outcome_score += 0.10
        if systolic_bp_trend > 15 and target_med == 'lisinopril':
            outcome_score += 0.08
        outcome_score = float(np.clip(outcome_score, 0.0, 1.0))

        if outcome_score > 0.68:
            outcome_label = 'respond_well'
        elif outcome_score > 0.38:
            outcome_label = 'limited_or_no_response'
        else:
            outcome_label = 'worsening_or_intolerance'

        adr_score = 0.22
        adr_score += 0.20 * (age >= 75)
        adr_score += 0.18 * renal_impairment
        adr_score += 0.12 * hepatic_impairment
        adr_score += 0.10 * polypharmacy_signal
        adr_score += 0.12 * (previous_adverse_event_count >= 1)
        adr_score += 0.10 * prior_bad_response
        adr_score += 0.10 * (target_med in {'warfarin', 'gabapentin', 'furosemide', 'lisinopril'})
        adr_score += 0.08 * (systolic_bp >= 160)
        adr_score += 0.08 * (egfr_change < -10)
        adr_score = float(np.clip(adr_score, 0.0, 1.0))
        if adr_score > 0.72:
            adr_label = 'high'
        elif adr_score > 0.42:
            adr_label = 'moderate'
        else:
            adr_label = 'low'

        interaction_risk = 0.0
        co_prescribed_interaction_risk = 0.0
        for interaction in DRUG_INTERACTIONS:
            if _canonical_drug_name(interaction.drug_a) == _canonical_drug_name(target_med):
                co_prescribed_interaction_risk = max(co_prescribed_interaction_risk, {'contraindicated': 1.0, 'major': 0.8, 'moderate': 0.55, 'minor': 0.25, 'unknown': 0.1}.get(interaction.severity.value, 0.1))
        if co_prescribed_interaction_risk >= 0.8:
            ddi_label = 'major'
        elif co_prescribed_interaction_risk >= 0.5:
            ddi_label = 'moderate'
        elif co_prescribed_interaction_risk >= 0.2:
            ddi_label = 'minor'
        else:
            ddi_label = 'none'

        interaction_risk = {'none': 0.05, 'minor': 0.25, 'moderate': 0.55, 'major': 0.9}[ddi_label]
        row.update({
            'co_prescribed_interaction_risk': co_prescribed_interaction_risk,
            'target_med_class_risk': 1.0 if target_med in {'warfarin', 'gabapentin', 'furosemide'} else 0.4,
            'ddi_label': ddi_label,
            'outcome_label': outcome_label,
            'adr_label': adr_label,
            'interaction_risk_score': interaction_risk,
        })
        rows.append(row)

    return pd.DataFrame(rows)


def _ensure_model_dir() -> None:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)


def _safe_multiclass_auc(y_true: Sequence[str], y_prob: np.ndarray, labels: Sequence[str]) -> float:
    if len(np.unique(y_true)) < 2:
        return 0.0
    try:
        return float(roc_auc_score(y_true, y_prob, multi_class='ovr', average='weighted', labels=list(labels)))
    except ValueError:
        return 0.0


def train_medication_models() -> Dict[str, Any]:
    """Train and persist dedicated medication outcome, ADR, and DDI models."""
    _ensure_model_dir()
    df = _generate_medication_dataset()

    outcome_X = df[OUTCOME_FEATURE_COLUMNS]
    outcome_y = df['outcome_label']
    X_train_o, X_test_o, y_train_o, y_test_o = train_test_split(
        outcome_X, outcome_y, test_size=0.2, random_state=42, stratify=outcome_y
    )
    outcome_model = RandomForestClassifier(n_estimators=400, random_state=42, class_weight='balanced_subsample', min_samples_leaf=2)
    outcome_model.fit(X_train_o, y_train_o)
    outcome_pred = outcome_model.predict(X_test_o)
    outcome_prob = outcome_model.predict_proba(X_test_o)
    outcome_metrics = {
        'accuracy': round(float(accuracy_score(y_test_o, outcome_pred)), 4),
        'f1_weighted': round(float(f1_score(y_test_o, outcome_pred, average='weighted')), 4),
        'precision_weighted': round(float(precision_score(y_test_o, outcome_pred, average='weighted', zero_division=0)), 4),
        'recall_weighted': round(float(recall_score(y_test_o, outcome_pred, average='weighted', zero_division=0)), 4),
        'roc_auc_weighted': round(_safe_multiclass_auc(y_test_o, outcome_prob, OUTCOME_LABELS), 4),
        'average_precision_weighted': round(float(average_precision_score(
            pd.get_dummies(pd.Categorical(y_test_o, categories=OUTCOME_LABELS)).reindex(columns=OUTCOME_LABELS, fill_value=0).to_numpy(),
            outcome_prob,
            average='weighted'
        )), 4),
        'class_distribution': {k: int((y_test_o == k).sum()) for k in OUTCOME_LABELS},
    }

    adr_X = df[ADR_FEATURE_COLUMNS]
    adr_y = df['adr_label']
    X_train_a, X_test_a, y_train_a, y_test_a = train_test_split(
        adr_X, adr_y, test_size=0.2, random_state=42, stratify=adr_y
    )
    adr_model = RandomForestClassifier(n_estimators=400, random_state=42, class_weight='balanced_subsample', min_samples_leaf=2)
    adr_model.fit(X_train_a, y_train_a)
    adr_pred = adr_model.predict(X_test_a)
    adr_prob = adr_model.predict_proba(X_test_a)
    adr_metrics = {
        'accuracy': round(float(accuracy_score(y_test_a, adr_pred)), 4),
        'f1_weighted': round(float(f1_score(y_test_a, adr_pred, average='weighted')), 4),
        'precision_weighted': round(float(precision_score(y_test_a, adr_pred, average='weighted', zero_division=0)), 4),
        'recall_weighted': round(float(recall_score(y_test_a, adr_pred, average='weighted', zero_division=0)), 4),
        'roc_auc_weighted': round(_safe_multiclass_auc(y_test_a, adr_prob, ADR_LABELS), 4),
        'average_precision_weighted': round(float(average_precision_score(
            pd.get_dummies(pd.Categorical(y_test_a, categories=ADR_LABELS)).reindex(columns=ADR_LABELS, fill_value=0).to_numpy(),
            adr_prob,
            average='weighted'
        )), 4),
        'class_distribution': {k: int((y_test_a == k).sum()) for k in ADR_LABELS},
    }

    ddi_X = df[DDI_FEATURE_COLUMNS]
    ddi_y = df['ddi_label']
    X_train_d, X_test_d, y_train_d, y_test_d = train_test_split(
        ddi_X, ddi_y, test_size=0.2, random_state=42, stratify=ddi_y
    )
    ddi_model = RandomForestClassifier(n_estimators=350, random_state=42, class_weight='balanced_subsample', min_samples_leaf=2)
    ddi_model.fit(X_train_d, y_train_d)
    ddi_pred = ddi_model.predict(X_test_d)
    ddi_prob = ddi_model.predict_proba(X_test_d)
    ddi_metrics = {
        'accuracy': round(float(accuracy_score(y_test_d, ddi_pred)), 4),
        'f1_weighted': round(float(f1_score(y_test_d, ddi_pred, average='weighted')), 4),
        'precision_weighted': round(float(precision_score(y_test_d, ddi_pred, average='weighted', zero_division=0)), 4),
        'recall_weighted': round(float(recall_score(y_test_d, ddi_pred, average='weighted', zero_division=0)), 4),
        'roc_auc_weighted': round(_safe_multiclass_auc(y_test_d, ddi_prob, DDI_LABELS), 4),
        'class_distribution': {k: int((y_test_d == k).sum()) for k in DDI_LABELS},
    }

    outcome_bundle = {'model': outcome_model, 'feature_names': OUTCOME_FEATURE_COLUMNS, 'labels': OUTCOME_LABELS, 'metrics': outcome_metrics, 'trained_at': pd.Timestamp.utcnow().isoformat()}
    adr_bundle = {'model': adr_model, 'feature_names': ADR_FEATURE_COLUMNS, 'labels': ADR_LABELS, 'metrics': adr_metrics, 'trained_at': pd.Timestamp.utcnow().isoformat()}
    ddi_bundle = {'model': ddi_model, 'feature_names': DDI_FEATURE_COLUMNS, 'labels': DDI_LABELS, 'metrics': ddi_metrics, 'trained_at': pd.Timestamp.utcnow().isoformat()}

    joblib.dump(outcome_bundle, OUTCOME_MODEL_PATH)
    joblib.dump(adr_bundle, ADR_MODEL_PATH)
    joblib.dump(ddi_bundle, DDI_MODEL_PATH)

    return {
        'outcome_model': OUTCOME_MODEL_PATH.name,
        'adr_model': ADR_MODEL_PATH.name,
        'ddi_model': DDI_MODEL_PATH.name,
        'outcome_metrics': outcome_metrics,
        'adr_metrics': adr_metrics,
        'ddi_metrics': ddi_metrics,
    }


def _feature_row_for_payload(payload: Dict[str, Any], medication_name: str) -> pd.Series:
    conditions = [str(item).strip() for item in payload.get('conditions', []) if str(item).strip()]
    current_meds = [str(item).strip() for item in payload.get('current_medications', []) if str(item).strip()]
    target_med = _canonical_drug_name(medication_name)
    sex_label = str(payload.get('sex', '')).lower()
    egfr = float(payload.get('egfr', 70) or 70)
    response_text = str(payload.get('previous_response', '')).lower()

    feature_values: Dict[str, Any] = {
        'age': float(payload.get('age', 60) or 60),
        'male': 1.0 if sex_label == 'male' else 0.0,
        'female': 1.0 if sex_label == 'female' else 0.0,
        'condition_count': float(len(conditions)),
        'current_med_count': float(len(current_meds)),
        'egfr': egfr,
        'systolic_bp': float(payload.get('vitals', {}).get('systolic_bp', payload.get('vitals', {}).get('blood_pressure_systolic', 128)) or 128),
        'diastolic_bp': float(payload.get('vitals', {}).get('diastolic_bp', 78) or 78),
        'heart_rate': float(payload.get('vitals', {}).get('heart_rate', 74) or 74),
        'glucose': float(payload.get('labs', {}).get('glucose', payload.get('labs', {}).get('blood_glucose', 110)) or 110),
        'potassium': float(payload.get('labs', {}).get('potassium', 4.2) or 4.2),
        'inr': float(payload.get('labs', {}).get('inr', 2.1) or 2.1),
        'bilirubin': float(payload.get('labs', {}).get('bilirubin', 0.9) or 0.9),
        'albumin': float(payload.get('labs', {}).get('albumin', 4.0) or 4.0),
        'hemoglobin': float(payload.get('labs', {}).get('hemoglobin', 12.8) or 12.8),
        'weight_kg': float(payload.get('weight_kg', payload.get('vitals', {}).get('weight', 78)) or 78),
        'systolic_bp_trend': float(payload.get('digital_twin', {}).get('systolic_bp_trend', 0.0) or 0.0),
        'egfr_change': float(payload.get('digital_twin', {}).get('egfr_change', 0.0) or 0.0),
        'bilirubin_trend': float(payload.get('digital_twin', {}).get('bilirubin_trend', 0.0) or 0.0),
        'glucose_trend': float(payload.get('digital_twin', {}).get('glucose_trend', 0.0) or 0.0),
        'drug_response_trend': float(payload.get('digital_twin', {}).get('drug_response_trend', 0.0) or 0.0),
        'previous_adverse_event_count': 1.0 if 'adverse' in response_text else 0.0,
        'renal_impairment': 1.0 if egfr < 50 else 0.0,
        'hepatic_impairment': 1.0 if str(payload.get('hepatic_impairment', '')).lower() in {'moderate', 'severe', 'child-pugh b', 'child-pugh c'} else 0.0,
        'polypharmacy_signal': 1.0 if len(current_meds) >= 3 else 0.0,
        'prior_good_response': 1.0 if any(word in response_text for word in ['good', 'improved', 'responded', 'stable']) else 0.0,
        'prior_bad_response': 1.0 if any(word in response_text for word in ['worse', 'adverse', 'failed', 'intolerant']) else 0.0,
        'time_since_med_change_days': float(payload.get('digital_twin', {}).get('time_since_med_change_days', 30) or 30),
    }
    for med in MEDICATION_FEATURES:
        feature_values[med] = 1.0 if _canonical_drug_name(med) == target_med else 0.0

    for med in current_meds:
        med_key = _canonical_drug_name(med)
        if med_key in feature_values:
            feature_values[med_key] = 1.0

    co_prescribed_interaction_risk = 0.0
    for interaction in DRUG_INTERACTIONS:
        if _canonical_drug_name(interaction.drug_a) == target_med:
            co_prescribed_interaction_risk = max(
                co_prescribed_interaction_risk,
                {'contraindicated': 1.0, 'major': 0.8, 'moderate': 0.55, 'minor': 0.25, 'unknown': 0.1}.get(interaction.severity.value, 0.1),
            )
    graph_features = graph_risk_features(target_med, current_meds, build_drug_knowledge_graph())
    feature_values.update({
        'co_prescribed_interaction_risk': float(co_prescribed_interaction_risk),
        'target_med_class_risk': 1.0 if target_med in {'warfarin', 'gabapentin', 'furosemide'} else 0.4,
        'graph_degree': float(graph_features['graph_degree']),
        'graph_neighbor_weight': float(graph_features['graph_neighbor_weight']),
        'graph_path_strength': float(graph_features['graph_path_strength']),
        'graph_centrality': float(graph_features['graph_centrality']),
    })
    result = pd.Series(feature_values)
    return result.reindex(OUTCOME_FEATURE_COLUMNS if len(result.index) >= len(OUTCOME_FEATURE_COLUMNS) else OUTCOME_FEATURE_COLUMNS, fill_value=0.0)


def _ddi_findings_for_payload(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    target_med = _canonical_drug_name(str(payload.get('medication_name', '')))
    meds = [target_med] + [_canonical_drug_name(item) for item in payload.get('current_medications', []) if str(item).strip()]
    findings: List[Dict[str, Any]] = []
    seen = set()
    for interaction in DRUG_INTERACTIONS:
        left = _canonical_drug_name(interaction.drug_a)
        right = _canonical_drug_name(interaction.drug_b)
        if left in meds and right in meds:
            pair = tuple(sorted((left, right)))
            if pair not in seen:
                seen.add(pair)
                findings.append({
                    'drug_a': interaction.drug_a,
                    'drug_b': interaction.drug_b,
                    'severity': interaction.severity.value,
                    'mechanism': interaction.mechanism,
                    'clinical_effect': interaction.clinical_effect,
                    'management': interaction.management,
                    'evidence_level': interaction.evidence_level,
                })
    return findings


class MedicationEvidenceError(ValueError):
    """An incomplete class contract cannot support a combined score."""


def _probabilities(bundle, row, expected):
    model = bundle['model']
    classes = list(model.classes_)
    labels = list(bundle['labels'])
    if (len(set(classes)) != len(classes) or set(classes) != set(expected)
            or labels != list(expected) or list(row.index) != list(bundle['feature_names'])):
        raise MedicationEvidenceError("Unsupported medication model contract")
    values = np.asarray(model.predict_proba(row.to_frame().T))
    if (values.shape != (1, len(classes)) or not np.isfinite(values).all()
            or not ((0 <= values) & (values <= 1)).all()
            or not np.isclose(values.sum(), 1.0)):
        raise MedicationEvidenceError("Invalid medication probability vector")
    by_class = dict(zip(classes, values[0].round(4), strict=True))
    return {label: float(by_class[label]) for label in labels}


def predict_medication_intelligence(payload: Dict[str, Any]) -> MedicationModelPrediction:
    outcome_bundle = load_verified_joblib(OUTCOME_MODEL_PATH)
    adr_bundle = load_verified_joblib(ADR_MODEL_PATH)
    ddi_bundle = load_verified_joblib(DDI_MODEL_PATH)

    outcome_model = outcome_bundle['model']
    adr_model = adr_bundle['model']
    ddi_model = ddi_bundle['model']

    feature_vector = _feature_row_for_payload(payload, payload.get('medication_name', ''))
    outcome_probabilities = _probabilities(outcome_bundle, feature_vector, OUTCOME_LABELS)
    adr_probabilities = _probabilities(adr_bundle, feature_vector, ADR_LABELS)
    outcome_label = outcome_model.predict(feature_vector.to_frame().T)[0]
    adr_label = adr_model.predict(feature_vector.to_frame().T)[0]

    graph_features = graph_risk_features(payload.get('medication_name', ''), payload.get('current_medications', []), build_drug_knowledge_graph())
    ddi_row = pd.Series({
        'age': feature_vector.get('age', 60),
        'condition_count': feature_vector.get('condition_count', 1),
        'current_med_count': feature_vector.get('current_med_count', 0),
        'egfr': feature_vector.get('egfr', 70),
        'systolic_bp': feature_vector.get('systolic_bp', 128),
        'bilirubin': feature_vector.get('bilirubin', 0.9),
        'polypharmacy_signal': feature_vector.get('polypharmacy_signal', 0),
        'previous_adverse_event_count': feature_vector.get('previous_adverse_event_count', 0),
        'renal_impairment': feature_vector.get('renal_impairment', 0),
        'hepatic_impairment': feature_vector.get('hepatic_impairment', 0),
        'co_prescribed_interaction_risk': feature_vector.get('co_prescribed_interaction_risk', 0.0),
        'time_since_med_change_days': feature_vector.get('time_since_med_change_days', 30),
        'target_med_class_risk': feature_vector.get('target_med_class_risk', 0.4),
        'graph_degree': graph_features.get('graph_degree', 0.0),
        'graph_neighbor_weight': graph_features.get('graph_neighbor_weight', 0.0),
        'graph_path_strength': graph_features.get('graph_path_strength', 0.0),
        'graph_centrality': graph_features.get('graph_centrality', 0.0),
    }).reindex(DDI_FEATURE_COLUMNS, fill_value=0.0)
    ddi_probabilities = _probabilities(ddi_bundle, ddi_row, DDI_LABELS)
    ddi_label = ddi_model.predict(ddi_row.to_frame().T)[0]
    ddi_findings = _ddi_findings_for_payload(payload)

    if ddi_findings:
        highest = max(ddi_findings, key=lambda item: {'contraindicated': 4, 'major': 3, 'moderate': 2, 'minor': 1, 'unknown': 0}.get(item['severity'], 0))
        interaction_risk = highest['severity']
    else:
        interaction_risk = ddi_label if ddi_label != 'none' else 'none'

    combined_risk_score = int(round((outcome_probabilities.get('worsening_or_intolerance', 0.0) * 100) * 0.55 + (adr_probabilities.get('high', 0.0) * 100) * 0.35 + (ddi_probabilities.get(ddi_label, 0.0) * 100) * 0.10))
    if ddi_findings:
        combined_risk_score = min(100, combined_risk_score + (5 if interaction_risk in {'minor', 'moderate'} else 12 if interaction_risk in {'major'} else 18))

    feature_importance = {}
    for name, value in zip(outcome_bundle['feature_names'], outcome_model.feature_importances_):
        feature_importance[name] = round(float(value), 4)

    return MedicationModelPrediction(
        outcome_label=outcome_label,
        outcome_probabilities={k: float(v) for k, v in outcome_probabilities.items()},
        adr_label=adr_label,
        adr_probabilities={k: float(v) for k, v in adr_probabilities.items()},
        combined_risk_score=combined_risk_score,
        interaction_risk=interaction_risk,
        ddi_findings=ddi_findings,
        feature_importance=dict(sorted(feature_importance.items(), key=lambda item: item[1], reverse=True)[:8]),
    )


if __name__ == '__main__':
    result = train_medication_models()
    print(json.dumps(result, indent=2))
