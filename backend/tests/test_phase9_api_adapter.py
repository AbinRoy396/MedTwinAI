import json
from uuid import uuid4

import pytest

from app.clinical_api_adapter import CLINICAL_REQUEST_BYTES, ClinicalApiAdapter, error_status
from app.document_lifecycle import DocumentServiceError
from test_clinical_publication_postgres import accepted, assert_database_state, publication
from test_document_postgres import PATIENT, SESSION, postgres_docs
from test_document_processing import pdf


def test_adapters_consume_migrated_authorized_snapshot(publication, pdf):
    engine, documents, _, writer, _ = publication
    receipt = writer.publish(SESSION, accepted(publication, pdf))
    adapter = ClinicalApiAdapter(documents)
    page = adapter.observations(SESSION, PATIENT, limit=1)
    assert page.items[0].receipt_id == receipt.event_id
    summary = adapter.evidence(SESSION, PATIENT)
    assert summary.longitudinal.latest_event_ids == (receipt.event_id,)
    assert len(summary.model_readiness) == 7 and all(row.status != "READY" for row in summary.model_readiness)
    result = adapter.compare(SESSION, PATIENT, json.dumps({"options": [
        {"option_id": "a", "display_name": "Synthetic option", "kind": "other",
         "observation_ids": [str(receipt.event_id)]},
        {"option_id": "b", "display_name": "Synthetic medication", "kind": "medication",
         "medication": {"name": "metformin"}},
    ]}).encode())
    assert result.options[0].observations[0].observation.receipt_id == receipt.event_id
    assert "proposed_medication_safety_assessment" in result.options[1].checks_not_performed
    for token, patient, status in (("", PATIENT, 401), ("unknown", PATIENT, 401),
                                   ("research", PATIENT, 403), (SESSION, "synthetic-b", 404)):
        with pytest.raises(DocumentServiceError) as error:
            adapter.evidence(token, patient)
        assert error_status(error.value)[0] == status
    with engine.begin() as conn:
        conn.exec_driver_sql("DELETE FROM medtwin_assignments WHERE patient_id = 'synthetic-a'")
    with pytest.raises(DocumentServiceError, match="^not_found$"):
        adapter.observations(SESSION, PATIENT)
    assert_database_state(publication, 1)


def test_adapter_invalid_values_and_document_references_fail_closed(publication):
    _, documents, _, _, _ = publication
    adapter = ClinicalApiAdapter(documents)
    for body, status in ((b"x" * (CLINICAL_REQUEST_BYTES + 1), 413),
                         (b'{"reviewer_id":"untrusted"}', 422),
                         (json.dumps({"candidate_refs": [{"document_id": str(uuid4()),
                                                         "candidate_id": str(uuid4())}]}).encode(), 404)):
        with pytest.raises(DocumentServiceError) as error:
            adapter.evidence(SESSION, PATIENT, body)
        assert error_status(error.value)[0] == status
    with pytest.raises(DocumentServiceError, match="^invalid_cursor$"):
        adapter.observations(SESSION, PATIENT, cursor="not-a-signed-cursor")
    with pytest.raises(DocumentServiceError, match="^invalid_input$"):
        adapter.observations(SESSION, "\n")
    assert error_status(DocumentServiceError("private internal text")) == (503, "temporarily_unavailable")
