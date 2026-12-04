"""Opt-in synthetic composition tests with a non-root Linux parser and PostgreSQL 16."""

from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

from fastapi import FastAPI
import pytest
from sqlalchemy import text

from ai.ehr.document_sandbox import isolated_worker_command
from app import postgres_store, workspace
from app.document_integration import queue_extraction, run_extraction
from app.document_postgres import PostgresDocumentTransaction
from app.document_routes import FEATURE_FLAG, mount_document_api
from backend.request_limits import RequestSizeLimit
from conftest import test_client as local_client
from test_document_postgres import ACTOR, PATIENT, SESSION, postgres_docs
from test_document_processing import pdf


pytestmark = pytest.mark.skipif(
    os.getenv("MEDTWIN_DOCUMENT_LINUX_DEPLOYMENT_TEST") != "1",
    reason="Requires opt-in non-root Linux deployment verification with Bubblewrap and disposable PostgreSQL 16",
)
PATH = f"/v2/patients/{PATIENT}/documents"


@pytest.fixture
def deployment(postgres_docs, monkeypatch):
    assert sys.platform.startswith("linux") and os.geteuid() != 0
    engine, repository, service = postgres_docs
    return engine, repository, service, synthetic_document_client(engine, service, monkeypatch)


def synthetic_document_client(engine, service, monkeypatch):
    """Mount document handlers on a test-only app backed by the supplied schema."""
    monkeypatch.setenv(FEATURE_FLAG, "1")
    monkeypatch.setattr(workspace, "AUTH_ENABLED", True)
    monkeypatch.setattr(workspace, "engine", engine)
    monkeypatch.setattr(postgres_store, "engine", engine)
    app = FastAPI()
    app.middleware("http")(workspace.audit_request)
    app.add_middleware(RequestSizeLimit)
    mount_document_api(app, service=service, enable_binary=True)
    client = local_client(app)
    client.cookies.set(workspace.COOKIE, SESSION)
    return client


def upload(client, content, key):
    return client.post(PATH, headers={"Idempotency-Key": str(key)},
                       data={"kind": "lab_report"},
                       files={"file": ("synthetic.pdf", content, "application/pdf")})


def work(repository, service, document_id):
    record = repository.record(PATIENT, document_id)
    queue_extraction(repository, PATIENT, document_id, record.document.revision)
    return run_extraction(repository, service.storage, PATIENT, document_id, isolated=True)


def test_composed_upload_review_audit_download_and_expiration(deployment, pdf):
    from uuid import UUID

    engine, repository, service, client = deployment
    pdf_bytes = pdf(["Collection date: 2026-01-02", "Glucose 95 mg/dL"])
    key = uuid4()
    upload_result = upload(client, pdf_bytes, key)
    assert upload_result.status_code == 202, upload_result.text
    document_id = UUID(upload_result.json()["document_id"])
    path = f"{PATH}/{document_id}"
    assert upload(client, pdf_bytes, key).json() == upload_result.json()
    assert upload(client, pdf_bytes, uuid4()).status_code == 200
    assert client.get(path + "/original").status_code == 409
    assert work(repository, service, document_id).result == "review_required"
    assert client.get(path).json()["status"] == "review_required"
    candidate = client.get(path + "/candidates").json()["items"][0]
    assert candidate["proposed"]["value"] == 95
    assert candidate["anchors"][0]["text"] == "Glucose 95 mg/dL"
    request = {"candidate_id": candidate["candidate_id"], "expected_revision": 1, "decision": "accept"}
    headers = {"Idempotency-Key": str(uuid4())}
    accepted = client.post(path + "/reviews", json=request, headers=headers)
    assert accepted.status_code == 201, accepted.text
    assert accepted.json()["reviewer_id"] == ACTOR and accepted.json()["event_ids"] == []
    assert client.post(path + "/reviews", json=request, headers=headers).json() == accepted.json()
    assert client.get(path + "/original").content == pdf_bytes
    with engine.begin() as conn:
        outcomes = conn.execute(text("""
            SELECT split_part(action, ':', 1) FROM medtwin_access_audit WHERE patient_id = :patient
        """), {"patient": PATIENT}).scalars().all()
        assert {"document_upload", "document_extraction", "document_review"} <= set(outcomes)
        assert conn.exec_driver_sql("SELECT twin FROM medtwin_patients WHERE patient_id = 'synthetic-a'").scalar_one() == {
            "synthetic": True,
        }
        conn.exec_driver_sql("UPDATE medtwin_documents SET expires_at = clock_timestamp() - interval '1 second'")
    assert client.get(path + "/original").status_code == 410
    assert repository.expire(PATIENT, document_id, service.storage)
    assert client.get(path).json()["status"] == "expired"


