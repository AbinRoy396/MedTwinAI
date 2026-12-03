from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest

from app.clinical_evidence import PostgresClinicalEvidenceReader
from app.document_lifecycle import DocumentServiceError
from app.treatment_option_comparison import PostgresTreatmentOptionComparer
from test_clinical_publication_postgres import accepted, assert_database_state, publication
from test_document_postgres import PATIENT, SESSION, extracted, postgres_docs
from test_document_processing import pdf
from test_treatment_option_comparison import option, other, request


def test_comparison_authorization_candidate_scope_and_no_writes(publication, pdf):
    engine, documents, service, writer, _ = publication
    receipt = writer.publish(SESSION, accepted(publication, pdf))
    doc, candidate = extracted(documents, service, pdf(["Rx: metformin; route: oral"]), "prescription")
    comparer = PostgresTreatmentOptionComparer(PostgresClinicalEvidenceReader(documents))
    refs = ((doc, candidate.candidate_id),)
    inputs = request(option(), other(observation_ids=(str(receipt.event_id),)))
    with engine.begin() as conn:
        audit_count = conn.exec_driver_sql("SELECT COUNT(*) FROM medtwin_access_audit").scalar_one()
        documents_count = conn.exec_driver_sql("SELECT COUNT(*) FROM medtwin_documents").scalar_one()
    result = comparer.compare(SESSION, PATIENT, inputs, candidate_refs=refs)
    mention, = result.options[0].documented_medication_evidence
    assert mention.status.value == "unverified_medication_candidate"
    assert result.options[1].observations[0].observation.receipt_id == str(receipt.event_id)
    assert "Rx: metformin" not in repr(result)
    for session, patient, error in (("", PATIENT, "session_required"), ("research", PATIENT, "forbidden"),
                                    (SESSION, "synthetic-b", "not_found")):
        with pytest.raises(DocumentServiceError, match=error):
            comparer.compare(session, patient, inputs, candidate_refs=refs)
    with engine.begin() as conn:
        assert conn.exec_driver_sql("SELECT COUNT(*) FROM medtwin_access_audit").scalar_one() == audit_count
        assert conn.exec_driver_sql("SELECT COUNT(*) FROM medtwin_documents").scalar_one() == documents_count
        conn.exec_driver_sql("INSERT INTO medtwin_assignments VALUES ('synthetic-doctor', 'synthetic-b')")
        conn.exec_driver_sql("UPDATE medtwin_patients SET twin = NULL WHERE patient_id = 'synthetic-b'")
    with pytest.raises(DocumentServiceError, match="not_found"):
        comparer.compare(SESSION, "synthetic-b", inputs, candidate_refs=refs)
    isolated = comparer.compare(SESSION, "synthetic-b", inputs)
    assert not isolated.options[1].observations
    assert not isolated.options[1].source_references
    with engine.begin() as conn:
        conn.exec_driver_sql("DELETE FROM medtwin_assignments WHERE patient_id = 'synthetic-a'")
    with pytest.raises(DocumentServiceError, match="not_found"):
        comparer.compare(SESSION, PATIENT, inputs)
    with engine.begin() as conn:
        conn.exec_driver_sql("UPDATE medtwin_sessions SET expires_at = clock_timestamp() - interval '1 second'")
    with pytest.raises(DocumentServiceError, match="session_required"):
        comparer.compare(SESSION, "synthetic-b", inputs)
    assert_database_state(publication, 1)


def test_comparison_uses_single_capture_during_concurrent_correction(publication, pdf, monkeypatch):
    _, documents, _, writer, _ = publication
    original = writer.publish(SESSION, accepted(publication, pdf))
    correction = accepted(publication, pdf, 99, target=str(original.event_id), corrected=98)
    reader = PostgresClinicalEvidenceReader(documents)
    comparer = PostgresTreatmentOptionComparer(reader)
    projection = reader.history._state_from_snapshot
    inputs = request(option(), other(observation_ids=(str(original.event_id),)))
    started, release, write_entered = Event(), Event(), Event()

    def pause(*args, **kwargs):
        state = projection(*args, **kwargs)
        started.set()
        assert release.wait(8)
        return state

    from app import clinical_publication_postgres

    lock = clinical_publication_postgres.lock_workspace_scope

    def signal_write(*args, **kwargs):
        write_entered.set()
        return lock(*args, **kwargs)

    monkeypatch.setattr(reader.history, "_state_from_snapshot", pause)
    monkeypatch.setattr(clinical_publication_postgres, "lock_workspace_scope", signal_write)
    with ThreadPoolExecutor(max_workers=2) as pool:
        pending = pool.submit(comparer.compare, SESSION, PATIENT, inputs)
        try:
            assert started.wait(8)
            update = pool.submit(writer.publish, SESSION, correction)
            assert write_entered.wait(8) and not update.done()
        finally:
            release.set()
        before = pending.result(timeout=8)
        corrected = update.result(timeout=8)
    after = comparer.compare(SESSION, PATIENT, inputs)
    assert [item.observation.event_id for item in before.options[1].observations] == [str(original.event_id)]
    assert {item.observation.event_id for item in after.options[1].observations} == {
        str(original.event_id), str(corrected.event_id),
    }
    assert after.clinical_snapshot_id != before.clinical_snapshot_id
    assert_database_state(publication, 2)
