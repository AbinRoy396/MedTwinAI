"""Thread-safe initialization of the fixed set of approved disease adapters."""
from threading import RLock, BoundedSemaphore
from contextlib import contextmanager
from dataclasses import replace

from ai.model_artifacts import MODEL_ROOT, verified_artifact
from ai.model_registry import get_model_metadata
from ai.served_contracts import contract, validate_adapter


class ModelUnavailable(RuntimeError):
    """The requested model cannot return a valid output."""


class ModelBusy(ModelUnavailable):
    """The model's bounded admission or lock wait is exhausted."""


class LazyDiseaseModel:
    def __init__(self, factory, *, artifact_check=None, validator=None, max_pending=8, wait_seconds=5.):
        if not 1 <= max_pending <= 64 or not 0 < wait_seconds <= 30:
            raise ValueError("Invalid model concurrency limits.")
        self._factory = factory
        self._artifact_check = artifact_check
        self._validator = validator
        self._instance = None
        self._version = None
        self._lock = RLock()
        self._admission = BoundedSemaphore(max_pending)
        self._wait_seconds = wait_seconds

    @contextmanager
    def _access(self):
        if not self._admission.acquire(blocking=False):
            raise ModelBusy("Model busy.")
        try:
            if not self._lock.acquire(timeout=self._wait_seconds):
                raise ModelBusy("Model busy.")
            try:
                yield
            finally:
                self._lock.release()
        finally:
            self._admission.release()

    @classmethod
    def approved(cls, factory, condition):
        checked_row = None

        def check():
            nonlocal checked_row
            row = contract(condition)
            path = MODEL_ROOT / get_model_metadata(condition)["artifact"]
            with verified_artifact(path, deployment_digest=row["sha256"]):
                pass
            checked_row = row
            return row["sha256"]

        return cls(factory, artifact_check=check, validator=lambda adapter: validate_adapter(condition, adapter, row=checked_row))

    def _check(self):
        try:
            version = self._artifact_check() if self._artifact_check else None
        except Exception:
            self._instance = self._version = None
            raise ModelUnavailable("Model unavailable.") from None
        if version != self._version:
            self._instance = None
        if self._instance is not None and self._validator is not None:
            try:
                self._validator(self._instance)
            except Exception:
                self._instance = self._version = None
                raise ModelUnavailable("Model unavailable.") from None
        return version

    def availability(self):
        if not self._lock.acquire(timeout=.1):
            return "busy"
        try:
            if self._artifact_check is None:
                return "unavailable"
            try:
                self._check()
            except ModelUnavailable:
                return "unavailable"
            return "initialized" if self._instance is not None else "checksum_verified"
        finally:
            self._lock.release()

    def _get(self):
        with self._lock:
            version = self._check()
            if self._instance is None:
                try:
                    instance = self._factory()
                    if self._artifact_check and self._artifact_check() != version:
                        raise ModelUnavailable("Artifact changed during initialization.")
                    if self._validator is not None:
                        self._validator(instance)
                except Exception:
                    raise ModelUnavailable("Model unavailable.") from None
                self._instance = instance
                self._version = version
            return self._instance

    def __getattr__(self, name):
        if name not in {"feature_names", "reference"}:
            raise AttributeError(name)
        with self._access():
            value = getattr(self._get(), name)
            return list(value) if name == "feature_names" else dict(value)

    def predict(self, payload):
        with self._access():
            try:
                result = self._get().predict(payload)
                if hasattr(result, "artifact_sha256"):
                    result = replace(result, artifact_sha256=self._version)
                return result
            except ModelUnavailable:
                raise
            except Exception:
                raise ModelUnavailable("Model unavailable.") from None

    def contributions(self, payload):
        with self._access():
            try:
                return self._get().contributions(payload)
            except ModelUnavailable:
                raise
            except Exception:
                raise ModelUnavailable("Explanation unavailable.") from None

    def explain_pixels(self, pixels):
        with self._access():
            try:
                result = self._get().explain_pixels(pixels)
                return {**result, "artifact_sha256": self._version}
            except ModelUnavailable:
                raise
            except Exception:
                raise ModelUnavailable("Explanation unavailable.") from None

    def predict_batch(self, payloads):
        with self._access():
            try:
                results = self._get().predict_batch(payloads)
                return [replace(result, artifact_sha256=self._version)
                        if hasattr(result, "artifact_sha256") else result for result in results]
            except ModelUnavailable:
                raise
            except Exception:
                raise ModelUnavailable("Batch prediction unavailable.") from None

    def explain_reference(self, payload, reference):
        with self._access():
            try:
                result = self._get().explain_reference(payload, reference)
                return {**result, "artifact_sha256": self._version}
            except ModelUnavailable:
                raise
            except Exception:
                raise ModelUnavailable("Explanation unavailable.") from None
