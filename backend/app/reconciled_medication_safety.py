"""Explicitly invoked, non-prescriptive checks over trusted reconciliation evidence."""

from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from itertools import combinations

from ai.digital_twin.medical_history import normalized_unit
from ai.drugs.drug_database import COMBINATION_PRODUCTS, DRUG_CATALOG_VERSION, DRUG_DATABASE
from ai.medication.medication_module import (
    _contraindications_for_context, _find_drug, _interaction_findings, recorded_allergy_matches,
)

from .document_review import clinical_time, fingerprint
from .longitudinal_state import ClinicalDate
from .medication_reconciliation import (
    EvidenceKind, MedicationStatus, ReconciliationError, ReconciliationView, prepare_medication_safety,
)

_UNKNOWN = {"unknown", "not_recorded", "n/a", "none", "unspecified", "missing"}
_LIMITATION = "Limited catalog and verified evidence. Absence of a finding does not establish medication safety."


@dataclass(frozen=True)
class FactSource:
    patient_id: str
    evidence_id: str
    recorded_at: ClinicalDate | None
    verification: str


@dataclass(frozen=True)
class AllergyEvidence:
    source: FactSource
    substance: str


@dataclass(frozen=True)
class ConditionEvidence:
    source: FactSource
    condition: str


@dataclass(frozen=True)
class RenalEvidence:
    source: FactSource
    code: str
    value: float | None
    unit: str | None
    effective: ClinicalDate | None
    specimen: str | None


@dataclass(frozen=True)
class SafetyContext:
    """Trusted facts bound to the exact reconciliation snapshot. No HTTP schema."""

    patient_id: str
    snapshot_id: str
    allergies: tuple[AllergyEvidence, ...] = ()
    conditions: tuple[ConditionEvidence, ...] = ()
    renal: tuple[RenalEvidence, ...] = ()


@dataclass(frozen=True)
class ExposureDecision:
    evidence_id: str
    source_kind: str
    medication_status: str
    ingredient: str | None
    eligibility: str
    reasons: tuple[str, ...] = ()


@dataclass(frozen=True)
class SafetyFinding:
    finding_id: str
    patient_id: str
    category: str
    ingredients: tuple[str, ...]
    evidence_ids: tuple[str, ...]
    rule_id: str
    severity: str | None
    explanation: str
    clinician_review_required: bool = True
    limitation: str = _LIMITATION


@dataclass(frozen=True)
class CheckResult:
    category: str
    ingredients: tuple[str, ...]
    evidence_ids: tuple[str, ...]
    status: str
    limitations: tuple[str, ...] = ()
    findings: tuple[SafetyFinding, ...] = ()


@dataclass(frozen=True)
class ReconciledSafetyReport:
    patient_id: str
    snapshot_id: str
    catalog_version: str
    exposures: tuple[ExposureDecision, ...]
    checks: tuple[CheckResult, ...]
    limitation: str = _LIMITATION


def _documented(value):
    return isinstance(value, str) and bool(value.strip()) and value.strip().casefold() not in _UNKNOWN


def _instant(value):
    try:
        if value is not None and value.precision == "instant":
            return clinical_time(asdict(value))
    except (TypeError, ValueError, AttributeError):
        pass
    return None


def _current_verified(source, at):
    recorded = _instant(source.recorded_at)
    return (source.verification == "clinician_verified" and _documented(source.evidence_id)
            and recorded is not None and recorded <= at)


