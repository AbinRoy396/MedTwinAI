from contextlib import contextmanager
from dataclasses import replace
from datetime import timedelta
from uuid import uuid4

from fastapi import FastAPI
import pytest
from ai.ehr.document_processing import DocumentError
from app import workspace
from app.document_integration import DocumentIntegration, queue_extraction, run_extraction
from app.document_lifecycle import DocumentState
from app.document_routes import FEATURE_FLAG, mount_document_api
from backend.request_limits import RequestSizeLimit
from conftest import test_client as local_client
from test_document_processing import pdf
from test_document_review import ReviewHarness


PATIENT = "synthetic-patient"
PATH = f"/v2/patients/{PATIENT}/documents"
SESSION = {workspace.COOKIE: "synthetic-session"}


class SyntheticStorage:
    def __init__(self):
        self.blobs = {}

    def stage(self, patient_id, document_id, content, digest):
        reference = f"private-{uuid4()}"
        self.blobs[patient_id, document_id, reference] = content
        return reference

    def read(self, patient_id, document_id, reference):
        return self.blobs[patient_id, document_id, reference]

    def expires_at(self, patient_id, kind, received_at):
        return received_at + timedelta(days=1)


class SyntheticRepository(ReviewHarness):
    def __init__(self):
        super().__init__("Collection date: 2026-01-02\nGlucose 95 mg/dL", "lab_report")
        self.records = {}
        self.receipts = {}
        self.audit = []
        self.fail_upload = False
        self.fail_review = False
        self.revoked = False

    @contextmanager
    def transaction(self):
        yield self

    def lock_upload_scope(self, patient_id):
        pass

    def assigned(self, actor_id, patient_id):
        return not self.revoked and super().assigned(actor_id, patient_id)

    def record(self, patient_id, document_id):
        return self.records.get(document_id)

    def upload_receipt(self, scope):
        return self.receipts.get(scope)

    def duplicate(self, patient_id, kind, digest, predecessor):
        return next((record for record in self.records.values() if (
            record.document.patient_id, record.kind, record.digest, record.supersedes_document_id
        ) == (patient_id, kind, digest, predecessor)), None)

    def is_latest_version(self, patient_id, document_id):
        return all(record.supersedes_document_id != document_id for record in self.records.values())

    def save_upload(self, scope, replay, receipt, audit, *, new_document):
        if self.fail_upload:
            raise RuntimeError("private blob path")
        if new_document:
            self.records[receipt.record.document.document_id] = receipt.record
        self.replays[scope] = replay
        self.receipts[scope] = receipt
        self.audit.append(audit)

    def candidate_page(self, patient_id, document_id, revision, limit, cursor):
        return (self.entry,), None

    def commit_review(self, *args, **kwargs):
        if self.fail_review:
            raise RuntimeError("clinical content")
        return super().commit_review(*args, **kwargs)

    def claim(self, patient_id, document_id, run_id):
        record = self.records.get(document_id)
        if not record or record.document.state is not DocumentState.QUEUED:
            return None
        doc = replace(record.document, state=DocumentState.EXTRACTING,
                      revision=record.document.revision + 1)
        record = replace(record, document=doc)
        self.records[document_id] = record
        return record

    def enqueue(self, document, audit, *, expected_revision):
        record = self.records[document.document_id]
        if record.document.revision != expected_revision:
            return False
        self.records[document.document_id] = replace(record, document=document)
        self.audit.append(audit)
        return True

    def finish(self, document, run, audit, *, expected_revision, failure_code, retryable):
        record = self.records[document.document_id]
        if record.document.revision != expected_revision:
            return False
        self.records[document.document_id] = replace(
            record, document=document, failure_code=failure_code, retryable=retryable,
        )
        self.audit.append(audit)
        return True


@pytest.fixture
def harness(monkeypatch):
    repository = SyntheticRepository()
    storage = SyntheticStorage()
    service = DocumentIntegration(repository, repository, storage=storage, retention=storage)
    monkeypatch.setenv(FEATURE_FLAG, "1")
    monkeypatch.setattr(workspace, "AUTH_ENABLED", True)
    monkeypatch.setattr(workspace, "principal", lambda token: (
        {"username": repository.actor.actor_id, "role": repository.actor.role}
        if token == SESSION[workspace.COOKIE] else None
    ))
    monkeypatch.setattr(workspace, "assigned_patients", lambda user: {PATIENT})
    app = FastAPI()
    app.add_middleware(RequestSizeLimit)
    mount_document_api(app, service=service, enable_binary=True)
    client = local_client(app)
    client.cookies.update(SESSION)
    return repository, storage, client


