"""Patient-scoped, read-only views for the isolated clinician integration app."""
import json
from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, TypeAdapter

from ai.digital_twin.models import DigitalTwinTimeline

from . import workspace
from .clinical_evidence import EvidenceIssue, MedicationSafetyEvidence, _CapturedEvidence, _summarize
from .clinical_history_projection import PostgresClinicalHistoryProjection
from .clinical_publication_postgres import PostgresPublicationSnapshot
from .document_integration import AuditRecord, scoped_actor
from .document_lifecycle import DocumentServiceError
from .disease_risk_readiness import ModelReadiness
from .document_routes import AnchorOutput, ClinicalTermOutput, DocumentRoute
from .longitudinal_state import Observation
from .longitudinal_trends import TrendSummary, summarize_trends
from .manual_clinical_entry import ManualEntryOutput, manual_entries
from .medication_evidence import PostgresMedicationEvidenceReader
from .medication_reconciliation import ReconciliationView
from .postgres_store import lock_workspace_scope
from .scan_report_association import AssociationDecision, ScanReportAssociation


PREFIX = "/v2/patients/{patient_id}"
_TWIN = TypeAdapter(DigitalTwinTimeline)
_LIMIT = 500


class PatientIdentity(BaseModel):
    patient_id: str
    display_name: str | None


class ImagingStudyEvidence(BaseModel):
    study_uid: str
    series_uid: list[str]
    study_date: list[str]
    modality: list[str]
    body_part: list[str]
    categories: list[str]
    association_status: Literal["clinician_confirmed_metadata", "unmatched"]


class AssociationHistory(AssociationDecision):
    current: bool
    source_available: bool


class RadiologyStatement(BaseModel):
    document_id: UUID
    candidate_id: UUID
    review_id: UUID
    reviewer_id: str
    reviewed_at: datetime
    finding: ClinicalTermOutput
    section: str | None
    anchors: list[AnchorOutput]


class LongitudinalEvidenceOutput(BaseModel):
    patient: PatientIdentity
    captured_at: datetime
    manual_history: list[ManualEntryOutput]
    current_manual_event_ids: list[UUID]
    committed_laboratory_history: tuple[Observation, ...]
    current_laboratory_event_ids: list[str]
    trends: TrendSummary
    imaging_studies: list[ImagingStudyEvidence]
    scan_association_history: list[AssociationHistory]


class ClinicianReportOutput(LongitudinalEvidenceOutput):
    medication_reconciliation: ReconciliationView
    medication_safety: MedicationSafetyEvidence
    research_model_readiness: tuple[ModelReadiness, ...]
    missing_information: tuple[EvidenceIssue, ...]
    conflicting_evidence: tuple[EvidenceIssue, ...]
    unsupported_evidence: tuple[EvidenceIssue, ...]
    reviewed_radiology_statements: list[RadiologyStatement]
    limitations: tuple[str, ...]


