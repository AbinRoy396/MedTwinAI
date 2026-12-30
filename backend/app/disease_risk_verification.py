"""Offline synthetic model compatibility checks. Never called by a clinical reader."""

from dataclasses import dataclass
from importlib import import_module
from importlib.metadata import PackageNotFoundError, version
import warnings

from pydantic import TypeAdapter, ValidationError

from ai.diseases.feature_schemas import FEATURE_MODELS
from ai.model_artifacts import ArtifactVerificationError
from ai.served_contracts import FittedContractError

from .disease_risk_readiness import artifact_integrity, model_contract


MODEL_CLASSES = {
    "heart-disease": "HeartDiseaseModel",
    "diabetes": "DiabetesModel",
    "chronic-kidney-disease": "CKDModel",
    "liver-disease": "LiverDiseaseModel",
    "pneumonia": "PneumoniaModel",
    "stroke-risk": "StrokeRiskModel",
    "sepsis": "SepsisModel",
}


@dataclass(frozen=True)
class SyntheticVerification:
    model_id: str
    model_version: str
    artifact_digest: str | None
    status: str
    source: str = "synthetic_technical_fixture"


def verify_synthetic_inference(model_id: str, ordered_features: tuple[tuple[str, object], ...], *,
                               expected_version: str) -> SyntheticVerification:
    """Run the existing estimator locally and return only a compatibility disposition."""
    contract = model_contract(model_id)
    digest = None

    def result(status):
        return SyntheticVerification(model_id, contract.version, digest, status)

    if expected_version != contract.version or "unsupported_model_release" in contract.unresolved:
        return result("unsupported_model_release")
    if tuple(name for name, _ in ordered_features) != contract.feature_order:
        return result("incorrect_feature_order")
    try:
        fields = FEATURE_MODELS[model_id].model_fields
        payload = {name: TypeAdapter(fields[name].rebuild_annotation()).validate_python(value, strict=True)
                   for name, value in ordered_features}
    except ValidationError:
        return result("invalid_feature_values")
    if model_id == "diabetes" and (payload["skin_thickness"] == 0 or payload["insulin"] == 0):
        return result("preprocessing_would_impute")
    digest, error = artifact_integrity(contract)
    if error:
        return result(error)

    try:
        # This is the runtime tested with all seven release artifacts. Other
        # runtimes must be deliberately requalified before deserialization.
        if version("scikit-learn") != "1.7.2":
            return result("incompatible_framework_version")
        from sklearn.exceptions import InconsistentVersionWarning
    except (ImportError, PackageNotFoundError):
        return result("inference_dependency_unavailable")

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", InconsistentVersionWarning)
            models = import_module("ai.diseases.models")
            model = getattr(models, MODEL_CLASSES[model_id])()
            width = 784 if model_id == "pneumonia" else len(contract.feature_order)
            if (tuple(model.feature_names) != contract.feature_order or model.model.n_features_in_ != width
                    or tuple(model.model.classes_) != (0, 1)):
                return result("artifact_feature_contract_mismatch")
            if getattr(model, "threshold", None) != contract.threshold:
                return result("artifact_threshold_mismatch")
            prediction = model.predict(payload)
            output = prediction.prediction, prediction.confidence, prediction.decision_threshold
    except (ImportError, PackageNotFoundError):
        return result("inference_dependency_unavailable")
    except InconsistentVersionWarning:
        return result("incompatible_framework_version")
    except (ArtifactVerificationError, FileNotFoundError):
        return result("artifact_integrity_unavailable")
    except FittedContractError as error:
        return result(str(error))
    except Exception:
        return result("inference_failed")
    labels = ("Normal pattern", "Pneumonia pattern") if model_id == "pneumonia" else ("Low Risk", "High Risk")
    label, confidence, threshold = output
    if (label not in labels or type(confidence) is not int
            or not 0 <= confidence <= 100 or threshold != contract.threshold):
        return result("unexpected_inference_output")
    return result("verified")
