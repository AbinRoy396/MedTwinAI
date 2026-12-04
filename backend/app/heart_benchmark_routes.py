"""Explicitly mounted research-only inference with the fitted seven-column contract."""
from datetime import datetime, timezone
import math

from fastapi import APIRouter, Depends, Request
from pydantic import ConfigDict, ValidationError, create_model
from starlette.concurrency import run_in_threadpool

from ai.diseases.feature_schemas import HeartDiseaseFeatures
from ai.diseases.models import HeartDiseaseModel
from . import workspace
from .disease_risk_readiness import HEART_ORDER, model_contract
from .document_integration import AuditRecord, scoped_actor
from .document_lifecycle import DocumentServiceError
from .document_routes import DocumentRoute, UploadTooLarge, media_type
from .medical_file_routes import bounded_stream


PATH = "/v2/patients/{patient_id}/research/heart-benchmark"
HeartBenchmarkInput = create_model(
    "HeartBenchmarkInput", __config__=ConfigDict(extra="forbid", strict=True),
    **{key: (HeartDiseaseFeatures.model_fields[key].annotation, HeartDiseaseFeatures.model_fields[key])
       for key in HEART_ORDER},
)


class HeartBenchmarkInference:
    def __init__(self, repository):
        self.repository = repository
        self.model = HeartDiseaseModel()
        self.contract = model_contract("heart-disease")
        if tuple(self.model.feature_names) != HEART_ORDER or self.model.threshold != self.contract.threshold:
            raise ValueError("heart_release_contract_mismatch")

    def evaluate(self, token, patient_id, features: HeartBenchmarkInput):
        with self.repository.transaction() as tx:
            actor = scoped_actor(tx, token, patient_id)
            values = features.model_dump()
            score = float(self.model.model.predict_proba(self.model._frame([values]))[0, 1])
            if not math.isfinite(score) or not 0 <= score <= 1:
                raise DocumentServiceError("temporarily_unavailable")
            scoped_actor(tx, token, patient_id)
            tx.audit(AuditRecord(patient_id, None, actor.actor_id, "isolated_heart_benchmark_inference",
                                 datetime.now(timezone.utc)), 200)
            return {
                "model_id": "heart-disease", "artifact_version": self.contract.version,
                "feature_contract": "uci-heart-seven-v1", "benchmark_positive_class_score": score,
                "benchmark_class_positive": score >= self.model.threshold, "threshold": self.model.threshold,
                "evidence_status": "retrospective_benchmark", "clinical_validation": "unestablished",
                "outcome": "historical angiographic benchmark label",
            }


def build_heart_benchmark_router(service):
    router = APIRouter(route_class=DocumentRoute, dependencies=[Depends(workspace.authorize)])

    @router.post(PATH)
    async def infer(request: Request, patient_id: str):
        if media_type(request) != "application/json":
            raise DocumentServiceError("unsupported_media_type")
        try:
            raw = bytearray()
            async for chunk in bounded_stream(request, 2048):
                raw.extend(chunk)
            values = HeartBenchmarkInput.model_validate_json(raw)
        except UploadTooLarge:
            raise DocumentServiceError("payload_too_large") from None
        except ValidationError:
            raise DocumentServiceError("invalid_input") from None
        result = await run_in_threadpool(service.evaluate, request.cookies.get(workspace.COOKIE), patient_id, values)
        request.state.audit_in_mutation = True
        return result

    return router
