from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from threading import Barrier, Lock
from uuid import uuid4

import pytest

from ai.ehr.document_findings import extract_candidates
from app.document_lifecycle import (
    Document, DocumentServiceError, DocumentState as State, transition_document, verify_integrity,
)
from app.document_review import (
    Actor, Candidate, Decision, DocumentReviewService, ReviewRequest,
    prepare_history_event, upload_fingerprint,
)


class ReviewHarness:
    """Test-only protocol double. It makes no database transaction claims."""

    def __init__(self, line, kind):
        self.doc = Document("synthetic-patient", uuid4(), State.REVIEW_REQUIRED)
        extraction = extract_candidates([{
            "number": 1, "method": "native", "text": line,
        }], kind, "synthetic")[0]
        self.entry = Candidate.from_extraction(self.doc, uuid4(), extraction)
        self.reviews = {}
        self.replays = {}
        self.actor = Actor("synthetic-clinician", "clinician_reviewer")
        self.allowed = True
        self.force_cas_failure = False
        self.other_open = False

    def transaction(self):
        return nullcontext(self)

    def authenticate(self, token):
        return self.actor if token == "synthetic-session" else None

    def assigned(self, actor_id, patient_id):
        return self.allowed and actor_id == self.actor.actor_id and patient_id == self.doc.patient_id

    def document(self, patient_id, document_id):
        return self.doc

    def candidate(self, patient_id, document_id, candidate_id):
        return self.entry

    def replay(self, scope):
        return self.replays.get(scope)

    def review(self, patient_id, document_id, review_id):
        return self.reviews.get(review_id)

    def has_other_open_candidates(self, candidate):
        return self.other_open

    def commit_review(
        self, document, candidate, review, scope, replay, *,
        expected_document_revision, expected_candidate_revision,
    ):
        if (self.force_cas_failure or scope in self.replays
                or self.doc.revision != expected_document_revision
                or self.entry.revision != expected_candidate_revision):
            return False
        self.doc, self.entry = document, candidate
        self.reviews[review.review_id] = review
        self.replays[scope] = replay
        return True

    def submit(self, request=None, **kwargs):
        return DocumentReviewService(self).submit(**{
            "session_token": "synthetic-session", "patient_id": self.doc.patient_id,
            "document_id": self.doc.document_id, "idempotency_key": uuid4(),
            "request": request or ReviewRequest(self.entry.candidate_id, 1, Decision.ACCEPT),
            **kwargs,
        })


@pytest.fixture
def review():
    return ReviewHarness("Collection date: 2026-01-02\nGlucose 95 mg/dL", "lab_report")


def test_lifecycle_and_expiry():
    now = datetime.now(timezone.utc)
    doc = Document("synthetic", uuid4(), expires_at=now + timedelta(minutes=1))
    with pytest.raises(DocumentServiceError, match="invalid_transition"):
        transition_document(doc, State.REVIEWED, doc.revision, now=now)
    with pytest.raises(DocumentServiceError, match="invalid_transition"):
        transition_document(doc, State.EXPIRED, doc.revision, now=now)
    for state in (State.QUEUED, State.EXTRACTING, State.FAILED, State.QUARANTINED,
                  State.QUEUED, State.EXTRACTING, State.REVIEW_REQUIRED, State.REVIEWED):
        doc = transition_document(doc, state, doc.revision, now=now)
    with pytest.raises(DocumentServiceError, match="stale_document"):
        transition_document(doc, State.EXPIRED, 1, now=now)
    expired = transition_document(doc, State.EXPIRED, doc.revision, now=doc.expires_at)
    with pytest.raises(DocumentServiceError, match="document_expired"):
        transition_document(expired, State.QUEUED, expired.revision, now=doc.expires_at)
    rejected = transition_document(Document("synthetic", uuid4()), State.REJECTED, 1)
    with pytest.raises(DocumentServiceError, match="invalid_transition"):
        transition_document(rejected, State.QUEUED, 2)


@pytest.mark.parametrize(("kwargs", "code"), [
    ({"session_token": None}, "session_required"),
    ({"session_token": "expired"}, "session_required"),
    ({"patient_id": "another-patient"}, "not_found"),
    ({"document_id": uuid4()}, "not_found"),
])
def test_authorization_and_document_scope(review, kwargs, code):
    with pytest.raises(DocumentServiceError, match=code):
        review.submit(**kwargs)
    assert not review.reviews


@pytest.mark.parametrize("role", ["administrator", "researcher"])
def test_wrong_role_is_denied(review, role):
    review.actor = replace(review.actor, role=role)
    with pytest.raises(DocumentServiceError, match="forbidden"):
        review.submit()


def test_scope_is_checked_even_when_adapter_returns_foreign_candidate(review):
    review.entry = replace(review.entry, patient_id="other-patient")
    with pytest.raises(DocumentServiceError, match="not_found"):
        review.submit()


def test_expiration_blocks_review_before_cleanup(review):
    review.doc = replace(review.doc, expires_at=datetime.now(timezone.utc) - timedelta(seconds=1))
    with pytest.raises(DocumentServiceError, match="document_expired"):
        review.submit()


def test_duplicate_review_and_conflicting_replay(review):
    key = uuid4()
    first = review.submit(idempotency_key=key)
    assert first == review.submit(idempotency_key=key)
    assert review.doc.state is State.REVIEWED
    assert len(review.reviews) == 1
    assert first.reviewer_id == review.actor.actor_id
    with pytest.raises(DocumentServiceError, match="idempotency_conflict"):
        review.submit(ReviewRequest(review.entry.candidate_id, 1, Decision.REJECT), idempotency_key=key)
    review.allowed = False
    with pytest.raises(DocumentServiceError, match="not_found"):
        review.submit(idempotency_key=key)