def _exposures(view):
    eligible = {reference for _, reference in prepare_medication_safety(view).confirmed}
    blocked = {identity for issue in view.discrepancies
               if issue.code not in {"duplicate_evidence", "missing_information", "unclear_course_status"}
               for identity in issue.evidence_ids}
    exposures = []
    for record in view.timeline:
        row = record.evidence
        status, reasons = "not_performed", ()
        if record.superseded_by is not None:
            reasons = ("superseded",)
        elif record.status is MedicationStatus.CONFLICT or row.evidence_id in blocked:
            status, reasons = "conflicting_evidence", ("unresolved_medication_discrepancy",)
        elif record.status is MedicationStatus.ACTIVE and row.kind is EvidenceKind.COURSE:
            missing = tuple(f"missing_{key}" for key in ("strength", "dose", "route", "frequency")
                            if not _documented(getattr(row.regimen, key)))
            identity = DRUG_DATABASE.get(row.ingredient_id)
            if row.verification != "clinician_verified" or not row.course_id:
                status, reasons = "insufficient_evidence", ("confirmed_current_course_missing",)
            elif (identity is None or row.medication_name.strip().casefold() in COMBINATION_PRODUCTS
                    or _find_drug(row.medication_name) is not identity):
                status, reasons = "insufficient_evidence", ("unsupported_or_inconsistent_identity",)
            elif missing:
                status, reasons = "insufficient_evidence", missing
            elif row.evidence_id not in eligible:
                status, reasons = "conflicting_evidence", ("unresolved_medication_discrepancy",)
            else:
                status = "eligible"
        elif record.status in {MedicationStatus.UNKNOWN, MedicationStatus.REPORTED, MedicationStatus.EXTRACTION}:
            status, reasons = "insufficient_evidence", ("confirmed_current_course_missing",)
        else:
            reasons = ("course_not_current",)
        exposures.append(ExposureDecision(row.evidence_id, row.kind.value, record.status.value,
                                          row.ingredient_id, status, reasons))
    return tuple(exposures)


def _finding(view, category, ingredients, refs, key, severity, explanation):
    rule = f"{DRUG_CATALOG_VERSION}:{category}:{key}"
    identity = fingerprint([view.patient_id, rule, ingredients, refs])
    return SafetyFinding(identity, view.patient_id, category, ingredients, refs, rule, severity, explanation)


def _clinical_facts(facts, at, field):
    valid = {}
    invalid = False
    for item in facts:
        label = getattr(item, field)
        if not _current_verified(item.source, at) or not _documented(label):
            invalid = True
            continue
        valid[item.source.evidence_id] = label
    return valid, invalid


def _renal_input(facts, at):
    rows = [row for row in facts if row.code == "egfr"]
    dated = [(_instant(row.effective), row) for row in rows]
    if not dated:
        return None, (), "insufficient_evidence", ("verified_egfr_missing",)
    if any(time is None or time > at or not _current_verified(row.source, at) for time, row in dated):
        return None, (), "insufficient_evidence", ("egfr_date_or_verification_invalid",)
    latest = max(time for time, _ in dated)
    current = [row for time, row in dated if time == latest]
    refs = tuple(sorted({row.source.evidence_id for row in current}))
    if len({(row.value, row.unit, row.specimen) for row in current}) != 1:
        return None, refs, "conflicting_evidence", ("conflicting_latest_egfr",)
    row = current[0]
    # Match the existing chart assessment's eGFR unit, admissible range and
    # 30-day recency warning. A stale result is withheld in this stricter adapter.
    if not isinstance(row.unit, str) or normalized_unit(row.unit) != "ml/min/1.73m2":
        return None, refs, "insufficient_evidence", ("incompatible_egfr_unit",)
    if row.specimen != "serum":
        return None, refs, "insufficient_evidence", ("verified_egfr_specimen_missing_or_incompatible",)
    if type(row.value) not in (float, int) or not 0 <= row.value <= 200:
        return None, refs, "insufficient_evidence", ("invalid_egfr_value",)
    if at - latest > timedelta(days=30):
        return None, refs, "insufficient_evidence", ("egfr_stale",)
    return row.value, refs, "evaluated", ()


