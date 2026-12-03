"""Synthetic end-to-end reconstruction using the committed PostgreSQL ledger."""

from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest

from app import clinical_history_projection, clinical_publication_postgres
from app.clinical_history_projection import PostgresClinicalHistoryProjection
from app.document_lifecycle import DocumentServiceError
from test_clinical_history_projection_postgres import lab
from test_clinical_publication_postgres import accepted, assert_database_state, publication
from test_document_postgres import PATIENT, SESSION, postgres_docs
from test_document_processing import pdf


def test_reconstruction_preserves_backdated_records_and_correction_chain(publication, pdf):
    _, documents, _, writer, _ = publication
    projection = PostgresClinicalHistoryProjection(documents)
    assert not projection.load_longitudinal_state(SESSION, PATIENT).timeline
    original = writer.publish(SESSION, accepted(publication, pdf))
    previous = projection.load_longitudinal_state(SESSION, PATIENT)
    backdated = writer.publish(SESSION, lab(publication, pdf, "Sodium", 135, "mEq/L", "2025-12-31"))
    corrected = writer.publish(SESSION, accepted(publication, pdf, 99, target=str(original.event_id), corrected=98))
    state = projection.load_longitudinal_state(SESSION, PATIENT, page_size=1)
    assert state == projection.load_longitudinal_state(SESSION, PATIENT, page_size=100)
    assert state.snapshot_id != previous.snapshot_id
    assert state.timeline[0].event_id == str(backdated.event_id)
    assert {row.event_id for row in state.active} == {str(backdated.event_id), str(corrected.event_id)}
    assert dict(state.latest)["glucose"].corrects_event_id == str(original.event_id)
    assert dict(previous.latest)["glucose"].measurement.value == 95
    assert dict(state.latest)["glucose"].measurement.value == 98
    trend = projection.load_trend_summary(SESSION, PATIENT, page_size=1)
    assert trend == projection.load_trend_summary(SESSION, PATIENT, page_size=100)
    assert trend.source_snapshot_id == state.snapshot_id
    assert {row.event_id for series in trend.series for row in series.observations} == {
        str(backdated.event_id), str(corrected.event_id),
    }
    assert all(not series.trend_eligible and "unknown_specimen" in series.limitations for series in trend.series)
    assert [row.event_id for row in trend.correction_history] == [
        row.event_id for row in state.timeline if row.event_id != str(backdated.event_id)
    ]
    with pytest.raises(DocumentServiceError, match="not_found"):
        projection.load_longitudinal_state(SESSION, "synthetic-b")
    with pytest.raises(DocumentServiceError, match="forbidden"):
        projection.load_trend_summary("research", PATIENT)
    assert_database_state(publication, 3)


def test_concurrent_publication_cannot_split_snapshot(publication, pdf, monkeypatch):
    _, documents, _, writer, _ = publication
    original = writer.publish(SESSION, accepted(publication, pdf))
    correction = accepted(publication, pdf, 99, target=str(original.event_id), corrected=98)
    projection = PostgresClinicalHistoryProjection(documents)
    first_page, writer_attempted, release = Event(), Event(), Event()
    read_page = clinical_history_projection._Reader.rows_after
    lock_workspace = clinical_publication_postgres.lock_workspace_scope

    def hold_snapshot(reader, anchor, limit):
        rows = read_page(reader, anchor, limit)
        if anchor is None:
            first_page.set()
            assert release.wait(4)
        return rows

    def announce_writer(*args):
        writer_attempted.set()
        return lock_workspace(*args)

    monkeypatch.setattr(clinical_history_projection._Reader, "rows_after", hold_snapshot)
    monkeypatch.setattr(clinical_publication_postgres, "lock_workspace_scope", announce_writer)
    with ThreadPoolExecutor(max_workers=2) as pool:
        read = pool.submit(projection.load_longitudinal_state, SESSION, PATIENT, page_size=1)
        try:
            assert first_page.wait(4)
            write = pool.submit(writer.publish, SESSION, correction)
            assert writer_attempted.wait(4) and not write.done()
        finally:
            release.set()
        before = read.result(timeout=6)
        committed = write.result(timeout=6)
    assert [row.event_id for row in before.active] == [str(original.event_id)]
    assert len(before.timeline) == 1
    after = projection.load_longitudinal_state(SESSION, PATIENT)
    assert [row.event_id for row in after.active] == [str(committed.event_id)]
    assert len(after.timeline) == 2
    assert_database_state(publication, 2)

def test_committed_evidence_readiness_is_authorized_and_read_only(publication, pdf, monkeypatch):
    from app import disease_risk_verification

    monkeypatch.setattr(disease_risk_verification, "verify_synthetic_inference",
                        lambda *args: pytest.fail("clinical snapshot reached inference"))
    _, documents, _, writer, _ = publication
    receipt = writer.publish(SESSION, accepted(publication, pdf))
    projection = PostgresClinicalHistoryProjection(documents)
    result = projection.load_disease_risk_readiness(SESSION, PATIENT, "diabetes")
    assert "glucose" in result.incompatible_features
    feature = next(row for row in result.features if row.feature == "glucose")
    assert feature.evidence[0].receipt_id == str(receipt.event_id)
    assert "model_specimen_unverified" in feature.reasons
    assert "model_measurement_method_unverified" in feature.reasons
    with pytest.raises(DocumentServiceError, match="not_found"):
        projection.load_disease_risk_readiness(SESSION, "synthetic-b", "diabetes")
    with pytest.raises(DocumentServiceError, match="forbidden"):
        projection.load_disease_risk_readiness("research", PATIENT, "diabetes")
    assert_database_state(publication, 1)