class PatientEvidenceView:
    def __init__(self, repository, *, audit_repository=None):
        self.repository = repository
        self.audit_repository = audit_repository
        self.history = PostgresClinicalHistoryProjection(repository)

    def read(self, token, patient_id, *, report=False):
        with self.repository.transaction() as tx:
            tx.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
            lock_workspace_scope(tx.connection, False, patient_id)
            actor = scoped_actor(tx, token, patient_id)
            stamp = tx.execute("SELECT clock_timestamp()").scalar_one()
            state = self.history._state_from_snapshot(PostgresPublicationSnapshot(tx.connection, tx.cursor_key),
                                                      patient_id, page_size=100)
            raw = tx.execute("SELECT twin FROM medtwin_patients WHERE patient_id=:patient",
                             patient=patient_id).scalar_one()
            twin = _TWIN.validate_python(raw) if raw is not None else None
            if twin is not None and twin.patient.patient_id != patient_id:
                raise DocumentServiceError("not_found")
            manual = manual_entries(twin) if twin else []
            if len(manual) > _LIMIT:
                raise DocumentServiceError("snapshot_limit_exceeded")
            manual.sort(key=lambda row: (row.occurred_at, str(row.event_id)))
            studies = ScanReportAssociation._studies(tx, patient_id)
            decisions = self._associations(tx, patient_id)
            confirmed = {
                row["study_uid"] for row in decisions if row["current"]
                and row["decision"] == "confirm" and row["source_available"]
                and row["study_uid"] in studies
                and set(row["evidence"]["series_uids"]) <= studies[row["study_uid"]]["series_uid"]
            }
            result = {
                "patient": {"patient_id": patient_id, "display_name": twin.patient.display_name if twin else None},
                "captured_at": stamp,
                "manual_history": manual,
                "current_manual_event_ids": [row.event_id for row in manual if row.superseded_by is None],
                "committed_laboratory_history": state.timeline,
                "current_laboratory_event_ids": [row.event_id for row in state.active],
                "trends": summarize_trends(patient_id, state),
                "imaging_studies": [{**{key: sorted(value) for key, value in study.items() if key != "study_uid"},
                                     "study_uid": uid, "association_status": (
                                        "clinician_confirmed_metadata" if uid in confirmed else "unmatched"
                                     )} for uid, study in studies.items()],
                "scan_association_history": decisions,
            }
            if report:
                medications = PostgresMedicationEvidenceReader._evidence_from_snapshot(
                    tx, patient_id, self._medication_refs(tx, patient_id),
                )
                evidence = _summarize(_CapturedEvidence(patient_id, stamp, state, medications))
                result.update({
                    "medication_reconciliation": evidence.medication_reconciliation,
                    "medication_safety": evidence.medication_safety,
                    "research_model_readiness": evidence.model_readiness,
                    "missing_information": evidence.missing_information,
                    "conflicting_evidence": evidence.conflicting_evidence,
                    "unsupported_evidence": evidence.unsupported_evidence,
                    "reviewed_radiology_statements": self._radiology(tx, patient_id),
                    "limitations": (*evidence.limitations, "metadata_association_only",
                                    "urgent_clinical_assessment_must_not_wait_for_research_output"),
                })
            scoped_actor(tx, token, patient_id)
            entry = AuditRecord(patient_id, None, actor.actor_id,
                                "unified_clinician_report_read" if report else "longitudinal_evidence_read", stamp)
            if self.audit_repository is None:
                tx.audit(entry, 200)
            else:
                with self.audit_repository.transaction() as audit_tx:
                    scoped_actor(audit_tx, token, patient_id)
                    audit_tx.audit(entry, 200)
            return result

    @staticmethod
    def _associations(tx, patient):
        rows = tx.execute("""
            SELECT r.*,
                   (r.revision=max(r.revision) OVER (PARTITION BY r.document_id)) AS current,
                   ((d.expires_at IS NULL OR d.expires_at > clock_timestamp()) AND d.state IN ('reviewed','review_required')
                    AND coalesce(f.review_state, 'awaiting_review')='awaiting_review') AS source_available
            FROM medtwin_scan_report_reviews r
            JOIN medtwin_documents d USING (patient_id, document_id)
            LEFT JOIN medtwin_medical_files f ON f.patient_id=d.patient_id AND f.file_id=d.attachment_id
            WHERE r.patient_id=:patient
            ORDER BY r.reviewed_at,r.document_id,r.revision LIMIT 501
        """, patient=patient).mappings().all()
        if len(rows) > _LIMIT:
            raise DocumentServiceError("snapshot_limit_exceeded")
        return [dict(row) for row in rows]

    @staticmethod
    def _medication_refs(tx, patient):
        rows = tx.execute("""
            SELECT c.document_id,c.candidate_id
            FROM medtwin_document_candidates c JOIN medtwin_documents d USING (patient_id,document_id)
            LEFT JOIN medtwin_medical_files f ON f.patient_id=d.patient_id AND f.file_id=d.attachment_id
            WHERE c.patient_id=:patient AND c.run_id=d.active_run AND c.terminal
              AND c.extraction_json::jsonb->'proposed'->>'kind'='medication'
              AND d.state IN ('reviewed','review_required')
              AND (d.expires_at IS NULL OR d.expires_at > clock_timestamp())
              AND coalesce(f.review_state,'awaiting_review')='awaiting_review'
            ORDER BY c.document_id,c.candidate_id LIMIT 101
        """, patient=patient).all()
        if len(rows) > 100:
            raise DocumentServiceError("snapshot_limit_exceeded")
        return tuple(tuple(row) for row in rows)

    @staticmethod
    def _radiology(tx, patient):
        rows = tx.execute("""
            SELECT c.candidate_id,c.document_id,c.extraction_json,r.payload
            FROM medtwin_document_candidates c JOIN medtwin_documents d USING (patient_id,document_id)
            JOIN medtwin_document_reviews r ON (r.patient_id,r.document_id,r.review_id)=
                (c.patient_id,c.document_id,c.latest_review_id)
            LEFT JOIN medtwin_medical_files f ON f.patient_id=d.patient_id AND f.file_id=d.attachment_id
            WHERE c.patient_id=:patient AND d.kind='radiology_report' AND c.terminal AND c.run_id=d.active_run
              AND d.state IN ('reviewed','review_required')
              AND (d.expires_at IS NULL OR d.expires_at > clock_timestamp())
              AND coalesce(f.review_state,'awaiting_review')='awaiting_review'
            ORDER BY c.document_id,c.candidate_id LIMIT 501
        """, patient=patient).all()
        if len(rows) > _LIMIT:
            raise DocumentServiceError("snapshot_limit_exceeded")
        result = []
        for candidate_id, document_id, extraction, review in rows:
            if review["decision"] in {"accept", "correct_and_accept"}:
                source = json.loads(extraction)
                finding = json.loads(review["corrected_json"]) if review["corrected_json"] else source["proposed"]
                if finding["kind"] == "clinical_term":
                    result.append({"document_id": document_id, "candidate_id": candidate_id,
                                   "review_id": review["review_id"], "reviewer_id": review["reviewer_id"],
                                   "reviewed_at": review["reviewed_at"], "finding": finding,
                                   "section": source["evidence"].get("section"), "anchors": source["anchors"]})
        return result


def build_patient_evidence_router(service):
    router = APIRouter(route_class=DocumentRoute, dependencies=[Depends(workspace.authorize)])

    @router.get(PREFIX + "/longitudinal-evidence", response_model=LongitudinalEvidenceOutput)
    def longitudinal(request: Request, patient_id: str):
        result = service.read(request.cookies.get(workspace.COOKIE), patient_id)
        request.state.audit_in_mutation = True
        return result

    @router.get(PREFIX + "/clinician-report", response_model=ClinicianReportOutput)
    def clinician_report(request: Request, patient_id: str):
        result = service.read(request.cookies.get(workspace.COOKIE), patient_id, report=True)
        request.state.audit_in_mutation = True
        return result

    return router
