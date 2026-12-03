"""Phase 7A transport contracts. Internal projections are intentionally unmounted."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from .clinical_evidence import ClinicalEvidenceSummary, EvidenceIssue
from .clinical_history_projection import HistoryPage
from .longitudinal_state import Measurement, MeasurementContext, Observation
from .medication_reconciliation import Discrepancy
from .treatment_option_comparison import ComparisonRequest, TreatmentOption, TreatmentOptionComparison


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, from_attributes=True)


class PageQuery(Contract):
    limit: Annotated[int, Field(strict=True, ge=1, le=100)] = 50
    cursor: Annotated[str, Field(min_length=1, max_length=160)] | None = None


class CandidateReference(Contract):
    document_id: UUID
    candidate_id: UUID


class EvidenceRequest(Contract):
    candidate_refs: Annotated[tuple[CandidateReference, ...], Field(max_length=100)] = ()


class ComparisonBody(ComparisonRequest):
    candidate_refs: Annotated[tuple[CandidateReference, ...], Field(max_length=100)] = ()


class SourceAnchor(Contract):
    page: Annotated[int, Field(ge=1)]
    anchor_id: UUID


class ObservationEvidence(Contract):
    event_id: UUID
    receipt_id: UUID
    code: str
    measurement: Measurement
    original: Measurement | None
    corrected: Measurement | None
    document_id: UUID
    candidate_id: UUID
    review_id: UUID
    reviewer_id: str
    run_id: UUID
    anchors: tuple[SourceAnchor, ...]
    published_at: datetime
    revision: Annotated[int, Field(ge=1)]
    corrects_event_id: UUID | None
    superseded_by: UUID | None
    correction_status: str
    quality_flags: tuple[str, ...]
    parser_version: str
    issues: tuple[str, ...]
    verification_status: Literal["clinician_verified"]

    @classmethod
    def from_observation(cls, row: Observation):
        # Validate field access against the transport allowlist. Never serialize the source object.
        return cls(**{name: (tuple(SourceAnchor(page=page, anchor_id=key) for page, key in row.anchors)
                            if name == "anchors" else getattr(row, name))
                      for name in cls.model_fields})


class ObservationPage(Contract):
    items: tuple[ObservationEvidence, ...]
    next_cursor: str | None


def project_observation_page(page: HistoryPage) -> ObservationPage:
    return ObservationPage(items=tuple(ObservationEvidence(
        event_id=row["event_id"], receipt_id=row["receipt_id"], code=row["code"],
        measurement=row["finding"], original=row["original"],
        corrected=row["corrected"], document_id=row["document_id"], candidate_id=row["candidate_id"],
        review_id=row["review_id"], reviewer_id=row["reviewer_id"], run_id=row["run_id"],
        anchors=tuple(SourceAnchor.model_validate(anchor) for anchor in row["source_anchors"]),
        published_at=row["published_at"], revision=row["event_revision"], corrects_event_id=row["corrects_event_id"],
        superseded_by=row["superseded_by"], correction_status=row["correction_status"],
        quality_flags=row["quality_flags"], parser_version=row["parser_version"], issues=(),
        verification_status=row["verification_status"],
    ) for row in page.items), next_cursor=page.next_cursor)


class LongitudinalEvidence(Contract):
    patient_id: str
    clinical_snapshot_id: str
    eligible_event_ids: tuple[UUID, ...]
    latest_event_ids: tuple[UUID, ...]
    observations: tuple[ObservationEvidence, ...]


class TrendEvidence(Contract):
    code: str
    unit: str
    context: MeasurementContext
    event_ids: tuple[UUID, ...]
    count: int
    trend_eligible: bool
    absolute_change: float | None
    percentage_change: float | None
    minimum: float | None
    maximum: float | None
    elapsed_seconds: float | None
    limitations: tuple[str, ...]


class MedicationReference(Contract):
    evidence_id: str
    ingredient_id: str | None
    kind: str
    status: str
    verification: str
    superseded_by: str | None
    course_id: str | None
    source: str
    missing: tuple[str, ...]


class ReconciliationContract(Contract):
    snapshot_id: str
    as_of: datetime
    records: tuple[MedicationReference, ...]
    discrepancies: tuple[Discrepancy, ...]


class RuleSummary(Contract):
    finding_id: str
    rule_id: str
    severity: str | None
    supporting_evidence_ids: tuple[str, ...]
    clinician_review_required: bool


class CheckSummary(Contract):
    category: str
    status: str
    source_ids: tuple[str, ...]
    limitations: tuple[str, ...]
    findings: tuple[RuleSummary, ...]


class SafetyContract(Contract):
    catalog_version: str
    checks: tuple[CheckSummary, ...]
    missing_context: tuple[str, ...]
    limitation: str


class ReadinessEvidence(Contract):
    model_id: str
    version: str
    status: str
    evidence_status: str
    blocking_reasons: tuple[str, ...]


class ModelFeatureReadiness(ReadinessEvidence):
    available_features: tuple[str, ...]
    missing_features: tuple[str, ...]
    incompatible_features: tuple[str, ...]
    unsupported_features: tuple[str, ...]


class EvidenceSummaryContract(Contract):
    patient_id: str
    source_snapshot_id: str
    generated_at: datetime
    longitudinal: LongitudinalEvidence
    trends: tuple[TrendEvidence, ...]
    medications: ReconciliationContract
    medication_safety: SafetyContract
    model_readiness: tuple[ModelFeatureReadiness, ...]
    missing_information: tuple[EvidenceIssue, ...]
    conflicting_evidence: tuple[EvidenceIssue, ...]
    unsupported_evidence: tuple[EvidenceIssue, ...]
    limitations: tuple[str, ...]


class ObservationReference(Contract):
    observation: ObservationEvidence
    directly_selected: bool
    eligible_for_current_use: bool
    context_gaps: tuple[str, ...]


class ComparisonOptionContract(Contract):
    clinician_supplied: TreatmentOption
    catalog_ingredient_id: str | None
    observations: tuple[ObservationReference, ...]
    medications: tuple[MedicationReference, ...]
    existing_documented_course_checks: tuple[CheckSummary, ...]
    missing_information: tuple[EvidenceIssue, ...]
    conflicting_information: tuple[EvidenceIssue, ...]
    unsupported_evidence: tuple[EvidenceIssue, ...]
    unsupported_claims: tuple[str, ...]
    checks_not_performed: tuple[str, ...]
    source_references: tuple[str, ...]
    limitations: tuple[str, ...]


class ComparisonContract(Contract):
    patient_id: str
    source_snapshot_id: str
    clinical_snapshot_id: str
    comparison_id: str
    captured_at: datetime
    options: tuple[ComparisonOptionContract, ...]
    model_readiness: tuple[ReadinessEvidence, ...]
    limitations: tuple[str, ...]


def _medication(record):
    row = record.evidence
    return MedicationReference(evidence_id=row.evidence_id, ingredient_id=row.ingredient_id, kind=row.kind,
                               status=record.status, verification=row.verification, superseded_by=record.superseded_by,
                               course_id=row.course_id, source=row.provenance.source, missing=record.missing)


def project_evidence_summary(summary: ClinicalEvidenceSummary) -> EvidenceSummaryContract:
    return EvidenceSummaryContract(
        patient_id=summary.patient_id, source_snapshot_id=summary.source_snapshot_id, generated_at=summary.generated_at,
        longitudinal=LongitudinalEvidence(
            patient_id=summary.patient_id, clinical_snapshot_id=summary.clinical_snapshot_id,
            eligible_event_ids=tuple(row.event_id for row in summary.eligible_observations),
            latest_event_ids=tuple(row.event_id for _, row in summary.latest_observations),
            observations=tuple(ObservationEvidence.from_observation(row) for row in summary.measurement_timeline),
        ),
        trends=tuple(TrendEvidence(event_ids=tuple(row.event_id for row in series.observations),
                                   **{key: getattr(series, key) for key in TrendEvidence.model_fields if key != "event_ids"})
                     for series in summary.descriptive_trends.series),
        medications=ReconciliationContract(
            snapshot_id=summary.medication_snapshot_id, as_of=summary.medication_reconciliation.as_of,
            records=tuple(_medication(record) for record in summary.medication_reconciliation.timeline),
            discrepancies=summary.medication_reconciliation.discrepancies,
        ),
        medication_safety=SafetyContract(
            catalog_version=summary.medication_safety.catalog_version,
            checks=tuple(CheckSummary.model_validate(check) for check in summary.medication_safety.checks),
            missing_context=summary.medication_safety.missing_context, limitation=summary.medication_safety.limitation,
        ),
        model_readiness=tuple(ModelFeatureReadiness(
            model_id=model.contract.model_id, version=model.contract.version,
            status=model.status, evidence_status=model.contract.evidence_status, blocking_reasons=model.blocking_reasons,
            available_features=model.available_features, missing_features=model.missing_features,
            incompatible_features=model.incompatible_features, unsupported_features=model.unsupported_features,
        )
                              for model in summary.model_readiness),
        missing_information=summary.missing_information, conflicting_evidence=summary.conflicting_evidence,
        unsupported_evidence=summary.unsupported_evidence, limitations=summary.limitations,
    )


def project_comparison(comparison: TreatmentOptionComparison) -> ComparisonContract:
    return ComparisonContract(
        patient_id=comparison.patient_id, source_snapshot_id=comparison.source_snapshot_id,
        clinical_snapshot_id=comparison.clinical_snapshot_id, comparison_id=comparison.comparison_id,
        captured_at=comparison.captured_at,
        options=tuple(ComparisonOptionContract(
            clinician_supplied=row.clinician_supplied, catalog_ingredient_id=row.catalog_ingredient_id,
            observations=tuple(ObservationReference(
                observation=ObservationEvidence.from_observation(item.observation), directly_selected=item.directly_selected,
                eligible_for_current_use=item.eligible_for_current_use, context_gaps=item.context_gaps,
            ) for item in row.observations),
            medications=tuple(_medication(record) for record in row.documented_medication_evidence),
            existing_documented_course_checks=tuple(CheckSummary.model_validate(item) for item in row.existing_course_safety),
            missing_information=row.missing_information, conflicting_information=row.conflicting_information,
            unsupported_evidence=row.unsupported_evidence, unsupported_claims=row.unsupported_claims,
            checks_not_performed=row.checks_not_performed, source_references=row.source_references, limitations=row.limitations,
        ) for row in comparison.options),
        model_readiness=tuple(ReadinessEvidence.model_validate(item) for item in comparison.model_readiness),
        limitations=comparison.limitations,
    )


def offline_schemas():
    """Offline schema export. This does not create, mount or document any live route."""
    return {schema.__name__: schema.model_json_schema() for schema in (
        PageQuery, EvidenceRequest, ComparisonBody, ObservationPage, LongitudinalEvidence, TrendEvidence,
        ReconciliationContract, SafetyContract, ModelFeatureReadiness, EvidenceSummaryContract, ComparisonContract,
    )}
