"""Read-only metadata proposals and append-only clinician association decisions."""
from datetime import date, datetime, timezone
import json
import re
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from starlette.concurrency import run_in_threadpool

from . import workspace
from .document_integration import AuditRecord, scoped_actor, scoped_record
from .document_lifecycle import DocumentServiceError, DocumentState, require_active
from .document_routes import DocumentRoute, IDEMPOTENCY_PARAMETER, UploadTooLarge, media_type, uuid_header
from .medical_file_routes import bounded_stream
from .medical_file_validation import dicom_category_error


ROUTE = workspace.DOCUMENT_PREFIX + "/{document_id}/scan-associations"
UID = re.compile(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*))+")


class AssociationReview(BaseModel):
    model_config = ConfigDict(extra="forbid")
    study_uid: str = Field(min_length=3, max_length=64, pattern=UID.pattern + "$")
    expected_revision: int = Field(ge=0, strict=True)
    decision: Literal["confirm", "reject"]
    note: str = Field(min_length=1, max_length=1000)
    corrected_study_date: date | None = None


class AssociationFieldEvidence(BaseModel):
    field: str
    outcome: Literal["agreement", "conflict", "missing_study_metadata"]
    report: list[str]
    study: list[str]


class AssociationAssessment(BaseModel):
    status: Literal["unmatched", "conflicting", "exact", "possible"]
    evidence: list[AssociationFieldEvidence]


class AssociationProposal(AssociationAssessment):
    study_uid: str
    series_uids: list[str]


class AssociationReviewEvidence(BaseModel):
    original: AssociationAssessment
    assessed: AssociationAssessment
    source_candidate_ids: list[UUID]
    series_uids: list[str]
    request: AssociationReview


class AssociationDecision(BaseModel):
    patient_id: str
    document_id: UUID
    study_uid: str
    revision: int
    review_id: UUID
    reviewer_id: str
    decision: Literal["confirm", "reject"]
    reviewed_at: datetime
    note: str
    evidence: AssociationReviewEvidence


class AssociationPage(BaseModel):
    source_candidate_ids: list[UUID]
    proposals: list[AssociationProposal]
    status: Literal["proposals_available", "unmatched_report"]
    history: list[AssociationDecision]
    next_after: int | None


def _proposal(report, study, correction=None):
    evidence = []
    conflict = False
    for key in ("study_uid", "series_uid", "study_date", "modality", "body_part"):
        values = report.get(key, set())
        observed = {correction.isoformat()} if key == "study_date" and correction else study[key]
        if not values:
            continue
        if len(values) != 1 or observed and (values.isdisjoint(observed) or (
            len(observed) > 1 and key not in {"series_uid"}
        )):
            conflict = True
            outcome = "conflict"
        else:
            outcome = "agreement" if observed else "missing_study_metadata"
        evidence.append({"field": key, "outcome": outcome, "report": sorted(values),
                         "study": sorted(observed)})
    status = "unmatched"
    if conflict:
        status = "conflicting"
    elif any(item["outcome"] == "agreement" and item["field"] == "study_uid" for item in evidence):
        status = "exact"
    elif any(item["outcome"] == "agreement" for item in evidence):
        status = "possible"
    return {"status": status, "evidence": evidence}


