from concurrent.futures import ThreadPoolExecutor
from threading import Event
from types import SimpleNamespace

import pytest
from app import research_routes as routes
from app.document_lifecycle import DocumentServiceError


def test_native_lock_contention_and_bad_threshold_recovery(monkeypatch, tmp_path):
    monkeypatch.setenv("MEDTWIN_RESEARCH_ARTIFACT_ROOT", str(tmp_path))
    first, second = [routes.ResearchModels(enabled=True) for _ in range(2)]
    key = next(k for k, v in first.registry["models"].items()
               if v["artifact"]["format"] == "pytorch_state_dict")
    entered, resume = Event(), Event()

    def run(*args, **kwargs):
        entered.set()
        assert resume.wait(5)
        return SimpleNamespace(stdout=b'{"score":0.4,"threshold":0.3,"positive_class":true}')

    monkeypatch.setattr(routes.subprocess, "run", run)
    with ThreadPoolExecutor(1) as pool:
        future = pool.submit(first.infer, key, b"{}")
        try:
            assert entered.wait(5)
            with pytest.raises(DocumentServiceError, match="research_busy"):
                second.infer(key, b"{}")
        finally:
            resume.set()
        with pytest.raises(DocumentServiceError, match="research_unavailable"):
            future.result()
    monkeypatch.setattr(routes.subprocess, "run", lambda *a, **k: SimpleNamespace(
        stdout=b'{"score":0.4,"threshold":0.5,"positive_class":false}'))
    assert routes.ResearchModels(enabled=True).infer(key, b"{}").positive_class is False
