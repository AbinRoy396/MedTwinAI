"""Committed history projection tests on a disposable PostgreSQL 16 schema."""

from copy import deepcopy
from datetime import datetime, timezone
import json
from uuid import UUID, uuid4

from pydantic import TypeAdapter
import pytest
from sqlalchemy import text

from ai.digital_twin.models import VitalSign, VitalType
from app.clinical_history_projection import PostgresClinicalHistoryProjection, correction_reference_kind
from app.clinical_publication import ClinicalPublicationPreparation
from app.document_lifecycle import DocumentServiceError
from app.document_review import Decision, ReviewRequest, fingerprint
from test_clinical_publication_postgres import accepted, assert_database_state, publication
from test_document_postgres import PATIENT, SESSION, concurrent, extracted, postgres_docs
from test_document_processing import pdf


def project(publication):
    return PostgresClinicalHistoryProjection(publication[1])


def lab(publication, pdf, name, value, unit, day):
    _, documents, service, writer, _ = publication
    doc, candidate = extracted(documents, service, pdf([f"Collection date: {day}", f"{name} {value} {unit}"]))
    review = service.review(SESSION, PATIENT, doc, uuid4(), ReviewRequest(candidate.candidate_id, 1, Decision.ACCEPT))
    return ClinicalPublicationPreparation(writer).prepare(SESSION, PATIENT, doc, review.review_id)


def test_committed_history_and_twin_input_keep_provenance_private(publication, pdf):
    _, _, _, writer, _ = publication
    plan = accepted(publication, pdf)
    receipt = writer.publish(SESSION, plan)
    projection = project(publication)
    page = projection.page(SESSION, PATIENT)
    assert page.next_cursor is None
    row, = page.items
    assert row["event_id"] == row["receipt_id"] == str(receipt.event_id)
    assert row["review_id"] == str(receipt.review_id)
    assert row["document_id"] == plan.event["document_id"] and row["candidate_id"] == plan.event["candidate_id"]
    assert row["finding"] == {"value": 95, "unit": "mg/dL",
                              "effective": {"precision": "day", "value": "2026-01-02"}}
    assert set(row["source_anchors"][0]) == {"anchor_id", "page"}
    assert "Glucose 95 mg/dL" not in json.dumps(row)
    assert writer.publish(SESSION, plan) == receipt
    assert projection.current_twin_candidates(SESSION, PATIENT, (receipt.event_id,) * 2) == (row,)
    assert_database_state(publication, 1)


def test_uncommitted_and_incomplete_records_are_excluded(publication, pdf):
    engine, _, _, writer, _ = publication
    plan = accepted(publication, pdf)
    projection = project(publication)
    # Stage the real SQL on a separate connection without the public writer's scope lock,
    # so this probe can observe PostgreSQL visibility before commit.
    with writer.snapshot() as tx:
        writer._insert(tx, plan, UUID(plan.event["document_id"]), UUID(plan.event["review_id"]))
        assert projection.page(SESSION, PATIENT).items == ()
    assert len(projection.page(SESSION, PATIENT).items) == 1
    with engine.begin() as conn:
        conn.exec_driver_sql("DELETE FROM medtwin_publication_receipts")
    assert projection.page(SESSION, PATIENT).items == ()
    assert projection.current_twin_candidates(SESSION, PATIENT, (plan.event_id,)) == ()


def test_missing_projection_schema_returns_sanitized_error(publication):
    engine, _, _, _, _ = publication
    with engine.begin() as conn:
        conn.exec_driver_sql("ALTER TABLE medtwin_publication_receipts RENAME TO synthetic_unavailable_receipts")
    with pytest.raises(DocumentServiceError, match="^history_unavailable$"):
        project(publication).page(SESSION, PATIENT)


