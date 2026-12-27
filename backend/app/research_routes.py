"""Loopback-only research catalogue and explicitly enabled detached inference."""
from copy import deepcopy
from datetime import datetime, timezone
from functools import lru_cache
from ipaddress import ip_address
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Lock
from time import monotonic

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from ai.research_inputs import CONTRACTS, RequestBody
from ai.research_registry import load_research_registry
from ai.research_worker import MAX_BODY, artifact_bytes, unique_fields
from . import workspace
from .document_lifecycle import DocumentServiceError
from .document_routes import DocumentRoute, UploadTooLarge, media_type
from .medical_file_routes import bounded_stream


@lru_cache(maxsize=len(CONTRACTS))
def _input_schema(schema):
    """Cache only static metadata. Artifact state is verified on each request."""
    return schema.model_json_schema()


def require_loopback(request: Request):
    try:
        peer = ip_address(request.client.host if request.client else "")
        allowed = peer.is_loopback and request.url.hostname in {"127.0.0.1", "::1", "localhost"}
    except ValueError:
        allowed = False
    if not allowed:
        raise DocumentServiceError("forbidden")


class ScoreResponse(BaseModel):
    model_id: str
    task: str
    version: str
    score: float
    threshold: float
    positive_class: bool
    research_only: bool = True
    calibration_status: str = "not_a_calibrated_clinical_probability"
    clinical_validation: str = "unestablished"
    artifact_status: str = "checksum_verified"
    limitation: str


