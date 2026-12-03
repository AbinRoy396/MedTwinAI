"""Prepare partial, provenance-linked feature sets without running models."""

from dataclasses import dataclass
from typing import Annotated

from pydantic import TypeAdapter, ValidationError

from ai.diseases.feature_schemas import FEATURE_MODELS, get_model_schema

from .longitudinal_state import ClinicalDate, LongitudinalState

# Exact documented measurement/unit matches only. Generic glucose and creatinine
# do not establish the sampling context required by the benchmark features.
CKD_MEASUREMENTS = (
    ("sod", "sodium", "mEq/L"), ("pot", "potassium", "mEq/L"), ("hemo", "hemoglobin", "g/dL"),
)
FEATURE_CONTEXT = {
    ("heart-disease", "trestbps"): ("resting", None, None),
    ("heart-disease", "restecg"): ("resting", None, None),
    ("heart-disease", "fbs"): ("fasting", None, "glucose"),
    ("heart-disease", "chol"): (None, "serum", None),
    ("heart-disease", "oldpeak"): ("exercise_relative_to_rest", None, None),
    ("heart-disease", "slope"): ("peak_exercise", None, None),
    ("heart-disease", "exang"): ("exercise", None, None),
    ("diabetes", "glucose"): ("two_hour_ogtt", "plasma", "glucose"),
    ("diabetes", "insulin"): ("two_hour", "serum", None),
    ("chronic-kidney-disease", "bgr"): ("random", None, "glucose"),
    ("chronic-kidney-disease", "sc"): (None, "serum", "creatinine"),
    ("sepsis", "lactate"): (None, "serum", None),
}


@dataclass(frozen=True)
class FeatureEvidence:
    feature: str
    value: int | float
    unit: str
    event_id: str
    receipt_id: str
    document_id: str
    review_id: str
    effective: ClinicalDate


@dataclass(frozen=True)
class FeatureReadiness:
    feature: str
    description: str
    status: str
    timing_requirement: str | None
    specimen_requirement: str | None
    limitations: tuple[str, ...]


@dataclass(frozen=True)
class RiskInputPreparation:
    model_id: str
    patient_id: str
    snapshot_id: str
    evidence: tuple[FeatureEvidence, ...]
    missing_features: tuple[str, ...]
    incompatible_features: tuple[tuple[str, str], ...]
    ready: bool
    feature_readiness: tuple[FeatureReadiness, ...]


def prepare_risk_inputs(state: LongitudinalState, model_id: str) -> RiskInputPreparation:
    model = FEATURE_MODELS.get(model_id)
    if model is None:
        raise ValueError("unsupported_risk_model")
    latest = dict(state.latest)
    evidence, incompatible = [], []
    for feature, code, unit in CKD_MEASUREMENTS if model_id == "chronic-kidney-disease" else ():
        row = latest.get(code)
        if row is None:
            continue
        if row.measurement.unit != unit:
            incompatible.append((feature, "model_unit_mismatch"))
            continue
        spec = model.model_fields[feature]
        feature_type = Annotated[spec.annotation, *spec.metadata] if spec.metadata else spec.annotation
        try:
            value = TypeAdapter(feature_type).validate_python(row.measurement.value)
        except ValidationError:
            incompatible.append((feature, "model_feature_out_of_contract"))
            continue
        evidence.append(FeatureEvidence(feature, value, unit, row.event_id, row.receipt_id,
                                        row.document_id, row.review_id, row.measurement.effective))
    inputs = {row.feature: row.value for row in evidence}
    missing = tuple(name for name, field in model.model_fields.items() if field.is_required() and name not in inputs)
    ready = not missing and not incompatible
    if ready:
        try:
            model.model_validate(inputs)
        except ValidationError:
            incompatible.append(("*", "model_input_out_of_contract"))
            ready = False
    descriptions = get_model_schema(model_id)["feature_descriptions"]
    blockers = dict(incompatible)
    features = []
    for name, field in model.model_fields.items():
        if not field.is_required():
            continue
        timing, specimen, related_code = FEATURE_CONTEXT.get((model_id, name), (None, None, None))
        row = latest.get(related_code)
        status = "available" if name in inputs else "missing"
        limitations = ()
        if name in blockers:
            status, limitations = "incompatible", (blockers[name],)
        elif row is not None:
            context = row.measurement.context
            limitations = tuple(reason for required, actual, reason in (
                (timing, context.collection_timing, "model_collection_timing_unverified"),
                (specimen, context.specimen, "model_specimen_unverified"),
            ) if required is not None and required != actual)
            if limitations:
                status = "incompatible"
            elif status == "missing":
                limitations = ("approved_feature_mapping_unavailable",)
        features.append(FeatureReadiness(name, descriptions.get(name, ""), status, timing, specimen, limitations))
    return RiskInputPreparation(model_id, state.patient_id, state.snapshot_id, tuple(evidence),
                                missing, tuple(incompatible), ready, tuple(features))