def test_authorization_is_checked_on_initial_reads_and_cursor_replay(publication, pdf):
    engine, _, _, writer, _ = publication
    writer.publish(SESSION, accepted(publication, pdf))
    writer.publish(SESSION, lab(publication, pdf, "Sodium", 135, "mmol/L", "2026-01-02"))
    projection = project(publication)
    cursor = projection.page(SESSION, PATIENT, 1).next_cursor
    assert cursor
    with pytest.raises(DocumentServiceError, match="forbidden"):
        projection.page("research", PATIENT)
    with pytest.raises(DocumentServiceError, match="not_found"):
        projection.page(SESSION, "synthetic-b")
    with engine.begin() as conn:
        conn.exec_driver_sql("INSERT INTO medtwin_assignments VALUES ('synthetic-doctor', 'synthetic-b')")
    with pytest.raises(DocumentServiceError, match="invalid_cursor"):
        projection.page(SESSION, "synthetic-b", cursor=cursor)
    assert projection.page(SESSION, "synthetic-b").items == ()
    with engine.begin() as conn:
        conn.exec_driver_sql("DELETE FROM medtwin_assignments WHERE username = 'synthetic-doctor' AND patient_id = 'synthetic-a'")
    with pytest.raises(DocumentServiceError, match="not_found"):
        projection.page(SESSION, PATIENT, cursor=cursor)
    with engine.begin() as conn:
        conn.exec_driver_sql("UPDATE medtwin_sessions SET expires_at = clock_timestamp() - interval '1 second'")
    with pytest.raises(DocumentServiceError, match="session_required"):
        projection.page(SESSION, PATIENT)


def test_stable_pagination_excludes_backdated_insert(publication, pdf):
    _, _, _, writer, _ = publication
    for name, val, unit in [("Glucose", 95, "mg/dL"), ("Sodium", 135, "mmol/L"), ("ALT", 24, "U/L")]:
        writer.publish(SESSION, lab(publication, pdf, name, val, unit, "2026-01-02"))
    projection = project(publication)
    first = projection.page(SESSION, PATIENT, 1)
    assert first.next_cursor
    backdated = writer.publish(SESSION, lab(publication, pdf, "Creatinine", 1, "mg/dL", "2025-12-31"))
    middle = projection.page(SESSION, PATIENT, 1, first.next_cursor)
    last = projection.page(SESSION, PATIENT, 1, middle.next_cursor)
    ids = [row["event_id"] for row in first.items + middle.items + last.items]
    assert ids == sorted(set(ids)) and len(ids) == 3 and last.next_cursor is None
    assert projection.page(SESSION, PATIENT).items[0]["event_id"] == str(backdated.event_id)


def test_expired_and_tampered_cursors_fail_safely(publication, pdf):
    _, _, _, writer, _ = publication
    for name, val, unit in [("Glucose", 95, "mg/dL"), ("Sodium", 135, "mmol/L")]:
        writer.publish(SESSION, lab(publication, pdf, name, val, unit, "2026-01-02"))
    projection = project(publication)
    cursor = projection.page(SESSION, PATIENT, 1).next_cursor
    with pytest.raises(DocumentServiceError, match="invalid_cursor"):
        projection.page(SESSION, PATIENT, cursor=cursor + "x")
    body = cursor.rsplit(".", 2)[0] + ".1"
    with writer.snapshot() as tx:
        expired = f"{body}.{projection._sign(tx, PATIENT, body)}"
    with pytest.raises(DocumentServiceError, match="cursor_expired"):
        projection.page(SESSION, PATIENT, cursor=expired)


def test_snapshot_does_not_apply_new_correction_but_twin_rechecks_current_state(publication, pdf):
    _, _, _, writer, _ = publication
    writer.publish(SESSION, lab(publication, pdf, "Sodium", 135, "mmol/L", "2026-01-01"))
    original = writer.publish(SESSION, accepted(publication, pdf))
    projection = project(publication)
    first = projection.page(SESSION, PATIENT, 1)
    assert first.next_cursor
    corrected = writer.publish(SESSION, accepted(publication, pdf, 99, target=str(original.event_id), corrected=98))
    row, = projection.page(SESSION, PATIENT, cursor=first.next_cursor).items
    assert row["event_id"] == str(original.event_id) and row["superseded_by"] is None
    current = projection.current_twin_candidates(SESSION, PATIENT, (original.event_id, corrected.event_id))
    assert [item["event_id"] for item in current] == [str(corrected.event_id)]