def upload(client, content=b"%PDF-1.4\n%%EOF", key=None, kind="lab_report"):
    return client.post(PATH, headers={"Idempotency-Key": str(key or uuid4())},
                       data={"kind": kind}, files={"file": ("private.pdf", content, "application/pdf")})


def queued_doc(repository, client, content=b"%PDF-1.4\n%%EOF"):
    response = upload(client, content)
    assert response.status_code == 202
    document_id = next(identity for identity in repository.records if str(identity) == response.json()["document_id"])
    queue_extraction(repository, PATIENT, document_id, expected_revision=1)
    return document_id


def review_body(repository):
    return {"candidate_id": str(repository.entry.candidate_id), "expected_revision": 1, "decision": "accept"}


def bind_review_document(repository, client):
    document_id = queued_doc(repository, client)
    record = repository.records[document_id]
    repository.doc = replace(record.document, state=DocumentState.REVIEW_REQUIRED)
    repository.records[document_id] = replace(record, document=repository.doc)
    repository.entry = replace(repository.entry, document_id=document_id)
    return document_id


def test_disabled_flag_registers_no_paths(monkeypatch):
    monkeypatch.delenv(FEATURE_FLAG, raising=False)
    app = FastAPI()
    mount_document_api(app)
    assert not any(path.startswith("/v2/") for path in app.openapi()["paths"])
    assert local_client(app).get(f"{PATH}/{uuid4()}").status_code == 404


def test_activation_without_adapter_fails_closed(monkeypatch):
    monkeypatch.setenv(FEATURE_FLAG, "1")
    monkeypatch.setattr(workspace, "AUTH_ENABLED", True)
    with pytest.raises(RuntimeError, match="authenticated workspace persistence"):
        mount_document_api(FastAPI())


def test_session_role_scope_origin_and_revocation(harness):
    repository, _, client = harness
    path = f"{PATH}/{uuid4()}"
    client.cookies.clear()
    assert client.get(path).json()["error"]["code"] == "session_required"
    client.cookies.update(SESSION)
    assert client.get(path, headers={"Origin": "https://invalid.example"}).status_code == 403
    repository.actor = replace(repository.actor, role="researcher")
    assert client.get(path).status_code == 403
    repository.actor = replace(repository.actor, role="clinician_reviewer")
    assert client.get(path.replace(PATIENT, "other-patient")).status_code == 404
    document_id = queued_doc(repository, client)
    assert client.get(f"{PATH}/{document_id}").status_code == 200
    repository.revoked = True  # Session look-up passes but the persistence boundary rechecks assignment.
    assert client.get(f"{PATH}/{document_id}").status_code == 404


def test_adapter_returning_cross_patient_document_is_denied(harness):
    repository, _, client = harness
    document_id = queued_doc(repository, client)
    record = repository.records[document_id]
    repository.records[document_id] = replace(record, document=replace(record.document, patient_id="other"))
    assert client.get(f"{PATH}/{document_id}").status_code == 404


def test_upload_replay_duplicate_conflict_and_failed_transaction(harness):
    repository, storage, client = harness
    key = uuid4()
    first = upload(client, key=key)
    assert first.status_code == 202
    replay = upload(client, key=key)
    assert replay.status_code == 202 and replay.json() == first.json()
    assert upload(client).status_code == 200
    assert upload(client, b"%PDF-1.4\nchanged", key=key).json()["error"]["code"] == "idempotency_conflict"
    assert len(storage.blobs) == len(repository.records) == 1
    assert "private" not in first.text
    repository.fail_upload = True
    failed = upload(client, b"%PDF-1.4\ndifferent")
    assert failed.status_code == 503 and "private" not in failed.text
    assert len(repository.records) == 1


def test_binary_disabled_with_configured_adapter(harness):
    repository, storage, _ = harness
    app = FastAPI()
    mount_document_api(app, service=DocumentIntegration(repository, repository, storage=storage, retention=storage))
    client = local_client(app)
    client.cookies.update(SESSION)
    assert upload(client).status_code == 503
    assert client.get(f"{PATH}/{uuid4()}/original").status_code == 503
    assert not storage.blobs