def test_real_authorization_and_session_expiry(deployment, pdf):
    from uuid import UUID

    engine, repository, service, client = deployment
    key = uuid4()
    data = pdf(["Glucose 95 mg/dL"])
    response = upload(client, data, key)
    document_id = UUID(response.json()["document_id"])
    path = f"{PATH}/{document_id}"
    assert work(repository, service, document_id).result == "review_required"
    assert client.get(path + "/original", headers={"Origin": "https://invalid.example"}).status_code == 403
    assert client.get(path.replace(PATIENT, "synthetic-b") + "/original").status_code == 404
    client.cookies.set(workspace.COOKIE, "research")
    assert client.get(path + "/original").status_code == 403
    assert client.get(path + "/candidates").status_code == 403
    client.cookies.set(workspace.COOKIE, SESSION)
    with engine.begin() as conn:
        conn.exec_driver_sql("DELETE FROM medtwin_assignments WHERE username = 'synthetic-doctor'")
    assert upload(client, data, key).status_code == 404
    assert client.get(path + "/original").status_code == 404
    with engine.begin() as conn:
        conn.exec_driver_sql("UPDATE medtwin_sessions SET expires_at = clock_timestamp() - interval '1 second'")
    assert client.get(path + "/original").status_code == 401


def test_interrupted_commit_and_worker_restart(deployment, pdf, monkeypatch, tmp_path):
    from uuid import UUID

    engine, repository, service, client = deployment
    data = pdf(["Glucose 95 mg/dL"])
    key = uuid4()
    save_upload = PostgresDocumentTransaction.save_upload

    def disconnect(self, *args, **kwargs):
        save_upload(self, *args, **kwargs)
        self.connection.invalidate()

    with monkeypatch.context() as patch:
        patch.setattr(PostgresDocumentTransaction, "save_upload", disconnect)
        failed = upload(client, data, key)
        assert failed.status_code == 503
        assert failed.json()["error"]["code"] == "temporarily_unavailable"
    with engine.begin() as conn:
        assert conn.exec_driver_sql("SELECT count(*) FROM medtwin_documents").scalar_one() == 0
        assert conn.exec_driver_sql("SELECT count(*) FROM medtwin_document_replays").scalar_one() == 0
    old = (datetime.now(timezone.utc) - timedelta(hours=2)).timestamp()
    for file in (tmp_path / "spool").iterdir():
        os.utime(file, (old, old))
    assert repository.reconcile_storage(service.storage) == 1
    document_id = UUID(upload(client, data, key).json()["document_id"])
    queue_extraction(repository, PATIENT, document_id, 1)
    assert repository.claim(PATIENT, document_id, uuid4()) is not None
    with engine.begin() as conn:
        conn.exec_driver_sql("UPDATE medtwin_documents SET lease_until = clock_timestamp() - interval '1 second'")
    assert repository.recover(PATIENT, document_id)
    assert work(repository, service, document_id).result == "review_required"


def test_parser_namespace_filesystem_and_scratch(deployment, tmp_path):
    engine, _, _, _ = deployment
    private = tmp_path / "probe-private.txt"
    private.write_text("synthetic host marker")
    probe = tmp_path / "probe.py"
    probe.write_text("""
import errno
import os
import socket
import sys

assert os.geteuid() != 0
assert not os.path.exists(sys.argv[1])
assert os.statvfs("/usr").f_flag & os.ST_RDONLY
assert os.statvfs("/").f_flag & os.ST_RDONLY
assert set(socket.if_nameindex()) == {(1, "lo")}
with socket.socket() as connection:
    connection.settimeout(2)
    assert connection.connect_ex(("127.0.0.1", int(sys.argv[2]))) != 0
try:
    output = open("/tmp/quota-probe", "wb")
except OSError as error:
    assert error.errno == errno.EROFS
else:
    with output:
        try:
            os.posix_fallocate(output.fileno(), 0, 17 * 1024 * 1024)
        except OSError as error:
            assert error.errno == errno.ENOSPC
        else:
            raise AssertionError("sandbox scratch exceeds its limit")
print("sandbox verified")
""", encoding="utf-8")
    with engine.connect() as conn:
        port = str(conn.exec_driver_sql("SELECT inet_server_port()").scalar_one())
    result = subprocess.run(isolated_worker_command(probe, str(private), port),
                            capture_output=True, timeout=10, text=True)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "sandbox verified"
