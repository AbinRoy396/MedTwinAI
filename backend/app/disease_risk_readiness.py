"""Phase 5A internal readiness over authorized, committed longitudinal snapshots."""

from dataclasses import dataclass
from enum import Enum
from hashlib import sha256

from pydantic import TypeAdapter, ValidationError

from ai.diseases.feature_schemas import FEATURE_MODELS, get_model_schema
from ai.model_artifacts import ArtifactVerificationError, MODEL_ROOT, verified_artifact
from ai.model_registry import get_model_metadata

from .longitudinal_risk_inputs import CKD_MEASUREMENTS, FEATURE_CONTEXT
from .longitudinal_state import LongitudinalState, Observation, StateInputError
from .longitudinal_trends import TrendSummary


class ReadinessStatus(str, Enum):
    READY = "READY"
    MISSING_FEATURES = "MISSING_FEATURES"
    INCOMPATIBLE_EVIDENCE = "INCOMPATIBLE_EVIDENCE"
    UNSUPPORTED_MODEL = "UNSUPPORTED_MODEL"
    ARTIFACT_UNAVAILABLE = "ARTIFACT_UNAVAILABLE"
    CONTRACT_UNRESOLVED = "CONTRACT_UNRESOLVED"


@dataclass(frozen=True)
class ModelContract:
    model_id: str
    version: str
    artifact: str
    feature_order: tuple[str, ...]
    evidence_status: str
    unresolved: tuple[str, ...]
    threshold: float | None


# Observed from manifest-approved release artifacts. The heart API schema
# includes six additional fields that the fitted pipeline does not consume.
HEART_ORDER = ("age", "sex", "cp", "trestbps", "chol", "fbs", "restecg")
RELEASES = {
    "heart-disease": ("3.0", "heart_disease_benchmark.joblib", 0.4749999999999999),
    "diabetes": ("3.0", "diabetes_public.joblib", 0.29),
    "chronic-kidney-disease": ("3.0", "ckd_public.joblib", 0.4699999999999999),
    "liver-disease": ("3.0", "liver_disease_public.joblib", 0.7449999999999999),
    "pneumonia": ("3.0", "pneumonia_public.joblib", 0.73),
    "stroke-risk": ("1.0", "stroke_model.joblib", None),
    "sepsis": ("1.0", "sepsis_model.joblib", None),
}
UNRESOLVED = {
    "heart-disease": ("public_schema_artifact_mismatch", "benchmark_acquisition_and_population_unresolved"),
    "diabetes": ("ogtt_and_pedigree_provenance_unavailable", "benchmark_population_applicability_unresolved"),
    "chronic-kidney-disease": ("benchmark_specimens_methods_and_feature_timing_unresolved",),
    "liver-disease": ("benchmark_specimens_methods_and_feature_timing_unresolved",),
    "pneumonia": ("no_verified_benchmark_image_contract",),
    "stroke-risk": ("synthetic_demo_only",),
    "sepsis": ("synthetic_demo_only",),
}


def model_contract(model_id: str) -> ModelContract:
    metadata = get_model_metadata(model_id)
    version, artifact, threshold = RELEASES[model_id]
    unresolved = UNRESOLVED[model_id]
    if (metadata["version"], metadata["artifact"]) != (version, artifact):
        unresolved += ("unsupported_model_release",)
    order = HEART_ORDER if model_id == "heart-disease" else tuple(get_model_schema(model_id)["features"])
    return ModelContract(model_id, metadata["version"], metadata["artifact"], order,
                         metadata["status"], unresolved, threshold)


def artifact_integrity(contract: ModelContract) -> tuple[str | None, str | None]:
    if "unsupported_model_release" in contract.unresolved:
        return None, "unsupported_model_release"
    try:
        with verified_artifact(MODEL_ROOT / contract.artifact) as artifact:
            return sha256(artifact.getbuffer()).hexdigest(), None
    except FileNotFoundError:
        return None, "artifact_or_manifest_missing"
    except (ArtifactVerificationError, AttributeError, OSError, ValueError):
        return None, "artifact_integrity_unavailable"


@dataclass(frozen=True)
class FeatureResult:
    feature: str
    status: str
    reasons: tuple[str, ...]
    evidence: tuple[Observation, ...] = ()


