"""Publication writes use real PostgreSQL 16 transactions in disposable test schemas."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone
import json
from pathlib import Path
from threading import Event
from uuid import uuid4

from pydantic import TypeAdapter
import pytest
from sqlalchemy import text

from ai.digital_twin.models import DigitalTwinPatient, DigitalTwinTimeline, EventType, MedicationEvent, VitalSign, VitalType
from app import clinical_publication_postgres
from app.clinical_publication import ClinicalPublicationPreparation, digital_twin_observation
from app.clinical_publication_postgres import PostgresClinicalPublication, PublicationBlocked
from app.document_lifecycle import DocumentServiceError
from app.document_review import Decision, ReviewRequest, fingerprint
from app.postgres_store import lock_workspace_scope
from test_document_postgres import ACTOR, PATIENT, SESSION, concurrent, extracted, postgres_docs
from test_document_processing import pdf

TABLES = ("medtwin_clinical_lab_events", "medtwin_clinical_lab_provenance", "medtwin_publication_receipts")


@pytest.fixture
def publication(postgres_docs):
    engine, documents, service = postgres_docs
    twin = DigitalTwinTimeline(DigitalTwinPatient(patient_id=PATIENT, display_name="Synthetic"))
    twin.patient.current_medications.append(
        MedicationEvent("synthetic medication", "synthetic dose", "oral", "daily", EventType.MEDICATION_START)
    )
    payload = TypeAdapter(DigitalTwinTimeline).dump_python(twin, mode="json")
    with engine.begin() as conn:
        schema = Path(__file__).with_name("clinical_publication_contract_fixture.sql")
        conn.exec_driver_sql(schema.read_text(encoding="utf-8"))
        conn.execute(text("UPDATE medtwin_patients SET twin = CAST(:twin AS jsonb) WHERE patient_id = :patient"),
                     {"twin": json.dumps(payload), "patient": PATIENT})
    return engine, documents, service, PostgresClinicalPublication(documents), payload


def accepted(publication, pdf, value=95, *, target=None, corrected=None, effective=None):
    _, documents, service, writer, _ = publication
    content = pdf(["Collection date: 2026-01-02", f"Glucose {value} mg/dL"])
    doc, candidate = extracted(documents, service, content)
    if corrected is None:
        request = ReviewRequest(candidate.candidate_id, 1, Decision.ACCEPT)
    else:
        request = ReviewRequest(candidate.candidate_id, 1, Decision.CORRECT, "Synthetic source checked", {
            "kind": "observation", "code": "glucose", "name": "Glucose", "value": corrected, "unit": "mg/dL",
            "effective": effective or {"precision": "day", "value": "2026-01-02"},
        })
    review = service.review(SESSION, PATIENT, doc, uuid4(), request)
    return ClinicalPublicationPreparation(writer).prepare(
        SESSION, PATIENT, doc, review.review_id, corrects_event_id=target,
    )


def assert_database_state(publication, count):
    engine, _, _, _, original_twin = publication
    with engine.begin() as conn:
        for table in TABLES:
            assert conn.exec_driver_sql(f"SELECT count(*) FROM {table}").scalar_one() == count
        assert conn.exec_driver_sql("""
            SELECT count(*) FROM medtwin_access_audit WHERE split_part(action, ':', 1) = 'clinical_publication'
        """).scalar_one() == count
        assert conn.exec_driver_sql("SELECT twin FROM medtwin_patients WHERE patient_id = 'synthetic-a'").scalar_one() == original_twin
        assert conn.exec_driver_sql("SELECT count(*) FROM medtwin_predictions").scalar_one() == 0


def test_atomic_publication_and_idempotent_replay(publication, pdf):
    engine, _, _, writer, _ = publication
    plan = accepted(publication, pdf)
    assert digital_twin_observation(plan, None) is None
    receipt = writer.publish(SESSION, plan)
    assert writer.publish(SESSION, plan) == receipt
    assert receipt.event_id == plan.event_id and str(receipt.review_id) == plan.event["review_id"]
    assert receipt.event_revision == 1 and receipt.status == "committed"
    with writer.snapshot() as tx:
        persisted = tx.publication_receipt(PATIENT, plan.event_id)
    assert persisted == receipt
    assert digital_twin_observation(plan, persisted)["publication_status"] == "published"
    with engine.begin() as conn:
        event = conn.exec_driver_sql("SELECT payload FROM medtwin_clinical_lab_events").scalar_one()
        assert event["effective"] == {"precision": "day", "value": "2026-01-02"}
        assert event["reviewer_id"] == ACTOR and event["original"]["value"] == 95
        assert event["verification_status"] == "clinician_verified"
    assert_database_state(publication, 1)


def test_concurrent_identical_publications_share_receipt(publication, pdf):
    _, _, _, writer, _ = publication
    plan = accepted(publication, pdf)
    first, second = concurrent(lambda _: writer.publish(SESSION, plan), [1, 2])
    assert first == second and first.event_id == plan.event_id
    assert_database_state(publication, 1)


def test_changed_body_conflicts_even_with_recomputed_fingerprint(publication, pdf):
    _, _, _, writer, _ = publication
    plan = accepted(publication, pdf)
    writer.publish(SESSION, plan)
    changed = deepcopy(plan.event)
    changed["finding"]["value"] = 100
    with pytest.raises(DocumentServiceError, match="idempotency_conflict"):
        writer.publish(SESSION, replace(plan, event=changed, fingerprint=fingerprint(changed)))
    assert_database_state(publication, 1)


def test_revoked_assignment_denies_previously_reviewed_publication(publication, pdf):
    engine, _, _, writer, _ = publication
    plan = accepted(publication, pdf)
    with engine.begin() as conn:
        conn.exec_driver_sql("DELETE FROM medtwin_assignments WHERE username = 'synthetic-doctor'")
    with pytest.raises(DocumentServiceError, match="not_found"):
        writer.publish(SESSION, plan)
    assert_database_state(publication, 0)


def test_concurrent_assignment_revocation_wins(publication, pdf, monkeypatch):
    engine, _, _, writer, _ = publication
    plan = accepted(publication, pdf)
    attempted = Event()

    def announce_lock(*args):
        attempted.set()
        lock_workspace_scope(*args)

    monkeypatch.setattr(clinical_publication_postgres, "lock_workspace_scope", announce_lock)
    with ThreadPoolExecutor(max_workers=1) as pool:
        with engine.begin() as conn:
            lock_workspace_scope(conn, True, PATIENT)
            conn.exec_driver_sql("DELETE FROM medtwin_assignments WHERE username = 'synthetic-doctor'")
            result = pool.submit(writer.publish, SESSION, plan)
            assert attempted.wait(4) and not result.done()
        with pytest.raises(DocumentServiceError, match="not_found"):
            result.result(timeout=5)
    assert_database_state(publication, 0)


def test_cross_patient_scope_even_when_clinician_assigned_to_both(publication, pdf):
    engine, _, _, writer, _ = publication
    plan = accepted(publication, pdf)
    with engine.begin() as conn:
        conn.exec_driver_sql("INSERT INTO medtwin_assignments VALUES ('synthetic-doctor', 'synthetic-b')")
    with pytest.raises(DocumentServiceError, match="not_found"):
        writer.publish(SESSION, replace(plan, event={**plan.event, "patient_id": "synthetic-b"}))
    assert_database_state(publication, 0)


def test_stale_candidate_revision(publication, pdf):
    engine, _, _, writer, _ = publication
    plan = accepted(publication, pdf)
    with engine.begin() as conn:
        conn.exec_driver_sql("UPDATE medtwin_document_candidates SET revision = revision + 1")
    with pytest.raises(DocumentServiceError, match="stale_revision"):
        writer.publish(SESSION, plan)
    assert_database_state(publication, 0)


@pytest.mark.parametrize(("table", "condition"), [
    ("medtwin_clinical_lab_events", "event_revision <> 1"),
    ("medtwin_clinical_lab_provenance", "review_id IS NULL"),
    ("medtwin_publication_receipts", "status <> 'committed'"),
    ("medtwin_access_audit", "split_part(action, ':', 1) <> 'clinical_publication'"),
])
def test_each_insertion_failure_rolls_back_and_allows_retry(publication, pdf, table, condition):
    engine, _, _, writer, _ = publication
    plan = accepted(publication, pdf)
    with engine.begin() as conn:
        conn.exec_driver_sql(f"ALTER TABLE {table} ADD CONSTRAINT test_publication_failure CHECK ({condition}) NOT VALID")
    with pytest.raises(DocumentServiceError, match="^publication_unavailable$"):
        writer.publish(SESSION, plan)
    assert_database_state(publication, 0)
    with engine.begin() as conn:
        conn.exec_driver_sql(f"ALTER TABLE {table} DROP CONSTRAINT test_publication_failure")
    assert writer.publish(SESSION, plan).event_id == plan.event_id
    assert_database_state(publication, 1)


def test_historical_correction_creates_link_and_incremented_revision(publication, pdf):
    engine, _, _, writer, _ = publication
    original = writer.publish(SESSION, accepted(publication, pdf))
    plan = accepted(publication, pdf, 99, target=str(original.event_id), corrected=98)
    correction = writer.publish(SESSION, plan)
    assert correction.event_revision == 2
    with engine.begin() as conn:
        rows = conn.exec_driver_sql("""
            SELECT event_id, event_revision, corrects_event_id, payload
            FROM medtwin_clinical_lab_events ORDER BY event_revision
        """).all()
    assert rows[0].event_id == original.event_id and rows[0].payload["finding"]["value"] == 95
    assert rows[1].corrects_event_id == original.event_id
    assert rows[1].payload["original"]["value"] == 99 and rows[1].payload["corrected"]["value"] == 98
    assert_database_state(publication, 2)


def test_conflict_recomputed_when_chart_changes_after_plan(publication, pdf):
    _, _, _, writer, _ = publication
    first = accepted(publication, pdf)
    second = accepted(publication, pdf, 99)
    assert first.eligible and second.eligible
    writer.publish(SESSION, first)
    with pytest.raises(PublicationBlocked) as caught:
        writer.publish(SESSION, second)
    assert caught.value.conflicts[0].code == "contradictory_documents"
    assert_database_state(publication, 1)


def test_competing_corrections_share_one_successor(publication, pdf):
    _, _, _, writer, _ = publication
    original = writer.publish(SESSION, accepted(publication, pdf))
    first = accepted(publication, pdf, 99, target=str(original.event_id), corrected=98)
    second = accepted(publication, pdf, 102, target=str(original.event_id), corrected=101)
    results = concurrent(lambda plan: writer.publish(SESSION, plan), [first, second])
    assert results.count("invalid_correction_target") == 1
    assert_database_state(publication, 2)


def test_conflicting_legacy_chart_units_are_visible(publication, pdf):
    engine, _, _, writer, baseline = publication
    plan = accepted(publication, pdf, corrected=95, effective={
        "precision": "instant", "value": "2026-01-02T09:00:00Z",
    })
    raw = deepcopy(baseline)
    vital = VitalSign(VitalType.GLUCOSE, 6, "mmol/L", datetime(2026, 1, 2, 9, tzinfo=timezone.utc))
    raw["vital_signs"] = [TypeAdapter(VitalSign).dump_python(vital, mode="json")]
    with engine.begin() as conn:
        conn.execute(text("UPDATE medtwin_patients SET twin = CAST(:twin AS jsonb) WHERE patient_id = :patient"),
                     {"twin": json.dumps(raw), "patient": PATIENT})
    with pytest.raises(PublicationBlocked) as caught:
        writer.publish(SESSION, plan)
    assert caught.value.conflicts[0].code == "incompatible_units"
    assert_database_state((*publication[:-1], raw), 0)


def test_medication_review_cannot_be_published(publication, pdf):
    _, documents, service, writer, _ = publication
    doc, candidate = extracted(documents, service, pdf(["Rx: metformin; route: oral"]), "prescription")
    review = service.review(SESSION, PATIENT, doc, uuid4(), ReviewRequest(candidate.candidate_id, 1, Decision.ACCEPT))
    with pytest.raises(DocumentServiceError, match="unsupported_publication"):
        ClinicalPublicationPreparation(writer).prepare(SESSION, PATIENT, doc, review.review_id)
    assert_database_state(publication, 0)