def evaluate_reconciled_safety(patient_id: str, view: ReconciliationView,
                               context: SafetyContext) -> ReconciledSafetyReport:
    """Evaluate selected existing rules. The caller must acquire trusted scoped evidence."""
    if not patient_id or patient_id != view.patient_id or context.patient_id != patient_id:
        raise ReconciliationError("patient_scope_mismatch")
    if context.snapshot_id != view.snapshot_id:
        raise ReconciliationError("safety_snapshot_mismatch")
    facts = (*context.allergies, *context.conditions, *context.renal)
    if any(row.evidence.patient_id != patient_id for row in view.timeline) or any(
        row.source.patient_id != patient_id for row in facts
    ):
        raise ReconciliationError("patient_scope_mismatch")
    identities = {}
    for fact in facts:
        if identities.setdefault(fact.source.evidence_id, fact) != fact:
            raise ReconciliationError("conflicting_safety_evidence_identity")
    at = datetime.fromisoformat(view.as_of)
    exposures = _exposures(view)
    eligible = sorted((item for item in exposures if item.eligibility == "eligible"),
                      key=lambda item: (item.ingredient, item.evidence_id))
    checks = []
    for first, second in combinations(eligible, 2):
        ingredients = (first.ingredient, second.ingredient)
        refs = tuple(sorted((first.evidence_id, second.evidence_id)))
        findings = tuple(_finding(view, "drug_interaction", ingredients, refs, "/".join(ingredients),
                                  rule.severity, rule.clinical_effect)
                         for rule in _interaction_findings(ingredients))
        checks.append(CheckResult("drug_interaction", ingredients, refs, "evaluated", findings=findings))
    if len(eligible) < 2:
        checks.append(CheckResult("drug_interaction", (), (), "not_performed", ("two_eligible_courses_required",)))

    allergies, allergy_gaps = _clinical_facts(context.allergies, at, "substance")
    conditions, condition_gaps = _clinical_facts(context.conditions, at, "condition")
    egfr, renal_refs, renal_status, renal_gaps = _renal_input(context.renal, at)
    for exposure in eligible:
        ingredient, ref = exposure.ingredient, exposure.evidence_id
        drug = DRUG_DATABASE[ingredient]
        for category, supplied, gaps in (("recorded_allergy", allergies, allergy_gaps),
                                         ("documented_condition", conditions, condition_gaps)):
            refs = tuple(sorted((ref, *supplied)))
            limitations = ("positive_records_only",)
            if gaps:
                limitations += ("some_context_unverified",)
            if not supplied:
                checks.append(CheckResult(category, (ingredient,), refs, "insufficient_evidence",
                                          (*limitations, "verified_evidence_missing")))
                continue
            if category == "recorded_allergy":
                labels = recorded_allergy_matches(ingredient, list(supplied.values()))
                matching = tuple(sorted((ref, *(key for key, label in supplied.items() if label in labels))))
                findings = (_finding(view, category, (ingredient,), matching, "exact_or_catalog_alias",
                                     None, "Potential match to a verified recorded allergy."),) if labels else ()
            else:
                findings = tuple(_finding(
                    view, category, (ingredient,), tuple(sorted((ref, *(key for key, label in supplied.items()
                                                                       if label.strip().lower() == rule.condition.strip().lower())))),
                    fingerprint([ingredient, rule.condition, rule.type]), rule.severity, rule.reason,
                ) for rule in _contraindications_for_context(drug, list(supplied.values()), None, None))
            checks.append(CheckResult(category, (ingredient,), refs, "evaluated", limitations, findings))
        if ingredient == "metformin":
            refs = tuple(sorted((ref, *renal_refs)))
            findings = tuple(_finding(view, "renal_context", (ingredient,), refs, "existing_metformin_egfr",
                                      rule.severity, rule.reason)
                             for rule in _contraindications_for_context(drug, (), egfr, None)) if egfr is not None else ()
            checks.append(CheckResult("renal_context", (ingredient,), refs, renal_status, renal_gaps, findings))
    if not eligible:
        checks.append(CheckResult("per_course", (), (), "not_performed", ("eligible_current_course_required",)))
    checks.append(CheckResult("other_safety_domains", (), (), "not_performed",
                              ("hepatic_context_not_integrated", "duplicate_or_combination_exposure_requires_review")))
    return ReconciledSafetyReport(patient_id, view.snapshot_id, DRUG_CATALOG_VERSION, exposures, tuple(checks))
