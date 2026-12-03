"""Internal comparison of explicitly supplied options against one authorized evidence snapshot."""

from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, ValidationError, model_validator

from ai.drugs.drug_database import COMBINATION_PRODUCTS, DRUG_DATABASE
from ai.medication.medication_module import _catalog_key, _find_drug

from .clinical_evidence import (
    ClinicalEvidenceSummary, EvidenceIssue, PostgresClinicalEvidenceReader, RuleEvidence,
)
from .disease_risk_readiness import ReadinessStatus
from .document_lifecycle import DocumentServiceError
from .document_review import fingerprint
from .longitudinal_state import Observation
from .medication_reconciliation import MedicationRecord, MedicationStatus
from .reconciled_medication_safety import AllergyEvidence, ConditionEvidence, RenalEvidence


def _text(value: str) -> str:
    if value != value.strip() or not value.isprintable():
        raise ValueError("invalid_option_text")
    return value


def _event_id(value: str) -> str:
    if str(UUID(value)) != value:
        raise ValueError("invalid_observation_reference")
    return value


def _medication_name(value: str) -> str:
    # A field describes one product. Recognized combinations are retained as
    # unsupported; delimiter-separated input cannot act as a drug list.
    if value.casefold() not in COMBINATION_PRODUCTS and any(char in value for char in ",;+|/"):
        raise ValueError("ambiguous_medication_name")
    return value


Identifier = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")]
Label = Annotated[str, Field(min_length=1, max_length=160), AfterValidator(_text)]
Note = Annotated[str, Field(min_length=1, max_length=1000), AfterValidator(_text)]
MedicationName = Annotated[Label, AfterValidator(_medication_name)]
ObservationID = Annotated[str, Field(min_length=36, max_length=36), AfterValidator(_event_id)]