def test_clarification_correction_and_stale_revision(review):
    initial = review.submit(ReviewRequest(review.entry.candidate_id, 1, Decision.CLARIFY))
    assert review.doc.state is State.REVIEW_REQUIRED
    corrected = {"kind": "observation", "code": "glucose", "name": "Glucose", "value": 96,
                 "unit": "mg/dL", "effective": {"precision": "day", "value": "2026-01-02"}}
    request = ReviewRequest(review.entry.candidate_id, 2, Decision.CORRECT, "Source checked", corrected)
    with pytest.raises(DocumentServiceError, match="stale_revision"):
        review.submit(replace(request, expected_revision=1))
    review.other_open = True
    final = review.submit(request)
    with pytest.raises(DocumentServiceError, match="stale_revision"):
        review.submit(replace(request, corrected={**corrected, "value": 97}))
    event = prepare_history_event(final)
    assert final.supersedes_review_id == initial.review_id
    assert event["original"]["value"] == 95
    assert event["corrected"]["value"] == 96
    assert event["effective"] == {"precision": "day", "value": "2026-01-02"}
    assert event["source_anchors"][0]["text"] == "Glucose 95 mg/dL"
    assert event["verification_status"] == "clinician_verified"
    assert event["patient_id"] == review.doc.patient_id
    assert event["document_id"] == str(review.doc.document_id)
    assert event["review_id"] == str(final.review_id)
    assert event["candidate_id"] == str(review.entry.candidate_id)


def test_lost_compare_and_swap_returns_conflict(review):
    review.force_cas_failure = True
    with pytest.raises(DocumentServiceError, match="stale_revision"):
        review.submit()
    assert not review.reviews and not review.replays
    assert review.entry.revision == 1


def test_concurrent_corrections_submit_only_one_revision(review, monkeypatch):
    read_candidate = review.candidate
    commit_review = review.commit_review
    synchronized_reads = Barrier(2, timeout=5)
    write_lock = Lock()

    def candidate(*args):
        snapshot = read_candidate(*args)
        synchronized_reads.wait()
        return snapshot

    def commit(*args, **kwargs):
        with write_lock:
            return commit_review(*args, **kwargs)

    monkeypatch.setattr(review, "candidate", candidate)
    monkeypatch.setattr(review, "commit_review", commit)

    def correct(value):
        finding = {"kind": "observation", "code": "glucose", "name": "Glucose", "value": value,
                   "unit": "mg/dL", "effective": {"precision": "day", "value": "2026-01-02"}}
        try:
            review.submit(ReviewRequest(review.entry.candidate_id, 1, Decision.CORRECT, "Checked", finding))
            return "saved"
        except DocumentServiceError as error:
            return str(error)

    with ThreadPoolExecutor(max_workers=2) as executor:
        assert sorted(executor.map(correct, (96, 97))) == ["saved", "stale_revision"]
    assert len(review.reviews) == len(review.replays) == 1


def test_medication_review_is_evidence_only():
    review = ReviewHarness("Rx: metformin; route: oral", "prescription")
    accepted = review.submit()
    assert accepted.decision is Decision.ACCEPT
    with pytest.raises(DocumentServiceError, match="unsupported_publication"):
        prepare_history_event(accepted)


def test_ambiguous_or_rejected_observation_cannot_be_published():
    review = ReviewHarness("Glucose 95 unknown\nGlucose 98 unknown", "lab_report")
    with pytest.raises(DocumentServiceError, match="ineligible_finding"):
        review.submit()
    rejected = review.submit(ReviewRequest(review.entry.candidate_id, 1, Decision.REJECT))
    with pytest.raises(DocumentServiceError, match="review_not_accepted"):
        prepare_history_event(rejected)


@pytest.mark.parametrize(("instant", "valid"), [
    ("2026-01-02T08:30:00+05:30", True),
    ("2026-01-02T08:30:00", False),
    ("2026-01-02T08:30:00-00:00", False),
])
def test_instant_date_precision(review, instant, valid):
    corrected = {"kind": "observation", "code": "glucose", "name": "Glucose", "value": 95,
                 "unit": "mg/dL", "effective": {"precision": "instant", "value": instant}}
    request = ReviewRequest(review.entry.candidate_id, 1, Decision.CORRECT, "Timestamp verified", corrected)
    if valid:
        assert prepare_history_event(review.submit(request))["effective"] == corrected["effective"]
    else:
        with pytest.raises(DocumentServiceError, match="ineligible_finding"):
            review.submit(request)


def test_upload_fingerprint_and_integrity():
    from hashlib import sha256

    value = upload_fingerprint(b"synthetic", "lab_report", "application/pdf")
    assert value == upload_fingerprint(b"synthetic", "lab_report", " Application/PDF ")
    assert value != upload_fingerprint(b"synthetic", "lab_report", "application/pdf", uuid4())
    assert value != upload_fingerprint(b"changed", "lab_report", "application/pdf")
    digest = sha256(b"synthetic").hexdigest()
    verify_integrity(b"synthetic", digest)
    with pytest.raises(DocumentServiceError, match="integrity_failure"):
        verify_integrity(b"changed", digest)
