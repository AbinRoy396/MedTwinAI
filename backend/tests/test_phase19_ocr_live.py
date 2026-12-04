"""Opt-in real OCR, authorization, correction and publication on PostgreSQL."""
import os
from uuid import uuid4

import pytest

from app.document_integration import run_extraction
from scripts.phase19_ocr import fixture
from test_document_postgres import PATIENT, SESSION, postgres_docs
from test_phase13_extraction import clinical_app


pytestmark = pytest.mark.skipif(os.getenv("MEDTWIN_REAL_OCR_TEST") != "1",
                                reason="Requires non-root Linux Tesseract and PostgreSQL")


def test_actual_ocr_requires_correction_and_never_activates_medication(clinical_app):
    engine, repo, docs, client = clinical_app
    root = f"/v2/patients/{PATIENT}/documents"

    def process(kind, text):
        data = fixture("single_image_pdf", "PDF", text)
        record = docs.upload(SESSION, PATIENT, uuid4(), data, kind, "application/pdf", None).record
        path = f"{root}/{record.document.document_id}"
        assert client.post(f"{path}/extraction").status_code == 202
        run = run_extraction(repo, docs.storage, PATIENT, record.document.document_id,
                             enable_ocr=True, isolated=True)
        assert run.result == "review_required", client.get(path).json()
        return path, run.candidates[0].candidate_id

    path, candidate = process("lab_report", "Collection date: 2026-01-02\nGlucose 88 mg/dL")
    details = client.get(f"{path}/candidates/{candidate}").json()
    assert details["proposed"]["value"] == 88
    assert "ocr_unverified_reading" in details["flags"]
    request = {"candidate_id": str(candidate), "expected_revision": 1, "decision": "accept"}
    assert client.post(f"{path}/reviews", headers={"Idempotency-Key": str(uuid4())}, json=request).status_code == 422
    response = client.post(f"{path}/reviews", headers={"Idempotency-Key": str(uuid4())}, json={
        **request, "decision": "correct_and_accept", "note": "Synthetic document checked",
        "corrected": {**details["proposed"], "value": 89},
    })
    assert response.status_code == 201, response.text

    with engine.begin() as conn:
        conn.exec_driver_sql("""
            UPDATE medtwin_patients SET twin='{"patient":{"patient_id":"synthetic-a",
            "display_name":"Synthetic"}}'::jsonb WHERE patient_id='synthetic-a'
        """)
        before = conn.exec_driver_sql("SELECT twin FROM medtwin_patients WHERE patient_id='synthetic-a'").scalar_one()
    assert client.post(f"{path}/reviews/{response.json()['review_id']}/publication").status_code == 200

    path, candidate = process("prescription", "Rx: metformin; dose: 500 mg; route: oral; frequency: daily")
    details = client.get(f"{path}/candidates/{candidate}").json()
    assert details["proposed"]["kind"] == "medication"
    review = client.post(f"{path}/reviews", headers={"Idempotency-Key": str(uuid4())}, json={
        "candidate_id": str(candidate), "expected_revision": 1, "decision": "correct_and_accept",
        "note": "Synthetic prescription reviewed",
        "corrected": {"kind": "medication", "name": "metformin", "ingredient_code": "metformin",
                      "dose": "500 mg", "route": "oral", "frequency": "daily", "effective": None},
    })
    assert review.status_code == 201, review.text
    assert client.post(f"{path}/reviews/{review.json()['review_id']}/publication").status_code == 422
    with engine.connect() as conn:
        assert conn.exec_driver_sql("SELECT twin FROM medtwin_patients WHERE patient_id='synthetic-a'").scalar_one() == before
        assert conn.exec_driver_sql("SELECT count(*) FROM medtwin_clinical_lab_events").scalar_one() == 1
