"""Thread-safe initialization of the fixed set of approved disease adapters."""
from threading import RLock
from hashlib import sha256

from ai.model_artifacts import MODEL_ROOT, verified_artifact
from ai.model_registry import get_model_metadata


class ModelUnavailable(RuntimeError):
    """The requested model cannot return a valid output."""


class LazyDiseaseModel:
    def __init__(self, factory, *, artifact_check=None):
        self._factory = factory
        self._artifact_check = artifact_check
        self._instance = None
        self._version = None
        self._lock = RLock()

    @classmethod
    def approved(cls, factory, condition):
        def check():
            path = MODEL_ROOT / get_model_metadata(condition)["artifact"]
            return sha256(verified_artifact(path).getbuffer()).hexdigest()
        return cls(factory, artifact_check=check)

    def _check(self):
        try:
            version = self._artifact_check() if self._artifact_check else None
        except Exception:
            self._instance = self._version = None
            raise ModelUnavailable("Model unavailable.") from None
        if version != self._version:
            self._instance = None
        return version

    def availability(self):
        with self._lock:
            if self._artifact_check is None:
                return "unavailable"
            try:
                self._check()
            except ModelUnavailable:
                return "unavailable"
            return "initialized" if self._instance is not None else "checksum_verified"

    def _get(self):
        with self._lock:
            version = self._check()
            if self._instance is None:
                try:
                    instance = self._factory()
                    if self._artifact_check and self._artifact_check() != version:
                        raise ModelUnavailable("Artifact changed during initialization.")
                except Exception:
                    raise ModelUnavailable("Model unavailable.") from None
                self._instance = instance
                self._version = version
            return self._instance

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        return getattr(self._get(), name)

    def predict(self, payload):
        with self._lock:
            try:
                return self._get().predict(payload)
            except ModelUnavailable:
                raise
            except Exception:
                raise ModelUnavailable("Model unavailable.") from None

    def contributions(self, payload):
        with self._lock:
            try:
                return self._get().contributions(payload)
            except ModelUnavailable:
                raise
            except Exception:
                raise ModelUnavailable("Explanation unavailable.") from None

    def explain_pixels(self, pixels):
        with self._lock:
            try:
                result = self._get().explain_pixels(pixels)
                return {**result, "artifact_sha256": self._version}
            except ModelUnavailable:
                raise
            except Exception:
                raise ModelUnavailable("Explanation unavailable.") from None

    def predict_batch(self, payloads):
        with self._lock:
            try:
                return self._get().predict_batch(payloads)
            except ModelUnavailable:
                raise
            except Exception:
                raise ModelUnavailable("Batch prediction unavailable.") from None

    def explain_reference(self, payload, reference):
        with self._lock:
            try:
                result = self._get().explain_reference(payload, reference)
                return {**result, "artifact_sha256": self._version}
            except ModelUnavailable:
                raise
            except Exception:
                raise ModelUnavailable("Explanation unavailable.") from None
