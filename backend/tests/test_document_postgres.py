"""Integration tests provision only an isolated schema on an explicit loopback test server."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import os
from pathlib import Path
from threading import Barrier, Event
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError

from app.document_integration import DocumentIntegration, queue_extraction, run_extraction
from app.document_lifecycle import DocumentServiceError
from app.document_postgres import PostgresDocumentRepository, PostgresDocumentTransaction
from app.document_review import Decision, ReviewRequest
from app.document_storage import FixedDocumentRetention, PrivateFileStorage
from app.workspace import session_digest
from test_document_processing import pdf

PATIENT = "synthetic-a"
ACTOR = "synthetic-doctor"
SESSION = "synthetic-session"


class SyntheticWindowsStorage:
    """Test filesystem bridge. Filesystem ACL behavior is covered on POSIX separately."""
    def __init__(self, root):
        self.root = root

    def stage(self, patient_id, document_id, content, digest):
        assert sha256(content).hexdigest() == digest
        key = uuid4().hex
        self.path(patient_id, document_id, key).write_bytes(content)
        return key

    def path(self, patient_id, document_id, reference):
        return self.root / f"{patient_id}-{document_id}-{reference}"

    def read(self, patient_id, document_id, reference):
        return self.path(patient_id, document_id, reference).read_bytes()

    def purge(self, patient_id, document_id, reference):
        self.path(patient_id, document_id, reference).unlink(missing_ok=True)

    def reconcile_orphans(self, references, cutoff):
        paths = [file for file in self.root.iterdir()
                 if file.name.rsplit("-", 1)[-1] not in references and file.stat().st_mtime < cutoff.timestamp()]
        for file in paths:
            file.unlink()
        return len(paths)


@pytest.fixture
def postgres_docs(tmp_path):
    url = os.getenv("MEDTWIN_DOCUMENT_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Requires a disposable loopback PostgreSQL 16 server (MEDTWIN_DOCUMENT_TEST_DATABASE_URL)")
    url = make_url(url)
    if url.host not in {"localhost", "127.0.0.1", "::1"} or url.query:
        pytest.fail("Document integration tests require an explicit loopback URL without overrides")
    root = create_engine(url)
    schema = "document_test_" + uuid4().hex
    with root.begin() as conn:
        assert int(conn.exec_driver_sql("SHOW server_version_num").scalar_one()) // 10000 == 16
        conn.exec_driver_sql(f"CREATE SCHEMA {schema}")
    engine = create_engine(url, connect_args={"options": f"-csearch_path={schema} -clock_timeout=5000"})
    storage = None
    try:
        with engine.begin() as conn:
            migrations = Path(__file__).resolve().parents[1] / "migrations"
            for migration in sorted(migrations.glob("*.sql")):
                conn.exec_driver_sql(migration.read_text(encoding="utf-8"))
            conn.exec_driver_sql(Path(__file__).with_name("document_contract_fixture.sql").read_text(encoding="utf-8"))
            conn.exec_driver_sql("""
                INSERT INTO medtwin_patients (patient_id, profile, twin)
                VALUES ('synthetic-a', '{}', '{"synthetic":true}'), ('synthetic-b', '{}', '{}');
                INSERT INTO medtwin_users VALUES
                  ('synthetic-doctor', 'clinician_reviewer', 'unused', 'unused'),
                  ('synthetic-researcher', 'researcher', 'unused', 'unused');
                INSERT INTO medtwin_assignments VALUES ('synthetic-doctor', 'synthetic-a'),
                                                        ('synthetic-researcher', 'synthetic-a');
            """)
            for session, user in ((SESSION, ACTOR), ("research", "synthetic-researcher")):
                conn.execute(text("""
                    INSERT INTO medtwin_sessions VALUES (:digest, :user, clock_timestamp() + interval '1 hour')
                """), {"digest": session_digest(session), "user": user})
        spool = tmp_path / "spool"
        spool.mkdir(mode=0o700)
        storage = (PrivateFileStorage(spool, b"synthetic-storage-scope-key-0123456789")
                   if os.name == "posix" else SyntheticWindowsStorage(spool))
        repo = PostgresDocumentRepository(engine, b"synthetic-cursor-signing-key-0123456789")
        yield engine, repo, DocumentIntegration(repo, repo, storage=storage, retention=FixedDocumentRetention(2))
    finally:
        if isinstance(storage, PrivateFileStorage):
            storage.close()
        engine.dispose()
        with root.begin() as conn:
            conn.exec_driver_sql(f"DROP SCHEMA {schema} CASCADE")
        root.dispose()


def upload(service, content, key=None, predecessor=None, kind="lab_report"):
    return service.upload(SESSION, PATIENT, key or uuid4(), content, kind, "application/pdf", predecessor)


def extracted(repo, service, content, kind="lab_report"):
    document = upload(service, content, kind=kind).record.document
    queue_extraction(repo, PATIENT, document.document_id, document.revision)
    run = run_extraction(repo, service.storage, PATIENT, document.document_id)
    assert run.result == "review_required"
    return document.document_id, run.candidates[0]


def concurrent(function, values):
    ready = Barrier(len(values), timeout=5)

    def attempt(value):
        ready.wait()
        try:
            return function(value)
        except DocumentServiceError as error:
            return str(error)

    with ThreadPoolExecutor(max_workers=len(values)) as pool:
        return list(pool.map(attempt, values))


def test_upload_replay_download_scope_and_versions(postgres_docs, pdf):
    _, repo, service = postgres_docs
    content = pdf(["Collection date: 2026-01-02", "Glucose 95 mg/dL"])
    key = uuid4()
    first = upload(service, content, key)
    document = first.record.document
    assert upload(service, content, key) == first
    with pytest.raises(DocumentServiceError, match="idempotency_conflict"):
        upload(service, b"changed", key)
    with pytest.raises(DocumentServiceError, match="document_not_ready"):
        service.original(SESSION, PATIENT, document.document_id)
    queue_extraction(repo, PATIENT, document.document_id, document.revision)
    run_extraction(repo, service.storage, PATIENT, document.document_id)
    assert service.original(SESSION, PATIENT, document.document_id) == content
    with pytest.raises(DocumentServiceError, match="not_found"):
        service.status(SESSION, "synthetic-b", document.document_id)
    with pytest.raises(DocumentServiceError, match="forbidden"):
        service.candidates("research", PATIENT, document.document_id, 10, None)
    with pytest.raises(DocumentServiceError, match="forbidden"):
        service.original("research", PATIENT, document.document_id)
    a, b = concurrent(lambda data: upload(service, data, predecessor=document.document_id),
                      [b"synthetic version a", b"synthetic version b"])
    assert [isinstance(item, str) for item in (a, b)].count(True) == 1
    assert "version_conflict" in (a, b)


def test_concurrent_duplicate_uploads(postgres_docs, pdf):
    _, _, service = postgres_docs
    content = pdf(["Glucose 95 mg/dL"])
    first, second = concurrent(lambda key: upload(service, content, key), [uuid4(), uuid4()])
    assert first.record.document.document_id == second.record.document.document_id
    assert {first.status_code, second.status_code} == {200, 202}


def test_concurrent_review_and_no_chart_or_medication_mutation(postgres_docs, pdf):
    engine, repo, service = postgres_docs
    document, candidate = extracted(repo, service, pdf(["Collection date: 2026-01-02", "Glucose 95 mg/dL"]))
    request = ReviewRequest(candidate.candidate_id, 1, Decision.ACCEPT)
    first, second = concurrent(lambda key: service.review(SESSION, PATIENT, document, key, request),
                               [uuid4(), uuid4()])
    assert len([item for item in (first, second) if isinstance(item, str)]) == 1
    assert "document_not_ready" in (first, second) or "stale_revision" in (first, second)
    med, candidate = extracted(repo, service, pdf(["Rx: metformin; route: oral"]), "prescription")
    service.review(SESSION, PATIENT, med, uuid4(), ReviewRequest(candidate.candidate_id, 1, Decision.ACCEPT))
    with engine.begin() as conn:
        assert conn.exec_driver_sql("SELECT count(*) FROM medtwin_document_reviews").scalar_one() == 2
        assert conn.exec_driver_sql("""
            SELECT twin FROM medtwin_patients WHERE patient_id = 'synthetic-a'
        """).scalar_one() == {"synthetic": True}
        assert conn.exec_driver_sql("SELECT count(*) FROM medtwin_predictions").scalar_one() == 0


def test_review_audit_failure_rolls_back_and_allows_retry(postgres_docs, pdf):
    engine, repo, service = postgres_docs
    document, candidate = extracted(repo, service, pdf(["Collection date: 2026-01-02", "Glucose 95 mg/dL"]))
    request = ReviewRequest(candidate.candidate_id, 1, Decision.ACCEPT)
    key = uuid4()
    with engine.begin() as conn:
        conn.exec_driver_sql("""
            ALTER TABLE medtwin_access_audit ADD CONSTRAINT synthetic_audit_failure CHECK (status <> 201)
        """)
    with pytest.raises(IntegrityError):
        service.review(SESSION, PATIENT, document, key, request)
    rows, _ = service.candidates(SESSION, PATIENT, document, 10, None)
    assert rows[0][0].revision == 1 and rows[0][1] is None
    with engine.begin() as conn:
        assert conn.exec_driver_sql("SELECT count(*) FROM medtwin_document_reviews").scalar_one() == 0
        assert conn.exec_driver_sql("""
            SELECT count(*) FROM medtwin_document_replays WHERE operation = 'review'
        """).scalar_one() == 0
        conn.exec_driver_sql("ALTER TABLE medtwin_access_audit DROP CONSTRAINT synthetic_audit_failure")
    assert service.review(SESSION, PATIENT, document, key, request) == service.review(
        SESSION, PATIENT, document, key, request,
    )


def test_inflight_assignment_revocation_prevents_review(postgres_docs, pdf, monkeypatch):
    engine, repo, service = postgres_docs
    document, candidate = extracted(repo, service, pdf(["Collection date: 2026-01-02", "Glucose 95 mg/dL"]))
    attempted = Event()
    original = PostgresDocumentTransaction.assigned

    def assigned(self, *args):
        attempted.set()
        return original(self, *args)

    monkeypatch.setattr(PostgresDocumentTransaction, "assigned", assigned)
    with ThreadPoolExecutor(max_workers=1) as pool:
        with engine.begin() as conn:
            conn.exec_driver_sql("DELETE FROM medtwin_assignments WHERE username = 'synthetic-doctor'")
            result = pool.submit(service.review, SESSION, PATIENT, document, uuid4(),
                                 ReviewRequest(candidate.candidate_id, 1, Decision.ACCEPT))
            assert attempted.wait(4)
            assert not result.done()
        with pytest.raises(DocumentServiceError, match="not_found"):
            result.result(timeout=5)
    with pytest.raises(DocumentServiceError, match="not_found"):
        service.status(SESSION, PATIENT, document)


def test_worker_lease_recovery_and_expiry(postgres_docs, pdf):
    engine, repo, service = postgres_docs
    first = upload(service, pdf(["Glucose 95 mg/dL"])).record.document
    assert repo.pending_jobs(PATIENT) == (first,)
    assert not repo.pending_jobs("synthetic-b")
    queue_extraction(repo, PATIENT, first.document_id, first.revision)
    claimed = repo.claim(PATIENT, first.document_id, uuid4())
    assert claimed.document.state.value == "extracting"
    with engine.begin() as conn:
        conn.execute(text("""
            UPDATE medtwin_documents SET lease_until = clock_timestamp() - interval '1 second'
            WHERE patient_id = :patient AND document_id = :doc
        """), {"patient": PATIENT, "doc": first.document_id})
    assert repo.recover(PATIENT, first.document_id)
    recovered = repo.record(PATIENT, first.document_id)
    queue_extraction(repo, PATIENT, first.document_id, recovered.document.revision)
    assert run_extraction(repo, service.storage, PATIENT, first.document_id).candidates
    with engine.begin() as conn:
        conn.exec_driver_sql("UPDATE medtwin_documents SET expires_at = clock_timestamp() - interval '1 second'")
    with pytest.raises(DocumentServiceError, match="document_expired"):
        service.original(SESSION, PATIENT, first.document_id)
    assert repo.expire(PATIENT, first.document_id, service.storage)
    assert not repo.expire(PATIENT, first.document_id, service.storage)
    with pytest.raises(FileNotFoundError):
        service.storage.read(PATIENT, first.document_id, recovered.blob_reference)


def test_storage_failure_and_tamper(postgres_docs, pdf, monkeypatch):
    engine, repo, service = postgres_docs
    content = pdf(["Glucose 95 mg/dL"])
    key = uuid4()
    with monkeypatch.context() as patch:
        def interrupted(*args):
            raise OSError("synthetic write failure")
        patch.setattr(service.storage, "stage", interrupted)
        with pytest.raises(OSError, match="synthetic"):
            upload(service, content, key)
    with engine.begin() as conn:
        assert conn.exec_driver_sql("SELECT count(*) FROM medtwin_document_replays").scalar_one() == 0
    first = upload(service, content, key).record.document
    queue_extraction(repo, PATIENT, first.document_id, first.revision)
    with monkeypatch.context() as patch:
        patch.setattr(service.storage, "read", lambda *args: b"X" * len(content))
        assert run_extraction(repo, service.storage, PATIENT, first.document_id).result == "rejected"
    assert repo.record(PATIENT, first.document_id).failure_code == "integrity_failure"


def test_orphan_cleanup_after_upload_commit_failure(postgres_docs, tmp_path):
    engine, repo, service = postgres_docs
    live = upload(service, b"synthetic committed file").record
    with engine.begin() as conn:
        # Reject the audit insert after the blob has been staged and SQL has been written.
        conn.exec_driver_sql("""
            ALTER TABLE medtwin_access_audit ADD CONSTRAINT synthetic_upload_audit_failure
            CHECK (split_part(action, ':', 1) <> 'document_upload') NOT VALID
        """)
    with pytest.raises(IntegrityError):
        upload(service, b"synthetic orphan")
    files = list((tmp_path / "spool").iterdir())
    assert len(files) == 2
    old = (datetime.now(timezone.utc) - timedelta(hours=2)).timestamp()
    for file in files:
        os.utime(file, (old, old))
    assert repo.reconcile_storage(service.storage) == 1
    assert service.storage.read(PATIENT, live.document.document_id, live.blob_reference) == b"synthetic committed file"
    with engine.begin() as conn:
        assert conn.exec_driver_sql("SELECT count(*) FROM medtwin_documents").scalar_one() == 1
        assert conn.exec_driver_sql("SELECT count(*) FROM medtwin_document_replays").scalar_one() == 1