def test_multipart_pdf_does_not_roll_to_ambient_temp_storage(harness, monkeypatch):
    from tempfile import SpooledTemporaryFile

    def rollover(self):
        pytest.fail("document multipart body attempted to spool to disk")

    monkeypatch.setattr(SpooledTemporaryFile, "rollover", rollover)
    _, _, client = harness
    assert upload(client, b"%PDF-1.4\n" + b"synthetic" * 150_000).status_code == 202
    oversized = upload(client, b"x" * (6 * 1024 * 1024 + 65_537))
    assert oversized.status_code == 413


def test_review_stale_replay_conflict_and_identity_smuggling(harness):
    repository, _, client = harness
    doc = bind_review_document(repository, client)
    path = f"{PATH}/{doc}/reviews"
    key = {"Idempotency-Key": str(uuid4())}
    body = review_body(repository)
    result = client.post(path, json={**body, "reviewer_id": "spoofed"}, headers=key)
    assert result.status_code == 422 and "spoofed" not in result.text
    result = client.post(path, json={**body, "expected_revision": 2}, headers=key)
    assert result.status_code == 409
    first = client.post(path, json=body, headers=key)
    assert first.status_code == 201 and first.json()["event_ids"] == []
    assert first.json()["reviewer_id"] == repository.actor.actor_id
    assert client.post(path, json=body, headers=key).json() == first.json()
    assert client.post(path, json={**body, "decision": "reject"}, headers=key).status_code == 409
    assert len(repository.reviews) == 1
    repository.revoked = True
    assert client.post(path, json=body, headers=key).status_code == 404


def test_review_transaction_error_sanitized(harness):
    repository, _, client = harness
    doc = bind_review_document(repository, client)
    repository.fail_review = True
    response = client.post(f"{PATH}/{doc}/reviews", json=review_body(repository),
                           headers={"Idempotency-Key": str(uuid4())})
    assert response.status_code == 503 and "clinical content" not in response.text
    assert not repository.reviews


def test_failed_extraction_rejects_malformed_and_integrity_failures(harness):
    repository, storage, client = harness
    document_id = queued_doc(repository, client)
    run = run_extraction(repository, storage, PATIENT, document_id)
    assert run.result == "rejected" and not run.candidates
    document_id = queued_doc(repository, client, b"%PDF-1.4\nAnother malformed document")
    record = repository.records[document_id]
    storage.blobs[PATIENT, document_id, record.blob_reference] = b"altered"
    run = run_extraction(repository, storage, PATIENT, document_id)
    assert run.result == "rejected" and not run.candidates
    assert client.get(f"{PATH}/{document_id}").json()["failure"]["code"] == "integrity_failure"


def test_successful_job_preserves_evidence_and_candidate_schema(harness, pdf):
    repository, storage, client = harness
    content = pdf(["Collection date: 2026-01-02", "Glucose 95 mg/dL"])
    document_id = queued_doc(repository, client, content)
    run = run_extraction(repository, storage, PATIENT, document_id)
    repository.entry = run.candidates[0]
    response = client.get(f"{PATH}/{document_id}/candidates")
    assert response.status_code == 200
    item = response.json()["items"][0]
    assert item["revision"] == 1 and item["run_id"] == str(run.run_id)
    assert item["anchors"][0]["text"] == "Glucose 95 mg/dL"
    assert item["parser_version"] and item["latest_review"] is None
    assert "sha256" not in response.text and not repository.reviews
    original = client.get(f"{PATH}/{document_id}/original")
    assert original.content == content and "attachment" in original.headers["content-disposition"]


def test_worker_timeout_finalizes_failed_run(harness, monkeypatch):
    repository, storage, client = harness
    document_id = queued_doc(repository, client)

    def timeout(*args, **kwargs):
        raise DocumentError("parser_timeout")

    monkeypatch.setattr("app.document_integration.process_document", timeout)
    run = run_extraction(repository, storage, PATIENT, document_id)
    assert run.result == "failed" and not run.candidates
    assert client.get(f"{PATH}/{document_id}").json()["failure"] == {
        "code": "parser_timeout", "retryable": True,
    }


def test_pdf_upload_rejects_spoofed_signature(harness):
    repository, storage, client = harness
    response = upload(client, b"not a PDF")
    assert response.status_code == 415 and response.json()["error"]["code"] == "format_mismatch"
    assert not storage.blobs and not repository.records
