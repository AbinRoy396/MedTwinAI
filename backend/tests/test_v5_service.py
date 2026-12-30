"""Synthetic routing tests. Never invoke a native worker or read operator artifacts."""
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor
from threading import Event
import subprocess
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app import research_routes as routes
from app.document_lifecycle import DocumentServiceError


@pytest.fixture
def service(monkeypatch, tmp_path):
    monkeypatch.setenv("MEDTWIN_RESEARCH_ARTIFACT_ROOT", str(tmp_path))
    monkeypatch.delenv("MEDTWIN_RESEARCH_PHASE25_ROOT", raising=False)
    obj = routes.ResearchModels(enabled=True)
    return obj, next(iter(obj.registry["models"]))


@pytest.mark.parametrize("response", [
    b"null", b"[]", b"{}", None, b'{"error":"invalid_input","score":1}',
    b" " * 4096 + b'{"score":0.5,"threshold":0.5,"positive_class":true}',
    b'{"score":1,"threshold":0.5,"positive_class":false}',
    b'{"score":true,"threshold":0.5,"positive_class":true}',
    b'{"score":1,"threshold":0.5,"positive_class":1}',
    b'{"score":NaN,"threshold":0.5,"positive_class":false}',
    b'{"score":1,"score":0,"threshold":0.5,"positive_class":false}',
    b'{"score":1,"threshold":0.5,"positive_class":true,"other":0}',
    b"["*1500+b"]"*1500,
])
def test_worker_malformed(service, monkeypatch, response):
    model,key=service
    monkeypatch.setattr(routes.subprocess,"run",lambda *a,**kw: SimpleNamespace(stdout=response))
    with pytest.raises(DocumentServiceError,match="research_unavailable"):
        model.infer(key,b"{}")
    assert not routes._EXECUTION.locked()


def test_timeout_and_recovery(service, monkeypatch):
    model,key=service
    def run(*args, **kw):
        assert "TEST_PRIVATE" not in kw["env"]
        if kw["input"]==b"timeout":
            raise subprocess.TimeoutExpired("fixture",25)
        return SimpleNamespace(stdout=b'{"score":0.5,"threshold":0.5,"positive_class":true}')
    monkeypatch.setenv("TEST_PRIVATE","fixture")
    monkeypatch.setattr(routes.subprocess,"run",run)
    monkeypatch.setattr(routes,"monotonic",lambda:10.)
    with pytest.raises(DocumentServiceError,match="research_timeout"):
        model.infer(key,b"timeout")
    with pytest.raises(DocumentServiceError,match="research_busy"):
        model.infer(key,b"{}")
    monkeypatch.setattr(routes,"monotonic",lambda:12.)
    r=model.infer(key,b"{}")
    assert r.research_only and r.positive_class and r.clinical_validation=="unestablished"


def test_prolonged_worker_exhaustion_rejects_second_request_and_recovers(service, monkeypatch):
    model, key = service
    second = routes.ResearchModels(enabled=True)
    entered, release = Event(), Event()

    def stalled_worker(*args, **kwargs):
        entered.set()
        assert release.wait(5)
        raise subprocess.TimeoutExpired("synthetic-stalled-worker", 25)

    monkeypatch.setattr(routes.subprocess, "run", stalled_worker)
    with ThreadPoolExecutor(max_workers=1) as workers:
        pending = workers.submit(model.infer, key, b"{}")
        assert entered.wait(5)
        with pytest.raises(DocumentServiceError, match="research_busy"):
            second.infer(key, b"{}")
        release.set()
        with pytest.raises(DocumentServiceError, match="research_timeout"):
            pending.result(timeout=5)
    assert not routes._EXECUTION.locked()
    monkeypatch.setattr(routes.subprocess, "run", lambda *a, **kw: SimpleNamespace(
        stdout=b'{"score":0.5,"threshold":0.5,"positive_class":true}'))
    second.next_request = 0
    assert second.infer(key, b"{}").positive_class


def test_metadata_cache_does_not_share_mutable_fields_or_availability(service, monkeypatch):
    model, key = service
    record = model.details(key)
    record["input_schema"].clear()
    record["artifact"].clear()
    monkeypatch.delenv("MEDTWIN_RESEARCH_ARTIFACT_ROOT")
    fresh = model.details(key)
    assert fresh["input_schema"] and fresh["artifact"]["sha256"]
    assert fresh["artifact_status"] == "unconfigured"


def test_catalogue_scope(service, monkeypatch):
    model,key=service
    app=FastAPI()
    app.include_router(routes.build_research_router(model))
    app.dependency_overrides[routes.workspace.authorize]=lambda:None
    with TestClient(app,base_url="http://localhost",client=("127.0.0.1",1234)) as client:
        url="/research/models/"+key
        assert client.get(url).json()["artifact_status"]=="missing"
        assert client.get("/research/models").status_code==200
        assert client.get(url,headers={"host":"outside.invalid"}).status_code==403
        assert client.post("/research/inference/"+key,content="bad").status_code==415
        assert client.post("/research/inference/"+key,content=b"a"*(routes.MAX_BODY+1),
                           headers={"content-type":"application/json"}).status_code==413
        monkeypatch.setattr(routes.subprocess,"run",lambda *a,**kw:SimpleNamespace(
            stdout=b'{"error":"invalid_input"}'))
        assert client.post("/research/inference/"+key,json={}).status_code==422
        model.enabled=False
        assert client.post("/research/inference/"+key,json={}).status_code>=400
    monkeypatch.delenv("MEDTWIN_RESEARCH_ARTIFACT_ROOT")
    assert model.details(key)["artifact_status"]=="unconfigured"
    with pytest.raises(DocumentServiceError,match="research_disabled"):
        model.infer(key,b"{}")
    with pytest.raises(DocumentServiceError,match="not_found"):
        model.details("unknown-fixture")
    model.enabled=True
    with pytest.raises(DocumentServiceError,match="research_unavailable"):
        routes.ResearchModels(enabled=True).infer(key,b"{}")
    with pytest.raises(DocumentServiceError,match="not_found"):
        routes.ResearchModels(enabled=True).infer("unknown-fixture",b"{}")


def test_requires_operator_trust(monkeypatch):
    monkeypatch.setenv("MEDTWIN_LOCAL_RESEARCH_CATALOG","1")
    monkeypatch.setenv("MEDTWIN_LOCAL_RESEARCH_INFERENCE","1")
    monkeypatch.delenv("MEDTWIN_TRUST_LOCAL_RESEARCH_ARTIFACTS",raising=False)
    monkeypatch.setattr(routes.workspace,"AUTH_ENABLED",False)
    with pytest.raises(RuntimeError,match="authenticated"):
        routes.mount_research(FastAPI())
    monkeypatch.setattr(routes.workspace,"AUTH_ENABLED",True)
    with pytest.raises(RuntimeError,match="trust"):
        routes.mount_research(FastAPI())
    monkeypatch.setenv("MEDTWIN_TRUST_LOCAL_RESEARCH_ARTIFACTS","1")
    monkeypatch.setenv("MEDTWIN_RESEARCH_PYTHON","relative")
    with pytest.raises(RuntimeError,match="interpreter"):
        routes.mount_research(FastAPI())
    monkeypatch.delenv("MEDTWIN_RESEARCH_PYTHON")
    routes.mount_research(FastAPI())
