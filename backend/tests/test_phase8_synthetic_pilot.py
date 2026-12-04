"""Opt-in Phase 8 rehearsal. All writes belong to a disposable PostgreSQL schema."""

from datetime import datetime, timezone
import json
import os
from time import perf_counter
from uuid import NAMESPACE_URL, uuid5

from fastapi import FastAPI
from pydantic import TypeAdapter
import pytest
from sqlalchemy import text

from ai.digital_twin.medical_history import normalized_history
from ai.digital_twin.models import ClinicalEvent, DigitalTwinPatient, DigitalTwinTimeline, EventType, MedicationEvent
from app import workspace
from app.clinical_api_adapter import ClinicalApiAdapter
from app.clinical_history_projection import PostgresClinicalHistoryProjection
from app.clinical_publication import ClinicalPublicationPreparation
from app.document_integration import queue_extraction, run_extraction
from app.document_lifecycle import DocumentServiceError
from app.document_review import Decision, ReviewRequest
from conftest import test_client as local_client
from test_clinical_publication_postgres import assert_database_state, publication
from test_document_postgres import postgres_docs
from test_document_processing import pdf
from test_treatment_option_comparison import option, other, request


def _key(patient, operation):
    return uuid5(NAMESPACE_URL, f"medtwin-synthetic-phase-8/{patient}/{operation}")


@pytest.mark.skipif(os.getenv("MEDTWIN_DOCUMENT_LINUX_DEPLOYMENT_TEST") != "1",
                    reason="Requires opt-in non-root Linux and isolated PDF workers")
