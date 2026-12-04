from uuid import uuid4

from pydantic import TypeAdapter
from sqlalchemy import text

from ai.digital_twin.models import DigitalTwinPatient, DigitalTwinTimeline
from app.clinical_publication import ClinicalPublicationPreparation
from app.clinical_publication_postgres import PostgresClinicalPublication
from app.document_integration import queue_extraction, run_extraction
from app.document_review import Decision, ReviewRequest, fingerprint
from app.heart_benchmark_routes import HeartBenchmarkInference, build_heart_benchmark_router
from app.manual_clinical_entry import ManualEntryInput, append_entry
from app.medical_file_service import MedicalFileService
from app.patient_evidence_view import PatientEvidenceView, build_patient_evidence_router
from app.scan_report_association import AssociationReview, ScanReportAssociation, build_scan_association_router
from test_document_postgres import PATIENT, SESSION, postgres_docs
from test_document_processing import pdf
from test_phase12_medical_files import dicom
from test_phase13_extraction import clinical_app


def test_integrated_clinician_evidence_and_research_inference(clinical_app, pdf):
    engine, repo, docs, client = clinical_app
    application = client.app
    service = PatientEvidenceView(repo)
    application.include_router(build_patient_evidence_router(service))
    application.include_router(build_heart_benchmark_router(HeartBenchmarkInference(repo)))
    association = ScanReportAssociation(repo)
    application.include_router(build_scan_association_router(association))

    twin = DigitalTwinTimeline(DigitalTwinPatient(patient_id=PATIENT, display_name="Synthetic"))
    entry = append_entry(twin, ManualEntryInput.model_validate({
        "event_id": str(uuid4()), "occurred_at": "2025-01-02T10:00:00Z", "title": "Original synthetic entry",
        "details": {"kind": "allergy", "substance": "synthetic allergen"},
    }), "synthetic-doctor")
    append_entry(twin, ManualEntryInput.model_validate({
        "event_id": str(uuid4()), "occurred_at": "2025-01-02T10:00:00Z", "title": "Synthetic correction",
        "corrects_event_id": str(entry.event_id),
        "details": {"kind": "allergy", "substance": "synthetic allergen", "severity": "mild"},
    }), "synthetic-doctor")
    medication = append_entry(twin, ManualEntryInput.model_validate({
        "event_id": str(uuid4()), "occurred_at": "2025-01-03T10:00:00Z", "title": "Synthetic medication",
        "details": {"kind": "medication", "name": "metformin", "dose": "500 mg", "status": "historical"},
    }), "synthetic-doctor")
    correction = append_entry(twin, ManualEntryInput.model_validate({
        "event_id": str(uuid4()), "occurred_at": "2025-01-03T10:00:00Z", "title": "Synthetic medication correction",
        "corrects_event_id": str(medication.event_id),
        "details": {"kind": "medication", "name": "metformin", "dose": "250 mg",
                    "status": "clinician_confirmed_active"},
    }), "synthetic-doctor")
    stored = TypeAdapter(DigitalTwinTimeline).dump_python(twin, mode="json")
    with engine.begin() as db:
        db.execute(text("UPDATE medtwin_patients SET twin=CAST(:twin AS jsonb) WHERE patient_id=:patient"),
                   {"patient": PATIENT, "twin": TypeAdapter(DigitalTwinTimeline).dump_json(twin).decode()})

    def extract(kind, lines):
        record = docs.upload(SESSION, PATIENT, uuid4(), pdf(lines), kind, "application/pdf", None).record
        document = record.document.document_id
        queue_extraction(repo, PATIENT, document, record.document.revision)
        return document, run_extraction(repo, docs.storage, PATIENT, document).candidates

    doc, (lab,) = extract("lab_report", ["Collection date: 2026-01-02", "Specimen: serum", "Glucose 88 mg/dL"])
    reviewed = docs.review(SESSION, PATIENT, doc, uuid4(), ReviewRequest(
        lab.candidate_id, 1, Decision.CORRECT, "Synthetic value checked",
        {"kind": "observation", "code": "glucose", "name": "Glucose", "value": 89, "unit": "mg/dL",
         "effective": {"precision": "day", "value": "2026-01-02"}},
    ))
    writer = PostgresClinicalPublication(repo)
    receipt = writer.publish(SESSION, ClinicalPublicationPreparation(writer).prepare(
        SESSION, PATIENT, doc, reviewed.review_id,
    ))
    MedicalFileService(repo, docs.storage, docs.retention).upload(
        SESSION, PATIENT, "other_imaging", [("synthetic.dcm", "application/dicom", dicom(metadata=True))]
    )
    report, terms = extract("radiology_report", ["Study Instance UID: 2.25.1", "Impression: Synthetic finding"])
    for term in terms:
        docs.review(SESSION, PATIENT, report, uuid4(), ReviewRequest(term.candidate_id, 1, Decision.ACCEPT))
    association.review(SESSION, PATIENT, report, uuid4(), AssociationReview.model_validate({
        "study_uid": "2.25.1", "expected_revision": 0, "decision": "confirm", "note": "Synthetic identifiers checked",
    }))

    path = f"/v2/patients/{PATIENT}"
    view = client.get(path + "/longitudinal-evidence")
    assert view.status_code == 200, view.text
    result = view.json()
    assert len(result["manual_history"]) == 4 and len(result["current_manual_event_ids"]) == 2
    assert result["current_laboratory_event_ids"] == [str(receipt.event_id)]
    assert result["committed_laboratory_history"][0]["measurement"]["context"]["specimen"] == "serum"
    assert result["imaging_studies"][0]["association_status"] == "clinician_confirmed_metadata"
    assert result["imaging_studies"][0]["modality"] == ["CT"]
    assert result["imaging_studies"][0]["categories"] == ["other_imaging"]

    inference = path + "/research/heart-benchmark"
    features = {"age": 55, "sex": 1, "cp": 1, "trestbps": 130, "chol": 220, "fbs": 0, "restecg": 0}
    score = client.post(inference, json=features)
    assert score.status_code == 200, score.text
    assert 0 <= score.json()["benchmark_positive_class_score"] <= 1
    assert client.post(inference, json={**features, "slope": 1}).status_code == 422

    view = client.get(path + "/clinician-report")
    assert view.status_code == 200, view.text
    result = view.json()
    assert len(result["research_model_readiness"]) == 7
    assert any(row["finding"]["text"] == "Synthetic finding" for row in result["reviewed_radiology_statements"])
    assert result["medication_safety"]["missing_context"]
    medications = {row["evidence"]["source_event_id"]: row
                   for row in result["medication_reconciliation"]["timeline"]}
    original = medications[str(medication.event_id)]
    revised = medications[str(correction.event_id)]
    assert original["status"] == "historical_medication"
    assert original["superseded_by"] == fingerprint(
        [PATIENT, "clinician_medication_observation", "clinician_manual", str(correction.event_id)]
    )
    assert revised["evidence"]["corrects_evidence_id"] == fingerprint(
        [PATIENT, "clinician_medication_observation", "clinician_manual", str(medication.event_id)]
    )
    assert revised["status"] == "unknown_status"
    assert revised["evidence"]["course_id"] is None
    assert revised["evidence"]["provenance"]["actor_id"] == "synthetic-doctor"
    assert client.get(path.replace(PATIENT, "synthetic-b") + "/clinician-report").status_code == 404
    with engine.connect() as db:
        assert db.exec_driver_sql("SELECT twin FROM medtwin_patients WHERE patient_id='synthetic-a'").scalar_one() == stored
        assert db.exec_driver_sql("SELECT count(*) FROM medtwin_predictions").scalar_one() == 0


def test_new_routes_remain_unmounted():
    from app.main import app

    paths = app.openapi()["paths"]
    assert not any(marker in path for marker in (
        "/scan-associations", "/longitudinal-evidence", "/clinician-report", "/research/heart-benchmark",
    ) for path in paths)