class _InternalInput(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")


class ProposedMedication(_InternalInput):
    name: MedicationName
    strength: Label | None = None
    dose: Label | None = None
    route: Label | None = None
    frequency: Label | None = None
    duration: Label | None = None
    formulation: Label | None = None


class TreatmentOption(_InternalInput):
    option_id: Identifier
    display_name: Label
    kind: Literal["medication", "other"]
    medication: ProposedMedication | None = None
    treatment_details: Note | None = None
    rationale: Note | None = None
    supplied_references: Annotated[tuple[Label, ...], Field(max_length=12)] = ()
    observation_ids: Annotated[tuple[ObservationID, ...], Field(max_length=12)] = ()

    @model_validator(mode="after")
    def validate_detail_kind(self):
        if (self.kind == "medication") != (self.medication is not None):
            raise ValueError("invalid_option_detail_kind")
        if len(set(self.observation_ids)) != len(self.observation_ids):
            raise ValueError("duplicate_observation_reference")
        return self


class ComparisonRequest(_InternalInput):
    options: Annotated[tuple[TreatmentOption, ...], Field(min_length=2, max_length=10)]

    @model_validator(mode="after")
    def distinct_options(self):
        if len({option.option_id for option in self.options}) != len(self.options):
            raise ValueError("duplicate_option_identifier")
        return self


@dataclass(frozen=True)
class ReferencedObservation:
    observation: Observation
    directly_selected: bool
    eligible_for_current_use: bool
    context_gaps: tuple[str, ...]


@dataclass(frozen=True)
class ExistingCourseSafety:
    """Phase 4B checks over their original documented exposures only."""

    category: str
    status: str
    source_ids: tuple[str, ...]
    limitations: tuple[str, ...]
    findings: tuple[RuleEvidence, ...]
    supporting_medications: tuple[MedicationRecord, ...]
    supporting_measurements: tuple[AllergyEvidence | ConditionEvidence | RenalEvidence, ...]
    evidence_scope: str = "existing_documented_courses_only"


@dataclass(frozen=True)
class OptionEvidence:
    clinician_supplied: TreatmentOption
    catalog_ingredient_id: str | None
    observations: tuple[ReferencedObservation, ...]
    documented_medication_evidence: tuple[MedicationRecord, ...]
    existing_course_safety: tuple[ExistingCourseSafety, ...]
    missing_information: tuple[EvidenceIssue, ...]
    conflicting_information: tuple[EvidenceIssue, ...]
    unsupported_evidence: tuple[EvidenceIssue, ...]
    unsupported_claims: tuple[str, ...]
    checks_not_performed: tuple[str, ...]
    source_references: tuple[str, ...]
    limitations: tuple[str, ...] = (
        "clinician_supplied_content_is_unverified",
        "no_finding_does_not_establish_safety",
    )


@dataclass(frozen=True)
class ModelReadinessEvidence:
    model_id: str
    version: str
    status: ReadinessStatus
    evidence_status: str
    blocking_reasons: tuple[str, ...]


@dataclass(frozen=True)
class TreatmentOptionComparison:
    patient_id: str
    source_snapshot_id: str
    clinical_snapshot_id: str
    comparison_id: str
    captured_at: datetime
    options: tuple[OptionEvidence, ...]
    model_readiness: tuple[ModelReadinessEvidence, ...]
    limitations: tuple[str, ...] = (
        "clinician_display_order_only",
        "option_efficacy_and_comparative_effectiveness_not_established",
        "model_readiness_is_not_treatment_evidence",
        "no_hypothetical_medication_safety_assessment",
    )


def _catalog_ingredient(name: str) -> tuple[str | None, str | None]:
    normalized = name.strip().casefold()
    if normalized in COMBINATION_PRODUCTS:
        return None, "combination_product_comparison_unsupported"
    identity = _find_drug(name)
    if identity is None:
        return None, "exact_catalog_identity_unavailable"
    # The established exact lookup returns its first match. Ambiguous aliases
    # cannot identify an exposure for this comparison.
    matches = {key for key, drug in DRUG_DATABASE.items() if normalized in
               {key.casefold(), drug.generic_name.casefold(), *(brand.casefold() for brand in drug.brand_names)}}
    if len(matches) != 1:
        return None, "ambiguous_catalog_identity"
    return _catalog_key(identity), None


def _scope(patient_id: str, summary: ClinicalEvidenceSummary):
    med = summary.medication_reconciliation
    trend = summary.descriptive_trends
    if (not patient_id or patient_id != summary.patient_id or not summary.source_snapshot_id
            or not summary.clinical_snapshot_id or summary.medication_snapshot_id != med.snapshot_id
            or med.patient_id != patient_id or trend.patient_id != patient_id
            or trend.source_snapshot_id != summary.clinical_snapshot_id
            or any(row.evidence.patient_id != patient_id for row in med.timeline)
            or any(fact.source.patient_id != patient_id for fact in summary.medication_safety.supporting_facts)
            or any(model.patient_id != patient_id or model.snapshot_id != summary.clinical_snapshot_id
                   for model in summary.model_readiness)):
        raise DocumentServiceError("clinical_evidence_unavailable")


def _selected_observations(option, summary, observations):
    requested = set(option.observation_ids)
    selected = requested & observations.keys()
    pending = list(selected)
    while pending:
        row = observations[pending.pop()]
        for identity in (row.corrects_event_id, row.superseded_by):
            linked = observations.get(identity)
            if (linked is not None and linked.event_id not in selected and linked.code == row.code
                    and ((row.corrects_event_id == linked.event_id and linked.superseded_by == row.event_id)
                         or (row.superseded_by == linked.event_id and linked.corrects_event_id == row.event_id))):
                selected.add(linked.event_id)
                pending.append(linked.event_id)
    eligible = {row.event_id for _, row in summary.latest_observations}
    return tuple(
        ReferencedObservation(row, row.event_id in requested, row.event_id in eligible,
                              tuple(f"missing_{field}" for field, value in zip(
                                  ("specimen", "collection_timing", "measurement_method"),
                                  row.measurement.context.components(),
                              ) if value is None))
        for row in summary.measurement_timeline if row.event_id in selected
    )


def _existing_checks(ingredient, matches, summary, medications, facts):
    eligible = {item.evidence_id for item in summary.medication_safety.exposures
                if item.eligibility == "eligible" and item.ingredient == ingredient}
    courses = {record.evidence.evidence_id for record in matches if record.status is MedicationStatus.ACTIVE
               and record.superseded_by is None and record.evidence.verification == "clinician_verified"
               and record.evidence.course_id} & eligible
    result = []
    for check in summary.medication_safety.checks:
        if ingredient not in check.ingredients or courses.isdisjoint(check.source_ids):
            continue
        ids = set(check.source_ids)
        if not ids <= medications.keys() | facts.keys() or any(
            not set(finding.supporting_evidence_ids) <= ids for finding in check.findings
        ):
            raise DocumentServiceError("clinical_evidence_unavailable")
        # Allergy and condition checks can cite every supplied fact and
        # interaction checks can cite a partner even without a finding.
        # Carry those identities only when the result actually cites them.
        related = courses & ids
        related.update(key for finding in check.findings for key in finding.supporting_evidence_ids)
        if check.category == "renal_context":
            related.update(ids & facts.keys())
        evidence = ExistingCourseSafety(
            check.category, check.status, tuple(sorted(related)), check.limitations, check.findings,
            tuple(medications[key] for key in sorted(related & medications.keys())),
            tuple(facts[key] for key in sorted(related & facts.keys())),
        )
        if evidence not in result:
            result.append(evidence)
    return tuple(result)


def _option_evidence(option, summary, observations, medications, facts):
    measured = _selected_observations(option, summary, observations)
    unavailable = tuple(sorted(set(option.observation_ids) - observations.keys()))
    missing = [EvidenceIssue("measurement", "observation_reference_unavailable", (), unavailable)] if unavailable else []
    for item in measured:
        if item.context_gaps:
            missing.append(EvidenceIssue("measurement", item.observation.code, item.context_gaps,
                                         (item.observation.event_id,)))
    unsupported = ["treatment_to_clinical_evidence_mapping_unavailable", "comparative_effectiveness_unavailable"]
    if option.rationale or option.supplied_references:
        unsupported.append("clinician_rationale_and_supplied_references_not_adjudicated")
    checks_not_performed = ["treatment_effectiveness_assessment"]
    ingredient, records, checks = None, (), ()
    if option.medication is not None:
        medication = option.medication
        ingredient, cause = _catalog_ingredient(medication.name)
        checks_not_performed.append("proposed_medication_safety_assessment")
        missing_details = tuple(field for field in ("strength", "dose", "route", "frequency", "duration", "formulation")
                                if getattr(medication, field) is None)
        if missing_details:
            missing.append(EvidenceIssue("option", "medication_details_not_supplied", missing_details))
        missing.extend(EvidenceIssue("medication_safety", "missing_context", (item,))
                       for item in summary.medication_safety.missing_context)
        if cause is not None:
            unsupported.append(cause)
        else:
            records = tuple(record for record in medications.values()
                            if record.evidence.ingredient_id == ingredient
                            and _catalog_ingredient(record.evidence.medication_name)[0] == ingredient)
            if not records:
                missing.append(EvidenceIssue("medication", "matching_documented_evidence_unavailable", ()))
            checks = _existing_checks(ingredient, records, summary, medications, facts)
            if not checks:
                checks_not_performed.append("no_existing_eligible_course_checks_to_reference")
    elif option.treatment_details is None:
        missing.append(EvidenceIssue("option", "treatment_details_not_supplied", ()))

    measurement_ids = {item.observation.event_id for item in measured}
    measurement_codes = {item.observation.code for item in measured}
    medication_ids = {item.evidence.evidence_id for item in records}
    source_ids = measurement_ids | medication_ids | {key for context in checks for key in context.source_ids}
    missing.extend(issue for issue in summary.missing_information if
                   (issue.domain == "measurement" and measurement_ids.intersection(issue.source_ids))
                   or (issue.domain == "medication" and medication_ids.intersection(issue.source_ids)))
    conflict = tuple(issue for issue in summary.conflicting_evidence if
                     (issue.domain == "measurement" and issue.code in measurement_codes)
                     or (issue.domain in {"medication", "medication_safety"} and source_ids.intersection(issue.source_ids)))
    unavailable_evidence = tuple(issue for issue in summary.unsupported_evidence
                                 if issue.domain in {"measurement", "medication", "medication_safety"}
                                 and source_ids.intersection(issue.source_ids))
    return OptionEvidence(option, ingredient, measured, records, checks, tuple(missing), conflict,
                          unavailable_evidence, tuple(unsupported), tuple(checks_not_performed),
                          tuple(sorted(source_ids)))


def _compare(patient_id: str, request: ComparisonRequest,
             summary: ClinicalEvidenceSummary) -> TreatmentOptionComparison:
    """Pure assembly over a trusted summary. Public callers use the authorized service."""
    _scope(patient_id, summary)
    observations = {row.event_id: row for row in summary.measurement_timeline}
    medications = {row.evidence.evidence_id: row for row in summary.medication_reconciliation.timeline}
    facts = {row.source.evidence_id: row for row in summary.medication_safety.supporting_facts}
    options = tuple(_option_evidence(option, summary, observations, medications, facts) for option in request.options)
    readiness = tuple(ModelReadinessEvidence(model.contract.model_id, model.contract.version, model.status,
                                            model.contract.evidence_status, model.blocking_reasons)
                      for model in summary.model_readiness)
    identity = fingerprint({"version": 1, "patient": patient_id, "snapshot": summary.source_snapshot_id,
                            "request": request.model_dump(mode="json")})
    return TreatmentOptionComparison(patient_id, summary.source_snapshot_id, summary.clinical_snapshot_id, identity,
                                     summary.generated_at, options, readiness)


class PostgresTreatmentOptionComparer:
    """Internal service over the existing clinician-authorized Phase 6A reader."""

    def __init__(self, evidence: PostgresClinicalEvidenceReader):
        self.evidence = evidence

    def compare(self, session_token: str, patient_id: str, request: ComparisonRequest, *,
                candidate_refs: tuple[tuple[UUID, UUID], ...] = ()) -> TreatmentOptionComparison:
        try:
            validated = ComparisonRequest.model_validate(request)
        except ValidationError:
            raise DocumentServiceError("invalid_comparison_options") from None
        summary = self.evidence.load(session_token, patient_id, candidate_refs=candidate_refs)
        return _compare(patient_id, validated, summary)