def test_correction_chain_preserved_and_only_current_candidate_consumable(publication, pdf):
    _, _, _, writer, _ = publication
    first = writer.publish(SESSION, accepted(publication, pdf))
    options = [accepted(publication, pdf, val, target=str(first.event_id), corrected=val + 1) for val in (100, 110)]
    one, two = concurrent(lambda plan: writer.publish(SESSION, plan), options)
    assert "invalid_correction_target" in (one, two)
    second = two if isinstance(one, str) else one
    third = writer.publish(SESSION, accepted(publication, pdf, 120, target=str(second.event_id), corrected=121))
    projection = project(publication)
    rows = {row["event_id"]: row for row in projection.page(SESSION, PATIENT).items}
    assert rows[str(first.event_id)]["superseded_by"] == str(second.event_id)
    assert rows[str(second.event_id)]["corrects_event_id"] == str(first.event_id)
    assert rows[str(third.event_id)]["event_revision"] == 3
    assert rows[str(third.event_id)]["corrected"]["value"] == 121
    selected = projection.current_twin_candidates(SESSION, PATIENT, (first.event_id, second.event_id, third.event_id))
    assert [item["event_id"] for item in selected] == [str(third.event_id)]
    assert_database_state(publication, 3)


@pytest.mark.parametrize("damage", ["receipt", "units", "undated"])
def test_invalid_receipt_units_and_missing_date_are_excluded(publication, pdf, damage):
    engine, _, _, writer, _ = publication
    plan = accepted(publication, pdf)
    writer.publish(SESSION, plan)
    with engine.begin() as conn:
        if damage == "receipt":
            conn.exec_driver_sql("UPDATE medtwin_publication_receipts SET fingerprint = repeat('0', 64)")
        elif damage == "units":
            conn.exec_driver_sql("""UPDATE medtwin_clinical_lab_events
                SET payload = jsonb_set(payload, '{finding,unit}', '"invalid"')""")
        else:
            conn.exec_driver_sql("""UPDATE medtwin_clinical_lab_events
                SET effective_day = NULL, payload = jsonb_set(payload, '{effective}', 'null')""")
    projection = project(publication)
    assert projection.page(SESSION, PATIENT).items == ()
    assert projection.current_twin_candidates(SESSION, PATIENT, (plan.event_id,)) == ()


def test_ambiguous_legacy_correction_is_visible_without_guessed_link(publication, pdf):
    engine, _, _, writer, _ = publication
    plan = accepted(publication, pdf, corrected=96)
    writer.publish(SESSION, plan)
    legacy_ref = "measurement-legacy-derived-id"
    assert correction_reference_kind(legacy_ref) == "unresolved_legacy"
    # Simulate a migrated committed row carrying an unresolved legacy reference.
    with engine.begin() as conn:
        conn.execute(text("""UPDATE medtwin_clinical_lab_events
            SET payload = jsonb_set(payload, '{corrects_event_id}', to_jsonb(CAST(:legacy AS text)))"""),
                     {"legacy": legacy_ref})
        conn.execute(text("UPDATE medtwin_publication_receipts SET fingerprint = :value"),
                     {"value": fingerprint({**plan.event, "corrects_event_id": legacy_ref})})
    projection = project(publication)
    row, = projection.page(SESSION, PATIENT).items
    assert row["correction_status"] == "unresolved_legacy" and row["corrects_event_id"] is None
    assert projection.current_twin_candidates(SESSION, PATIENT, (plan.event_id,)) == ()


def test_new_clinical_conflict_stops_twin_eligibility_without_rewriting_ledger(publication, pdf):
    engine, _, _, writer, baseline = publication
    plan = accepted(publication, pdf)
    writer.publish(SESSION, plan)
    raw = deepcopy(baseline)
    vital = VitalSign(VitalType.GLUCOSE, 6, "mmol/L", datetime(2026, 1, 2, 9, tzinfo=timezone.utc))
    raw["vital_signs"] = [TypeAdapter(VitalSign).dump_python(vital, mode="json")]
    with engine.begin() as conn:
        conn.execute(text("UPDATE medtwin_patients SET twin = CAST(:twin AS jsonb) WHERE patient_id = :patient"),
                     {"twin": json.dumps(raw), "patient": PATIENT})
    projection = project(publication)
    assert len(projection.page(SESSION, PATIENT).items) == 1
    assert projection.current_twin_candidates(SESSION, PATIENT, (plan.event_id,)) == ()
    assert_database_state((*publication[:-1], raw), 1)