@dataclass(frozen=True)
class ModelReadiness:
    patient_id: str
    snapshot_id: str
    contract: ModelContract
    status: ReadinessStatus
    features: tuple[FeatureResult, ...]
    artifact_digest: str | None
    blocking_reasons: tuple[str, ...]

    @property
    def available_features(self):
        return tuple(item.feature for item in self.features if item.status == "available")

    @property
    def missing_features(self):
        return tuple(item.feature for item in self.features if item.status == "missing")

    @property
    def incompatible_features(self):
        return tuple(item.feature for item in self.features if item.status == "incompatible")

    @property
    def unsupported_features(self):
        return tuple(item.feature for item in self.features if item.status == "unsupported")


LAB_MAPPINGS = {
    "chronic-kidney-disease": {
        **{feature: (code, unit) for feature, code, unit in CKD_MEASUREMENTS},
        "bgr": ("glucose", "mg/dL"),
        "sc": ("creatinine", "mg/dL"),
    },
    "diabetes": {"glucose": ("glucose", "mg/dL")},
}


def _feature(state, model_id, feature):
    mapping = LAB_MAPPINGS.get(model_id, {}).get(feature)
    if mapping is None:
        return FeatureResult(feature, "unsupported", ("no_verified_feature_mapping",))
    code, unit = mapping
    row = dict(state.latest).get(code)
    if row is None:
        related = tuple(item for item in state.timeline if item.code == code and
                        (not item.superseded_by or "unresolved_successor" in item.issues))
        # Identical same-time results are still withheld by Phase 3. Do not
        # override its eligibility or confuse duplicates with conflicting values.
        issues = tuple(sorted({issue for item in related for issue in item.issues}))
        if related:
            return FeatureResult(feature, "incompatible", issues or ("latest_observation_withheld",), related)
        return FeatureResult(feature, "missing", ("verified_observation_missing",))

    measurement = row.measurement
    timing, specimen, _ = FEATURE_CONTEXT.get((model_id, feature), (None, None, None))
    reasons = []
    if measurement.unit != unit:
        reasons.append("model_unit_mismatch")
    if measurement.effective is None or measurement.effective.precision != "instant":
        reasons.append("collection_instant_unverified")
    for actual, expected, label in (
        (measurement.context.specimen, specimen, "specimen"),
        (measurement.context.collection_timing, timing, "collection_timing"),
        (measurement.context.method, None, "measurement_method"),
    ):
        if actual is None or (expected is not None and actual != expected):
            reasons.append(f"model_{label}_unverified")
    field = FEATURE_MODELS[model_id].model_fields[feature]
    try:
        TypeAdapter(field.rebuild_annotation()).validate_python(measurement.value, strict=True)
    except ValidationError:
        reasons.append("model_feature_out_of_contract")
    return FeatureResult(feature, "incompatible" if reasons else "available", tuple(reasons), (row,))


def assess_model_readiness(patient_id: str, state: LongitudinalState, model_id: str, *,
                           trends: TrendSummary | None = None) -> ModelReadiness:
    """Accept only an internal snapshot from the authorized projection boundary."""
    if not patient_id or patient_id != state.patient_id or (trends is not None and
            (trends.patient_id, trends.source_snapshot_id) != (patient_id, state.snapshot_id)):
        raise StateInputError("patient_or_snapshot_scope_mismatch")
    contract = model_contract(model_id)
    features = tuple(_feature(state, model_id, name) for name in contract.feature_order)
    digest, artifact_error = artifact_integrity(contract)
    blockers = list(contract.unresolved)
    if artifact_error and artifact_error not in blockers:
        blockers.append(artifact_error)
    for status in ("missing", "incompatible", "unsupported"):
        if any(item.status == status for item in features):
            blockers.append(f"{status}_features")
    if contract.evidence_status == "synthetic_demo" or artifact_error == "unsupported_model_release":
        status = ReadinessStatus.UNSUPPORTED_MODEL
    elif artifact_error:
        status = ReadinessStatus.ARTIFACT_UNAVAILABLE
    elif any(item.status == "incompatible" for item in features):
        status = ReadinessStatus.INCOMPATIBLE_EVIDENCE
    elif contract.unresolved or any(item.status == "unsupported" for item in features):
        status = ReadinessStatus.CONTRACT_UNRESOLVED
    elif any(item.status == "missing" for item in features):
        status = ReadinessStatus.MISSING_FEATURES
    else:
        status = ReadinessStatus.READY
    return ModelReadiness(patient_id, state.snapshot_id, contract, status, features, digest, tuple(blockers))
