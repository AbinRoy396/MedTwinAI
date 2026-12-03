from datetime import datetime, timezone
from uuid import uuid4

import pytest

from app.document_lifecycle import DocumentServiceError
from app.document_review import Decision, ReviewRequest
from app.medication_evidence import PostgresMedicationEvidenceReader
from app.medication_reconciliation import MedicationStatus, prepare_medication_safety
from test_clinical_publication_postgres import assert_database_state, publication
from test_document_postgres import PATIENT, SESSION, extracted, postgres_docs
from test_document_processing import pdf


def test_postgres_reconciliation_is_scoped_revocable_and_read_only(publication, pdf):
    engine, documents, service, _, _ = publication
    document_id, candidate = extracted(documents, service, pdf(["Rx: metformin; route: oral"]), "prescription")
    reader = PostgresMedicationEvidenceReader(documents)
    refs = ((document_id, candidate.candidate_id),)
    before = reader.load(SESSION, PATIENT, as_of=datetime.now(timezone.utc), candidate_refs=refs)
    assert any(row.status is MedicationStatus.EXTRACTION for row in before.timeline)
    review = service.review(SESSION, PATIENT, document_id, uuid4(),
                            ReviewRequest(candidate.candidate_id, 1, Decision.ACCEPT))
    as_of = datetime.now(timezone.utc)
    verified = reader.load(SESSION, PATIENT, as_of=as_of, candidate_refs=refs)
    assert verified == reader.load(SESSION, PATIENT, as_of=as_of, candidate_refs=refs * 2)
    safety = reader.evaluate_safety(SESSION, PATIENT, as_of=as_of, candidate_refs=refs)
    assert safety.snapshot_id == verified.snapshot_id
    assert not any(check.findings for check in safety.checks)
    row, = [item for item in verified.timeline if item.evidence.provenance.review_id == str(review.review_id)]
    assert row.evidence.verification == "clinician_verified" and row.status is MedicationStatus.UNKNOWN
    assert not prepare_medication_safety(verified).confirmed
    assert "Rx: metformin" not in repr(verified)
    with pytest.raises(DocumentServiceError, match="forbidden"):
        reader.evaluate_safety("research", PATIENT, as_of=as_of, candidate_refs=refs)
    with engine.begin() as conn:
        conn.exec_driver_sql("INSERT INTO medtwin_assignments VALUES ('synthetic-doctor', 'synthetic-b')")
        conn.exec_driver_sql("UPDATE medtwin_patients SET twin = NULL WHERE patient_id = 'synthetic-b'")
    with pytest.raises(DocumentServiceError, match="not_found"):
        reader.load(SESSION, "synthetic-b", as_of=as_of, candidate_refs=refs)
    with engine.begin() as conn:
        conn.exec_driver_sql("DELETE FROM medtwin_assignments WHERE username = 'synthetic-doctor' AND patient_id = 'synthetic-a'")
        assert conn.exec_driver_sql("SELECT count(*) FROM medtwin_document_reviews").scalar_one() == 1
    with pytest.raises(DocumentServiceError, match="not_found"):
        reader.load(SESSION, PATIENT, as_of=as_of, candidate_refs=refs)
    assert_database_state(publication, 0)
