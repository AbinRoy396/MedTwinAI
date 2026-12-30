"""Versioned research adapter. Preserve the archived training source byte for byte."""

from typing import Any, Dict
import numpy as np
import pandas as pd
from ai.model_artifacts import load_verified_joblib
from ai.drugs.knowledge_graph import build_drug_knowledge_graph, graph_risk_features
from .medication_ml import (
    ADR_LABELS,
    ADR_MODEL_PATH,
    DDI_FEATURE_COLUMNS,
    DDI_LABELS,
    DDI_MODEL_PATH,
    OUTCOME_LABELS,
    OUTCOME_MODEL_PATH,
    MedicationModelPrediction,
    _ddi_findings_for_payload,
    _feature_row_for_payload,
)


class MedicationEvidenceError(ValueError):
    """An incomplete class contract cannot support a combined score."""


def _probabilities(bundle, row, expected):
    try:
        return _checked_probabilities(bundle, row, expected)
    except MedicationEvidenceError:
        raise
    except (KeyError, TypeError, AttributeError, ValueError, OverflowError) as exc:
        raise MedicationEvidenceError("Invalid medication evidence") from exc


def _checked_probabilities(bundle, row, expected):
    model = bundle["model"]
    classes = list(model.classes_)
    labels = list(bundle["labels"])
    if (
        not isinstance(bundle["labels"], (list, tuple))
        or not isinstance(bundle["feature_names"], (list, tuple))
        or not isinstance(row, pd.Series)
        or row.empty
        or not row.index.is_unique
        or any(not isinstance(k, str) or not k.strip() for k in row.index)
        or any(not isinstance(k, str) for k in classes)
        or row.dtype.kind not in "iuf"
        or not np.isfinite(row.to_numpy(dtype=float)).all()
        or list(getattr(model, "feature_names_in_", row.index)) != list(row.index)
        or getattr(model, "n_features_in_", len(row)) != len(row)
        or len(set(classes)) != len(classes)
        or set(classes) != set(expected)
        or labels != list(expected)
        or list(row.index) != list(bundle["feature_names"])
    ):
        raise MedicationEvidenceError("Unsupported medication model contract")
    values = np.asarray(model.predict_proba(row.to_frame().T))
    if (
        values.shape != (1, len(classes))
        or values.dtype.kind not in "iuf"
        or not np.isfinite(values).all()
        or not ((0 <= values) & (values <= 1)).all()
        or not np.isclose(values.sum(), 1.0, rtol=0, atol=1e-8)
    ):
        raise MedicationEvidenceError("Invalid medication probability vector")
    by_class = dict(zip(classes, values[0].round(4), strict=True))
    return {label: float(by_class[label]) for label in labels}


def predict_medication_intelligence(
    payload: Dict[str, Any],
) -> MedicationModelPrediction:
    try:
        ddi_bundle = load_verified_joblib(DDI_MODEL_PATH)
        ddi_model = ddi_bundle["model"]
        if set(ddi_model.classes_) != set(DDI_LABELS):
            raise MedicationEvidenceError("Incomplete interaction classes")
        outcome_bundle = load_verified_joblib(OUTCOME_MODEL_PATH)
        adr_bundle = load_verified_joblib(ADR_MODEL_PATH)
        outcome_model = outcome_bundle["model"]
        adr_model = adr_bundle["model"]
    except MedicationEvidenceError:
        raise
    except (OSError, ValueError, EOFError, KeyError, TypeError, AttributeError) as exc:
        raise MedicationEvidenceError("Medication artifacts unavailable") from exc

    feature_vector = _feature_row_for_payload(
        payload, payload.get("medication_name", "")
    )
    outcome_probabilities = _probabilities(
        outcome_bundle, feature_vector, OUTCOME_LABELS
    )
    adr_probabilities = _probabilities(adr_bundle, feature_vector, ADR_LABELS)
    outcome_label = outcome_model.predict(feature_vector.to_frame().T)[0]
    adr_label = adr_model.predict(feature_vector.to_frame().T)[0]

    graph_features = graph_risk_features(
        payload.get("medication_name", ""),
        payload.get("current_medications", []),
        build_drug_knowledge_graph(),
    )
    ddi_row = pd.Series(
        {
            "age": feature_vector.get("age", 60),
            "condition_count": feature_vector.get("condition_count", 1),
            "current_med_count": feature_vector.get("current_med_count", 0),
            "egfr": feature_vector.get("egfr", 70),
            "systolic_bp": feature_vector.get("systolic_bp", 128),
            "bilirubin": feature_vector.get("bilirubin", 0.9),
            "polypharmacy_signal": feature_vector.get("polypharmacy_signal", 0),
            "previous_adverse_event_count": feature_vector.get(
                "previous_adverse_event_count", 0
            ),
            "renal_impairment": feature_vector.get("renal_impairment", 0),
            "hepatic_impairment": feature_vector.get("hepatic_impairment", 0),
            "co_prescribed_interaction_risk": feature_vector.get(
                "co_prescribed_interaction_risk", 0.0
            ),
            "time_since_med_change_days": feature_vector.get(
                "time_since_med_change_days", 30
            ),
            "target_med_class_risk": feature_vector.get("target_med_class_risk", 0.4),
            "graph_degree": graph_features.get("graph_degree", 0.0),
            "graph_neighbor_weight": graph_features.get("graph_neighbor_weight", 0.0),
            "graph_path_strength": graph_features.get("graph_path_strength", 0.0),
            "graph_centrality": graph_features.get("graph_centrality", 0.0),
        }
    ).reindex(DDI_FEATURE_COLUMNS, fill_value=0.0)
    ddi_probabilities = _probabilities(ddi_bundle, ddi_row, DDI_LABELS)
    ddi_label = ddi_model.predict(ddi_row.to_frame().T)[0]
    ddi_findings = _ddi_findings_for_payload(payload)

    if ddi_findings:
        highest = max(
            ddi_findings,
            key=lambda item: {
                "contraindicated": 4,
                "major": 3,
                "moderate": 2,
                "minor": 1,
                "unknown": 0,
            }.get(item["severity"], 0),
        )
        interaction_risk = highest["severity"]
    else:
        interaction_risk = ddi_label if ddi_label != "none" else "none"

    combined_risk_score = int(
        round(
            (outcome_probabilities.get("worsening_or_intolerance", 0.0) * 100) * 0.55
            + (adr_probabilities.get("high", 0.0) * 100) * 0.35
            + (ddi_probabilities.get(ddi_label, 0.0) * 100) * 0.10
        )
    )
    if ddi_findings:
        combined_risk_score = min(
            100,
            combined_risk_score
            + (
                5
                if interaction_risk in {"minor", "moderate"}
                else 12
                if interaction_risk in {"major"}
                else 18
            ),
        )

    feature_importance = {}
    for name, value in zip(
        outcome_bundle["feature_names"], outcome_model.feature_importances_
    ):
        feature_importance[name] = round(float(value), 4)

    return MedicationModelPrediction(
        outcome_label=outcome_label,
        outcome_probabilities={k: float(v) for k, v in outcome_probabilities.items()},
        adr_label=adr_label,
        adr_probabilities={k: float(v) for k, v in adr_probabilities.items()},
        combined_risk_score=combined_risk_score,
        interaction_risk=interaction_risk,
        ddi_findings=ddi_findings,
        feature_importance=dict(
            sorted(feature_importance.items(), key=lambda item: item[1], reverse=True)[
                :8
            ]
        ),
    )
