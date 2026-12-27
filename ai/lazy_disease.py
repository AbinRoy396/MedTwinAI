"""Thread-safe initialization of the fixed set of approved disease adapters."""
from threading import RLock


class ModelUnavailable(RuntimeError):
    """The requested model cannot return a valid output."""


class LazyDiseaseModel:
    def __init__(self, factory):
        self._factory = factory
        self._instance = None
        self._lock = RLock()

    def _get(self):
        with self._lock:
            if self._instance is None:
                try:
                    instance = self._factory()
                except Exception:
                    raise ModelUnavailable("Model unavailable.") from None
                self._instance = instance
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
