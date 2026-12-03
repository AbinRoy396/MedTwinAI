from contextlib import contextmanager, nullcontext
from dataclasses import replace
from datetime import datetime, timezone
import json
from uuid import UUID, uuid4

import pytest

from app.clinical_publication import (
    ClinicalPublicationPreparation, HistoryLab, PublicationReceipt, digital_twin_observation,
)
from app.document_lifecycle import DocumentServiceError
from app.document_review import Decision, ReviewRequest, canonical
from test_document_review import ReviewHarness


EFFECTIVE = {"precision": "day", "value": "2026-01-02"}


class PublicationHarness(ReviewHarness):
    def __init__(self, text="Collection date: 2026-01-02\nGlucose 95 mg/dL", kind="lab_report"):
        super().__init__(text, kind)
        self.history = ()
        self.publications = {}

    def snapshot(self):
        return nullcontext(self)

    def history_labs(self, patient_id, code):
        return self.history

    def publication_receipt(self, patient_id, event_id):
        return self.publications.get(event_id)

    def prepare(self, review_id, **kwargs):
        return ClinicalPublicationPreparation(self).prepare(
            "synthetic-session", self.doc.patient_id, self.doc.document_id, review_id, **kwargs,
        )

    def lab(self, **kwargs):
        return HistoryLab(**{
            "patient_id": self.doc.patient_id, "event_id": "synthetic-history-id", "code": "glucose",
            "value": 95, "unit": "mg/dL", "effective": EFFECTIVE, "document_id": uuid4(), **kwargs,
        })


def receipt(plan):
    return PublicationReceipt(plan.event["patient_id"], plan.event_id, plan.fingerprint, datetime.now(timezone.utc),
                              UUID(plan.event["review_id"]))


def correct(harness, **kwargs):
    finding = {"kind": "observation", "name": "Glucose", "code": "glucose", "value": 97,
               "unit": "mg/dL", "effective": EFFECTIVE, **kwargs}
    return harness.submit(ReviewRequest(
        harness.entry.candidate_id, harness.entry.revision, Decision.CORRECT, "Verified from source", finding,
    ))


def test_accepted_lab_maps_deterministic_provenance_without_mutation():
    harness = PublicationHarness()
    review = harness.submit()
    plan = harness.prepare(review.review_id)
    assert plan == harness.prepare(review.review_id)
    assert plan.eligible and not plan.conflicts
    event = plan.event
    assert (event["patient_id"], event["document_id"], event["candidate_id"], event["review_id"]) == (
        harness.doc.patient_id, str(harness.doc.document_id), str(harness.entry.candidate_id), str(review.review_id),
    )
    assert event["verification_status"] == "clinician_verified"
    assert event["reviewer_id"] == harness.actor.actor_id
    assert event["source_anchors"][0]["page"] == 1 and event["source_anchors"][0]["text"] == "Glucose 95 mg/dL"
    assert event["effective"] == EFFECTIVE and event["original"]["value"] == 95
    assert event["publication_status"] == "proposed"
    assert not harness.history and not harness.publications


@pytest.mark.parametrize("decision", [Decision.REJECT, Decision.CLARIFY])
def test_rejected_and_clarification_decisions_are_ineligible(decision):
    harness = PublicationHarness()
    reviewed = harness.submit(ReviewRequest(harness.entry.candidate_id, 1, decision))
    with pytest.raises(DocumentServiceError, match="review_not_accepted"):
        harness.prepare(reviewed.review_id)


def test_pending_review_is_ineligible():
    with pytest.raises(DocumentServiceError, match="review_pending"):
        PublicationHarness().prepare(None)


@pytest.mark.parametrize(("change", "code"), [
    ({"effective": None}, "missing_clinical_date"),
    ({"unit": "unrecognized"}, "incompatible_unit"),
])
def test_ineligible_data_is_caught_again_at_publication_boundary(change, code):
    harness = PublicationHarness()
    review = harness.submit()
    payload = json.loads(review.extraction_json)
    payload["proposed"].update(change)
    snapshot = canonical(payload)
    harness.entry = replace(harness.entry, extraction_json=snapshot)
    harness.reviews[review.review_id] = replace(review, extraction_json=snapshot)
    with pytest.raises(DocumentServiceError, match=code):
        harness.prepare(review.review_id)


