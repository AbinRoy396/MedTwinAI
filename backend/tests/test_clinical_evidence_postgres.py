from concurrent.futures import ThreadPoolExecutor
import json
from threading import Event

from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
import pytest

from app.clinical_evidence import PostgresClinicalEvidenceReader
from app.document_lifecycle import DocumentServiceError
from test_clinical_publication_postgres import accepted, assert_database_state, publication
from test_document_postgres import PATIENT, SESSION, extracted, postgres_docs
from test_document_processing import pdf


def test_authorized_summary_uses_committed_history_and_candidate_metadata(publication, pdf):
    engine, documents, service, writer, _ = publication
    receipt = writer.publish(SESSION, accepted(publication, pdf))
    doc, candidate = extracted(documents, service, pdf(["Rx: metformin; route: oral"]), "prescription")
    reader = PostgresClinicalEvidenceReader(documents)
    result = reader.load(SESSION, PATIENT, candidate_refs=((doc, candidate.candidate_id),), page_size=1)
    assert result.latest_observations[0][1].receipt_id == str(receipt.event_id)
    assert any(item.evidence.provenance.candidate_id == str(candidate.candidate_id)
               for item in result.medication_reconciliation.timeline)
    assert "Rx: metformin" not in repr(result)
    assert not any(check.findings for check in result.medication_safety.checks)
    with pytest.raises(DocumentServiceError, match="session_required"):
        reader.load("", PATIENT)
    with pytest.raises(DocumentServiceError, match="forbidden"):
        reader.load("research", PATIENT)
    with pytest.raises(DocumentServiceError, match="not_found"):
        reader.load(SESSION, "synthetic-b")
    with engine.begin() as conn:
        conn.exec_driver_sql("INSERT INTO medtwin_assignments VALUES ('synthetic-doctor', 'synthetic-b')")
        conn.exec_driver_sql("UPDATE medtwin_patients SET twin = NULL WHERE patient_id = 'synthetic-b'")
    with pytest.raises(DocumentServiceError, match="not_found"):
        reader.load(SESSION, "synthetic-b", candidate_refs=((doc, candidate.candidate_id),))
    with engine.begin() as conn:
        conn.exec_driver_sql("UPDATE medtwin_sessions SET expires_at = clock_timestamp() - interval '1 second'")
    with pytest.raises(DocumentServiceError, match="session_required"):
        reader.load(SESSION, PATIENT)
    assert_database_state(publication, 1)


def test_concurrent_chart_update_cannot_split_snapshot(publication, pdf, monkeypatch):
    engine, documents, _, writer, twin = publication
    original = writer.publish(SESSION, accepted(publication, pdf))
    reader = PostgresClinicalEvidenceReader(documents)
    projection = reader.history._state_from_snapshot
    started, release = Event(), Event()

    def pause_history(tx, *args, **kwargs):
        assert tx.execute("SHOW transaction_isolation").scalar_one() == "repeatable read"
        history = projection(tx, *args, **kwargs)
        started.set()
        assert release.wait(8)
        return history

    monkeypatch.setattr(reader.history, "_state_from_snapshot", pause_history)
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(reader.load, SESSION, PATIENT)
        try:
            assert started.wait(8)
            # Deliberately bypass the application advisory lock to verify the
            # PostgreSQL snapshot, not only cooperation of normal writers.
            with engine.begin() as conn:
                conn.execute(text("UPDATE medtwin_patients SET twin = NULL WHERE patient_id = :patient"),
                             {"patient": PATIENT})
        finally:
            release.set()
        before = pending.result(timeout=8)
    assert before.measurement_timeline[0].event_id == str(original.event_id)
    assert len(before.medication_reconciliation.timeline) == 1
    assert reader.load(SESSION, PATIENT).medication_reconciliation.timeline == ()
    # Restore the fixture so existing invariants can verify the isolated ledger.
    with engine.begin() as conn:
        conn.execute(text("UPDATE medtwin_patients SET twin = CAST(:twin AS jsonb) WHERE patient_id = :patient"),
                     {"patient": PATIENT, "twin": json.dumps(twin)})
    assert_database_state(publication, 1)


def test_assignment_revocation_serializes_with_snapshot_authorization(publication, monkeypatch):
    engine, documents, _, _, _ = publication
    reader = PostgresClinicalEvidenceReader(documents)
    projection = reader.history._state_from_snapshot
    authorized, resume = Event(), Event()

    def pause(tx, *args, **kwargs):
        authorized.set()
        assert resume.wait(8)
        return projection(tx, *args, **kwargs)

    monkeypatch.setattr(reader.history, "_state_from_snapshot", pause)
    remove_assignment = "DELETE FROM medtwin_assignments WHERE patient_id = :patient"
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(reader.load, SESSION, PATIENT)
        try:
            assert authorized.wait(8)
            with pytest.raises(DBAPIError) as denied:
                with engine.begin() as conn:
                    conn.exec_driver_sql("SET LOCAL lock_timeout = '150ms'")
                    conn.execute(text(remove_assignment), {"patient": PATIENT})
            assert denied.value.orig.sqlstate == "55P03"
        finally:
            resume.set()
        assert pending.result(timeout=8).patient_id == PATIENT
    with engine.begin() as conn:
        conn.execute(text(remove_assignment), {"patient": PATIENT})
    with pytest.raises(DocumentServiceError, match="not_found"):
        reader.load(SESSION, PATIENT)
    assert_database_state(publication, 0)