class ResearchModels:
    def __init__(self, *, enabled=False, python=None):
        self.registry = load_research_registry()
        self.enabled = enabled
        self.python = python or sys.executable
        self.gate = Lock()
        self.next_request = 0.0

    @staticmethod
    def root(model_id):
        if model_id in {"sepsis_research_v1", "stroke_status_research_v1"}:
            root = os.environ.get("MEDTWIN_RESEARCH_PHASE25_ROOT")
            if root:
                return Path(root) / ("sepsis" if model_id == "sepsis_research_v1" else "stroke_status")
        root = os.environ.get("MEDTWIN_RESEARCH_ARTIFACT_ROOT")
        return Path(root) if root else None

    def details(self, model_id):
        model = self.registry["models"].get(model_id)
        if model is None:
            reason = self.registry.get("unavailable_tasks", {}).get(model_id)
            if reason:
                return {"model_id": model_id, "artifact_status": "unavailable",
                        "inference_available": False, "research_only": True, "reason": reason}
            raise DocumentServiceError("not_found")
        root = self.root(model_id)
        status = "unconfigured"
        if root is not None:
            try:
                artifact_bytes(root, model["artifact"]["filename"], model["artifact"]["sha256"])
                status = "checksum_verified"
            except FileNotFoundError:
                status = "missing"
            except (OSError, ValueError):
                status = "rejected"
        _, _, schema, _ = CONTRACTS[model_id]
        return {"model_id": model_id, **deepcopy(model), "research_only": True,
                "clinical_validation": "unestablished", "artifact_status": status,
                "inference_available": self.enabled and status == "checksum_verified",
                "input_schema": deepcopy(_input_schema(schema))}

    def infer(self, model_id, raw):
        if not self.enabled:
            raise DocumentServiceError("research_disabled")
        with self.gate:
            now = monotonic()
            if now < self.next_request:
                raise DocumentServiceError("research_busy")
            self.next_request = now + 1.0
        if model_id not in self.registry["models"]:
            raise DocumentServiceError("not_found")
        root = self.root(model_id)
        if root is None:
            raise DocumentServiceError("research_unavailable")
        # The global execution lock covers native library startup and inference.
        if not _EXECUTION.acquire(blocking=False):
            raise DocumentServiceError("research_busy")
        try:
            env = {key: os.environ[key] for key in ("SYSTEMROOT", "WINDIR", "PATH", "TEMP", "TMP", "SYSTEMDRIVE")
                   if key in os.environ}
            env.update(OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
            completed = subprocess.run([self.python, "-B", "-m", "ai.research_worker", model_id, str(root)],
                                       cwd=Path(__file__).resolve().parents[2], env=env, input=raw,
                                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=25, check=True)
            if not isinstance(completed.stdout, bytes) or len(completed.stdout) > 4096:
                raise DocumentServiceError("research_unavailable")
            result = json.loads(completed.stdout, object_pairs_hook=unique_fields)
            if not isinstance(result, dict):
                raise DocumentServiceError("research_unavailable")
            if result == {"error": "invalid_input"}:
                raise DocumentServiceError("invalid_input")
            if (set(result) != {"score", "threshold", "positive_class"}
                    or any(type(result[k]) not in (int, float) or not 0 <= result[k] <= 1
                           for k in ("score", "threshold"))
                    or result["positive_class"] is not (result["score"] >= result["threshold"])):
                raise DocumentServiceError("research_unavailable")
            model = self.registry["models"][model_id]
            if model["artifact"]["format"] == "pytorch_state_dict" and result["threshold"] != .5:
                raise DocumentServiceError("research_unavailable")
            return ScoreResponse(model_id=model_id, task=model["task_id"], version=model["version"],
                                 limitation=model["limitation"], **result)
        except subprocess.TimeoutExpired:
            raise DocumentServiceError("research_timeout") from None
        except DocumentServiceError:
            raise
        except (OSError, subprocess.SubprocessError, ValueError, RecursionError):
            raise DocumentServiceError("research_unavailable") from None
        finally:
            _EXECUTION.release()


_EXECUTION = Lock()


def build_research_router(service):
    router = APIRouter(route_class=DocumentRoute, dependencies=[Depends(workspace.authorize)],
                       tags=["isolated research"])

    @router.get("/research/models")
    def catalogue(request: Request):
        require_loopback(request)
        return {"models": [service.details(key) for key in service.registry["models"]],
                "unavailable_tasks": service.registry.get("unavailable_tasks", {})}

    @router.get("/research/models/{model_id}")
    def detail(request: Request, model_id: str):
        require_loopback(request)
        return service.details(model_id)

    @router.post("/research/inference/{model_id}", response_model=ScoreResponse, openapi_extra={
        "requestBody": {"required": True, "content": {"application/json": {"schema": RequestBody.model_json_schema()}}},
    })
    async def infer(request: Request, model_id: str):
        require_loopback(request)
        if not service.enabled:
            raise DocumentServiceError("research_disabled")
        if media_type(request) != "application/json":
            raise DocumentServiceError("unsupported_media_type")
        body = bytearray()
        try:
            async for chunk in bounded_stream(request, MAX_BODY):
                body.extend(chunk)
        except UploadTooLarge:
            raise DocumentServiceError("payload_too_large") from None
        return await run_in_threadpool(service.infer, model_id, bytes(body))

    return router


def mount_research(app):
    if os.getenv("MEDTWIN_LOCAL_RESEARCH_CATALOG") != "1":
        return
    if not workspace.AUTH_ENABLED:
        raise RuntimeError("Research catalogue requires authenticated workspace")
    enabled = os.getenv("MEDTWIN_LOCAL_RESEARCH_INFERENCE") == "1"
    if enabled and os.getenv("MEDTWIN_TRUST_LOCAL_RESEARCH_ARTIFACTS") != "1":
        raise RuntimeError("Isolated inference requires explicit trust in local artifacts")
    interpreter = os.getenv("MEDTWIN_RESEARCH_PYTHON")
    if enabled and interpreter and (not Path(interpreter).is_absolute() or not Path(interpreter).is_file()):
        raise RuntimeError("Invalid operator-configured research interpreter")
    app.include_router(build_research_router(ResearchModels(
        enabled=enabled, python=interpreter,
    )))