@pytest.mark.parametrize(("history", "code"), [
    ({}, "possible_duplicate"),
    ({"unit": "mmol/L"}, "incompatible_units"),
    ({"effective": None}, "existing_date_unresolved"),
    ({"document_id": None, "value": 101}, "conflicting_measurements"),
    ({"value": 101}, "contradictory_documents"),
    ({"effective": {"precision": "instant", "value": "2026-01-02T07:00:00Z"}}, "date_precision_overlap"),
])
def test_history_conflicts_are_structured_and_never_overwrite(history, code):
    harness = PublicationHarness()
    old = harness.lab(**history)
    harness.history = (old,)
    plan = harness.prepare(harness.submit().review_id)
    assert not plan.eligible
    assert [(item.code, item.existing_event_id) for item in plan.conflicts] == [(code, old.event_id)]
    assert harness.history == (old,)


def test_correction_preserves_prior_event_and_unrelated_conflicts():
    harness = PublicationHarness()
    old = harness.lab()
    harness.history = (old,)
    review = correct(harness)
    plan = harness.prepare(review.review_id, corrects_event_id=old.event_id)
    assert plan.eligible and plan.conflicts[0].code == "explicit_correction"
    assert plan.event["corrects_event_id"] == old.event_id
    assert plan.event["original"]["value"] == 95
    assert plan.event["corrected"]["value"] == 97
    assert harness.history == (old,)
    harness.history += (harness.lab(event_id="other-event", value=99),)
    assert not harness.prepare(review.review_id, corrects_event_id=old.event_id).eligible
    harness.history = (replace(old, superseded_by="another-correction"),)
    with pytest.raises(DocumentServiceError, match="invalid_correction_target"):
        harness.prepare(review.review_id, corrects_event_id=old.event_id)


def test_repeated_publication_and_changed_correction_target():
    harness = PublicationHarness()
    review = correct(harness)
    plan = harness.prepare(review.review_id)
    committed = receipt(plan)
    harness.publications[plan.event_id] = committed
    replay = harness.prepare(review.review_id)
    assert replay.existing_receipt == committed and not replay.eligible
    with pytest.raises(DocumentServiceError, match="idempotency_conflict"):
        harness.prepare(review.review_id, corrects_event_id="different-target")


def test_stale_candidate_and_cross_patient_evidence_fail_closed():
    harness = PublicationHarness()
    review = harness.submit()
    candidate = harness.entry
    harness.entry = replace(candidate, revision=candidate.revision + 1)
    with pytest.raises(DocumentServiceError, match="stale_revision"):
        harness.prepare(review.review_id)
    harness.entry = replace(candidate, patient_id="foreign-patient")
    with pytest.raises(DocumentServiceError, match="not_found"):
        harness.prepare(review.review_id)
    harness.entry = candidate
    harness.history = (harness.lab(patient_id="foreign-patient"),)
    with pytest.raises(DocumentServiceError, match="not_found"):
        harness.prepare(review.review_id)


def test_revocation_is_checked_before_reading_a_publication_replay():
    harness = PublicationHarness()
    review = harness.submit()
    plan = harness.prepare(review.review_id)
    harness.publications[plan.event_id] = receipt(plan)
    harness.allowed = False
    with pytest.raises(DocumentServiceError, match="not_found"):
        harness.prepare(review.review_id)


def test_audit_failure_simulation_never_creates_a_committed_twin_input():
    # A future writer must withhold its receipt until the audit and event commit together.
    harness = PublicationHarness()
    plan = harness.prepare(harness.submit().review_id)
    pending = receipt(plan)
    with pytest.raises(OSError, match="synthetic audit unavailable"):
        with simulated_transaction(harness, pending):
            raise OSError("synthetic audit unavailable")
    assert not harness.publications
    assert digital_twin_observation(plan, harness.publications.get(plan.event_id)) is None


@contextmanager
def simulated_transaction(harness, pending):
    """Test-only receipt visibility simulation, with no chart writer."""
    yield
    harness.publications[pending.event_id] = pending


def test_digital_twin_handoff_requires_matching_commit_and_keeps_clinical_time():
    harness = PublicationHarness()
    instant = {"precision": "instant", "value": "2026-01-02T07:00:00+05:30"}
    plan = harness.prepare(correct(harness, effective=instant).review_id)
    committed = receipt(plan)
    assert digital_twin_observation(plan, None) is None
    assert digital_twin_observation(plan, replace(committed, patient_id="foreign-patient")) is None
    assert digital_twin_observation(plan, committed, superseded_by="followup") is None
    observation = digital_twin_observation(plan, committed)
    assert observation["effective"] == instant and observation["publication_status"] == "published"
    assert observation["finding"]["value"] == 97
    assert plan.event["publication_status"] == "proposed"


def test_medication_review_is_evidence_only():
    harness = PublicationHarness("Rx: metformin; route: oral", "prescription")
    review = harness.submit()
    with pytest.raises(DocumentServiceError, match="unsupported_publication"):
        harness.prepare(review.review_id)
    assert not harness.history and not harness.publications