def test_phase8_synthetic_clinic_rehearsal(publication, pdf, monkeypatch):
    engine, documents, service, writer, _ = publication
    assert os.name == "posix" and os.geteuid() != 0
    monkeypatch.setattr(workspace, "AUTH_ENABLED", True)
    monkeypatch.setattr(workspace, "engine", engine)

    def no_prediction(*args, **kwargs):
        pytest.fail("Pilot invoked an inference path")

    from app import disease_risk_verification
    from ai.diseases import models

    monkeypatch.setattr(disease_risk_verification, "verify_synthetic_inference", no_prediction)
    for predictor in (models.BaseDiseaseModel, models.PublicTabularModel, models.PneumoniaModel):
        monkeypatch.setattr(predictor, "predict", no_prediction)

    username, password = "phase8-clinician", "phase8-test-only-password-0123456789"
    workspace.create_account(username, "clinician_reviewer", password)
    auth_app = FastAPI()
    auth_app.include_router(workspace.router)
    client = local_client(auth_app, base_url="https://localhost")
    login = client.post("/auth/login", json={"username": username, "password": password})
    assert login.status_code == 200 and login.json()["role"] == "clinician_reviewer"
    assert "HttpOnly" in login.headers["set-cookie"]
    token = login.cookies[workspace.COOKIE]
    patients = tuple(f"phase8-synthetic-{i:02}" for i in range(12))
    stamp = datetime(2026, 1, 1, tzinfo=timezone.utc)
    serializer = TypeAdapter(DigitalTwinTimeline)
    original_twins = {}
    with engine.begin() as conn:
        for index, patient in enumerate(patients):
            twin = DigitalTwinTimeline(DigitalTwinPatient(patient, f"Synthetic patient {index}",
                                                           created_at=stamp, updated_at=stamp, age=30 + index))
            twin.patient.current_medications.append(MedicationEvent(
                "metformin", "synthetic recorded dose", "oral", "daily", EventType.MEDICATION_START,
                started_at=stamp, recorded_at=stamp,
            ))
            twin.add_event(ClinicalEvent(
                event_id=str(_key(patient, "consultation")), event_type=EventType.CONSULTATION,
                title="Synthetic consultation", occurred_at=stamp, recorded_at=stamp, source="consultation",
                metadata={"author": username, "verification_status": "clinician_recorded", "details": {}},
            ))
            assert any(item["verification_status"] == "clinician_recorded" for item in normalized_history(twin))
            original_twins[patient] = serializer.dump_python(twin, mode="json")
            conn.execute(text("""
                INSERT INTO medtwin_patients (patient_id, profile, twin)
                VALUES (:patient, CAST(:profile AS jsonb), CAST(:twin AS jsonb))
            """), {"patient": patient, "profile": json.dumps({"display_name": f"Synthetic patient {index}"}),
                    "twin": json.dumps(original_twins[patient])})
            conn.execute(text("INSERT INTO medtwin_assignments VALUES (:actor, :patient)"),
                         {"actor": username, "patient": patient})
    prepare = ClinicalPublicationPreparation(writer)
    history = PostgresClinicalHistoryProjection(documents)
    adapter = ClinicalApiAdapter(documents)
    with engine.connect() as conn:
        versions = set(conn.exec_driver_sql("SELECT version FROM medtwin_schema_migrations").scalars())
    assert {"006_clinical_documents", "007_clinical_publication", "008_clinical_lock_capabilities"} <= versions

    def publish(patient, marker, value, replaces=None):
        content = pdf(["Collection date: 2026-01-02", f"Glucose {value} mg/dL"])
        upload_key = _key(patient, marker + "-upload")
        uploaded = service.upload(token, patient, upload_key, content, "lab_report", "application/pdf", None)
        document = uploaded.record.document
        assert service.upload(token, patient, upload_key, content, "lab_report", "application/pdf",
                              None).record.document.document_id == document.document_id
        queue_extraction(documents, patient, document.document_id, document.revision)
        extraction = run_extraction(documents, service.storage, patient, document.document_id, isolated=True)
        assert extraction.result == "review_required"
        candidate, = extraction.candidates
        review_request = ReviewRequest(candidate.candidate_id, candidate.revision, Decision.ACCEPT)
        if replaces is not None:
            review_request = ReviewRequest(candidate.candidate_id, candidate.revision, Decision.CORRECT,
                                           "Synthetic source verified", {
                                               "kind": "observation", "code": "glucose", "name": "Glucose",
                                               "value": value, "unit": "mg/dL",
                                               "effective": {"precision": "day", "value": "2026-01-02"},
                                           })
        review = service.review(token, patient, document.document_id, _key(patient, marker + "-review"), review_request)
        plan = prepare.prepare(token, patient, document.document_id, review.review_id,
                               corrects_event_id=str(replaces.event_id) if replaces else None)
        receipt = writer.publish(token, plan)
        assert writer.publish(token, plan) == receipt
        return receipt

    started = perf_counter()
    for index, patient in enumerate(patients):
        first = publish(patient, "initial", 91 + index)
        last = publish(patient, "correction", 92 + index, replaces=first) if index == 0 else first
        page = adapter.observations(token, patient, limit=1)
        state = history.load_longitudinal_state(token, patient)
        assert state == history.load_longitudinal_state(token, patient, page_size=1)
        assert dict(state.latest)["glucose"].event_id == str(last.event_id)
        assert page.items[0].reviewer_id == username and page.items[0].anchors
        if index == 0:
            assert page.next_cursor and len(state.timeline) == 2
        response = adapter.evidence(token, patient)
        assert response.trends and not response.trends[0].trend_eligible
        assert response.medications.records[0].status == "unknown_status"
        assert "verified_renal_context" in response.medication_safety.missing_context
        assert all(model.status != "READY" for model in response.model_readiness)
        comparison = adapter.compare(token, patient, request(
            option(), other(observation_ids=(str(last.event_id),)),
        ).model_dump_json().encode())
        assert "proposed_medication_safety_assessment" in comparison.options[0].checks_not_performed
        assert comparison.options[1].observations and comparison.patient_id == patient

    elapsed = perf_counter() - started
    with pytest.raises(DocumentServiceError, match="^not_found$"):
        adapter.evidence(token, "synthetic-b")
    with engine.begin() as conn:
        for patient, original in original_twins.items():
            assert conn.execute(text("SELECT twin FROM medtwin_patients WHERE patient_id = :patient"),
                                {"patient": patient}).scalar_one() == original
        conn.execute(text("DELETE FROM medtwin_assignments WHERE username = :actor AND patient_id = :patient"),
                     {"actor": username, "patient": patients[0]})
    with pytest.raises(DocumentServiceError, match="^not_found$"):
        adapter.evidence(token, patients[0])
    with engine.begin() as conn:
        conn.execute(text("UPDATE medtwin_sessions SET expires_at = clock_timestamp() - interval '1 second'"
                          " WHERE session_digest = :digest"), {"digest": workspace.session_digest(token)})
    with pytest.raises(DocumentServiceError, match="^session_required$"):
        adapter.evidence(token, patients[1])
    assert_database_state(publication, 13)
    print(f"PHASE9_PILOT patients={len(patients)} documents=13 publications=13 elapsed_seconds={elapsed:.3f}")