class ScanReportAssociation:
    def __init__(self, repository):
        self.repository = repository

    @staticmethod
    def _report(tx, patient, doc):
        record = scoped_record(tx, patient, doc)
        require_active(record.document, datetime.now(timezone.utc))
        if record.kind != "radiology_report" or record.document.state not in {
            DocumentState.REVIEWED, DocumentState.REVIEW_REQUIRED,
        }:
            raise DocumentServiceError("document_not_ready")
        rows = tx.execute("""
            SELECT c.extraction_json, c.candidate_id
            FROM medtwin_document_candidates c
            JOIN medtwin_documents d USING (patient_id, document_id)
            WHERE c.patient_id=:patient AND c.document_id=:doc AND c.run_id=d.active_run
            ORDER BY c.candidate_id LIMIT 251
        """, patient=patient, doc=doc)
        report, source = {}, []
        for raw, candidate_id in rows:
            candidate = json.loads(raw)
            if "patient_identity_conflict" in candidate["flags"]:
                raise DocumentServiceError("patient_metadata_conflict")
            section = candidate["evidence"].get("section")
            value = candidate["proposed"].get("text")
            field = {
                "study id": "study_uid", "study identifier": "study_uid", "study instance uid": "study_uid",
                "series uid": "series_uid", "series instance uid": "series_uid",
                "modality": "modality", "body part": "body_part", "study date": "study_date",
            }.get(section)
            if field and value:
                value = value.strip().upper()
                if field in {"study_uid", "series_uid"} and (len(value) > 64 or not UID.fullmatch(value)):
                    continue
                report.setdefault(field, set()).add(value)
                source.append(str(candidate_id))
            effective = candidate["proposed"].get("effective")
            if effective and effective["precision"] == "day":
                report.setdefault("study_date", set()).add(effective["value"])
            if {"ambiguous_date", "conflicting_dates"} & set(candidate["flags"]):
                report.setdefault("study_date", set()).update({"ambiguous", "unresolved"})
        return report, source

    @staticmethod
    def _studies(tx, patient, study=None):
        rows = tx.execute("""
            SELECT study_uid, series_uid, category, technical FROM medtwin_medical_files
            WHERE patient_id=:patient AND study_uid IS NOT NULL
              AND (CAST(:study AS varchar) IS NULL OR study_uid=:study)
              AND expires_at > clock_timestamp() AND review_state='awaiting_review'
            ORDER BY study_uid, series_uid, file_id LIMIT 501
        """, patient=patient, study=study).all()
        if len(rows) > 500:
            raise DocumentServiceError("snapshot_limit_exceeded")
        studies = {}
        incompatible = {uid for uid, _, category, technical in rows
                        if dicom_category_error(category, technical.get("modality"))}
        for uid, series, category, technical in rows:
            if uid in incompatible:
                continue
            state = studies.setdefault(uid, {"study_uid": {uid}, "series_uid": set(),
                                           "study_date": set(), "modality": set(), "body_part": set(),
                                           "categories": set()})
            state["series_uid"].add(series)
            state["categories"].add(category)
            for key in ("study_date", "modality", "body_part"):
                if technical.get(key):
                    state[key].add(technical[key].upper())
        return studies

    def get(self, token, patient, doc, *, after=0):
        with self.repository.transaction() as tx:
            scoped_actor(tx, token, patient)
            report, source = self._report(tx, patient, doc)
            history = tx.execute("""
                SELECT * FROM medtwin_scan_report_reviews
                WHERE patient_id=:patient AND document_id=:doc AND revision>:after
                ORDER BY revision LIMIT 101
            """, patient=patient, doc=doc, after=after).mappings().all()
            proposals = [{"study_uid": uid, "series_uids": sorted(study["series_uid"]),
                          **_proposal(report, study)} for uid, study in self._studies(tx, patient).items()]
            return {"source_candidate_ids": source, "proposals": proposals,
                    "status": "proposals_available" if any(p["status"] != "unmatched" for p in proposals)
                    else "unmatched_report", "history": [dict(row) for row in history[:100]],
                    "next_after": history[99]["revision"] if len(history) > 100 else None}

    def review(self, token, patient, doc, key, payload):
        if not payload.note.strip():
            raise DocumentServiceError("invalid_input")
        with self.repository.transaction() as tx:
            actor = scoped_actor(tx, token, patient)
            # Serialize against Phase 12 metadata holds and ingestion for this patient.
            tx.lock_upload_scope(patient)
            report, source = self._report(tx, patient, doc)
            prior = tx.execute("""
                SELECT * FROM medtwin_scan_report_reviews WHERE patient_id=:patient AND review_id=:key
            """, patient=patient, key=key).mappings().one_or_none()
            submitted = payload.model_dump(mode="json")
            if prior:
                if (prior["document_id"] != doc or prior["reviewer_id"] != actor.actor_id
                        or prior["evidence"]["request"] != submitted):
                    raise DocumentServiceError("idempotency_conflict")
                return dict(prior)
            revision = tx.execute("""
                SELECT coalesce(max(revision),0) FROM medtwin_scan_report_reviews
                WHERE patient_id=:patient AND document_id=:doc
            """, patient=patient, doc=doc).scalar_one()
            if revision != payload.expected_revision:
                raise DocumentServiceError("stale_revision")
            study = self._studies(tx, patient, payload.study_uid).get(payload.study_uid)
            if study is None:
                raise DocumentServiceError("not_found")
            original = _proposal(report, study)
            proposal = _proposal(report, study, payload.corrected_study_date)
            if payload.decision == "confirm" and proposal["status"] in {"conflicting", "unmatched"}:
                raise DocumentServiceError("study_metadata_conflict")
            evidence = {"original": original, "assessed": proposal,
                        "source_candidate_ids": source, "series_uids": sorted(study["series_uid"]),
                        "request": submitted}
            row = tx.execute("""
                INSERT INTO medtwin_scan_report_reviews
                    (patient_id,document_id,study_uid,revision,review_id,reviewer_id,decision,note,evidence)
                VALUES (:patient,:doc,:study,:revision,:key,:actor,:decision,:note,CAST(:evidence AS jsonb))
                RETURNING *
            """, patient=patient, doc=doc, study=payload.study_uid, revision=revision+1,
                key=key, actor=actor.actor_id, decision=payload.decision, note=payload.note,
                evidence=json.dumps(evidence)).mappings().one()
            tx.audit(AuditRecord(patient, doc, actor.actor_id, "scan_association_review",
                                 datetime.now(timezone.utc)), 201)
            return dict(row)


def build_scan_association_router(service):
    router = APIRouter(route_class=DocumentRoute, dependencies=[Depends(workspace.authorize)])

    @router.get(ROUTE, response_model=AssociationPage)
    def association(request: Request, patient_id: str, document_id: UUID, after: int = Query(0, ge=0)):
        return service.get(request.cookies.get(workspace.COOKIE), patient_id, document_id, after=after)

    @router.post(ROUTE + "/reviews", status_code=201, response_model=AssociationDecision, openapi_extra={
        "parameters": [IDEMPOTENCY_PARAMETER],
        "requestBody": {"required": True, "content": {"application/json": {
            "schema": AssociationReview.model_json_schema(),
        }}},
    })
    async def review(request: Request, patient_id: str, document_id: UUID):
        if media_type(request) != "application/json":
            raise DocumentServiceError("unsupported_media_type")
        try:
            raw = bytearray()
            async for chunk in bounded_stream(request, 4096):
                raw.extend(chunk)
            payload = AssociationReview.model_validate_json(raw)
        except UploadTooLarge:
            raise DocumentServiceError("payload_too_large") from None
        except ValidationError:
            raise DocumentServiceError("invalid_input") from None
        result = await run_in_threadpool(service.review, request.cookies.get(workspace.COOKIE),
                                         patient_id, document_id, uuid_header(request), payload)
        request.state.audit_in_mutation = True
        return result

    return router
