"""Read-only reconciliation of trusted, patient-scoped medication evidence."""

from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from enum import StrEnum
from itertools import combinations
from typing import Iterable

from ai.drugs.drug_database import DRUG_DATABASE

from .document_review import clinical_time, fingerprint
from .longitudinal_state import ClinicalDate


class EvidenceKind(StrEnum):
    PRESCRIPTION = "clinician_prescription"
    COURSE = "medication_course"
    REPORTED_USE = "patient_reported_use"
    DISPENSING = "dispensing"
    MENTION = "historical_mention"
    EXTRACTION = "document_extraction"
    OBSERVATION = "clinician_medication_observation"


class MedicationStatus(StrEnum):
    ACTIVE = "confirmed_active_course"
    COMPLETED = "confirmed_completed_course"
    DISCONTINUED = "discontinued_course"
    HISTORICAL = "historical_medication"
    REPORTED = "patient_reported_use"
    EXTRACTION = "unverified_medication_candidate"
    CONFLICT = "conflicting_status"
    UNKNOWN = "unknown_status"


class ReconciliationError(ValueError):
    """A sanitized scope or evidence error."""


@dataclass(frozen=True)
class MedicationProvenance:
    source: str
    actor_id: str | None = None
    document_id: str | None = None
    run_id: str | None = None
    candidate_id: str | None = None
    review_id: str | None = None
    prior_review_id: str | None = None
    anchors: tuple[tuple[int, str], ...] = ()


@dataclass(frozen=True)
class MedicationRegimen:
    strength: str | None = None
    dose: str | None = None
    route: str | None = None
    frequency: str | None = None
    formulation: str | None = None


@dataclass(frozen=True)
class MedicationEvidence:
    patient_id: str
    kind: EvidenceKind
    source_event_id: str
    medication_name: str
    provenance: MedicationProvenance
    recorded_at: ClinicalDate | None
    verification: str
    ingredient_id: str | None = None
    regimen: MedicationRegimen = MedicationRegimen()
    start: ClinicalDate | None = None
    end: ClinicalDate | None = None
    course_id: str | None = None
    outcome: str | None = None
    corrects_evidence_id: str | None = None
    source_context: str | None = None
    flags: tuple[str, ...] = ()

    @property
    def evidence_id(self) -> str:
        return fingerprint([self.patient_id, self.kind, self.provenance.source, self.source_event_id])


@dataclass(frozen=True)
class MedicationRecord:
    evidence: MedicationEvidence
    status: MedicationStatus
    superseded_by: str | None
    missing: tuple[str, ...]


@dataclass(frozen=True, order=True)
class Discrepancy:
    code: str
    evidence_ids: tuple[str, ...]
    fields: tuple[str, ...] = ()


@dataclass(frozen=True)
class ReconciliationView:
    patient_id: str
    as_of: str
    snapshot_id: str
    timeline: tuple[MedicationRecord, ...]
    discrepancies: tuple[Discrepancy, ...]


@dataclass(frozen=True)
class SafetyInputPreparation:
    patient_id: str
    snapshot_id: str
    confirmed: tuple[tuple[str, str], ...]
    uncertain_evidence_ids: tuple[str, ...]
    missing_context: tuple[str, ...]
    ready: bool = False


def _time(value: ClinicalDate | None):
    try:
        return clinical_time(asdict(value)) if value is not None else None
    except (ValueError, TypeError):
        raise ReconciliationError("invalid_evidence_date") from None


def _order(row: MedicationEvidence):
    effective = _time(row.recorded_at)
    if isinstance(effective, datetime):
        return False, effective.astimezone(timezone.utc), row.evidence_id
    if effective is not None:
        return False, datetime.combine(effective, datetime.min.time(), timezone.utc), row.evidence_id
    return True, datetime.max.replace(tzinfo=timezone.utc), row.evidence_id


def _relative(value: ClinicalDate | None, at: datetime) -> int | None:
    effective = _time(value)
    if isinstance(effective, datetime):
        return (effective > at) - (effective < at)
    if effective is not None:
        # No time zone is attached to day precision. Near the boundary, defer.
        delta = (effective - at.date()).days
        if abs(delta) > 1:
            return 1 if delta > 0 else -1
    return None


def _status(row: MedicationEvidence, at: datetime) -> MedicationStatus:
    if row.kind is EvidenceKind.REPORTED_USE:
        return MedicationStatus.REPORTED
    if row.kind is EvidenceKind.MENTION:
        return MedicationStatus.HISTORICAL
    if row.kind is EvidenceKind.OBSERVATION:
        if row.source_context == "historical":
            return MedicationStatus.HISTORICAL
        return MedicationStatus.UNKNOWN
    if row.kind is EvidenceKind.EXTRACTION and row.verification != "clinician_verified":
        return MedicationStatus.EXTRACTION
    if row.kind is not EvidenceKind.COURSE or row.verification != "clinician_verified" or not row.course_id:
        return MedicationStatus.UNKNOWN
    start, end = _relative(row.start, at), _relative(row.end, at)
    if start is None or start > 0 or (row.end is not None and end is None):
        return MedicationStatus.UNKNOWN
    if end is not None and end <= 0:
        return {"completed": MedicationStatus.COMPLETED,
                "discontinued": MedicationStatus.DISCONTINUED}.get(row.outcome, MedicationStatus.UNKNOWN)
    if row.outcome is not None and row.end is None:
        return MedicationStatus.UNKNOWN
    return MedicationStatus.ACTIVE


def _missing(row: MedicationEvidence):
    fields = {**asdict(row.regimen), "ingredient": row.ingredient_id, "start": row.start}
    if row.kind is EvidenceKind.COURSE:
        fields["course_id"] = row.course_id
        if row.outcome:
            fields["end"] = row.end
    return tuple(sorted(key for key, value in fields.items() if value is None or value == ""))


def _lineage(events):
    """Only explicit, same-kind/course corrections with one successor resolve."""
    children = defaultdict(list)
    for identity, row in events.items():
        if row.corrects_evidence_id:
            children[row.corrects_evidence_id].append(identity)
    successors, unresolved = {}, set()
    for identity, row in events.items():
        target = row.corrects_evidence_id
        if target is None:
            continue
        parent = events.get(target)
        if (parent is None or parent.kind != row.kind or parent.course_id != row.course_id
                or parent.verification != row.verification or len(children[target]) != 1):
            unresolved.update((identity, target))
        else:
            successors[target] = identity
    for identity in events:
        seen = set()
        current = identity
        while current in successors:
            if current in seen or current in unresolved:
                unresolved.update(seen)
                break
            seen.add(current)
            current = successors[current]
        if current in unresolved:
            unresolved.update(seen)
    for identity in tuple(unresolved):
        pending = [identity]
        seen = set()
        while pending:
            current = pending.pop()
            if current not in seen:
                seen.add(current)
                pending.extend(children[current])
        unresolved.update(seen)
    return {old: new for old, new in successors.items() if old not in unresolved}, unresolved & events.keys()


def _compare(records, discrepancies):
    by_course, by_ingredient = defaultdict(list), defaultdict(list)
    for identity, record in records.items():
        if record.superseded_by is not None:
            continue
        row = record.evidence
        if row.course_id and row.kind is EvidenceKind.COURSE:
            by_course[row.course_id].append(identity)
        if row.ingredient_id:
            by_ingredient[row.ingredient_id].append(identity)
    conflicts = set()
    for ids in by_course.values():
        for a, b in combinations(sorted(ids), 2):
            first, second = records[a], records[b]
            left, right = first.evidence, second.evidence
            fields = _differences(left, right, include_dates=True)
            if fields:
                discrepancies.add(Discrepancy("conflicting_course_details", (a, b), fields))
                conflicts.update((a, b))
            if first.status != second.status:
                discrepancies.add(Discrepancy("conflicting_course_status", (a, b)))
                conflicts.update((a, b))
    for ids in by_ingredient.values():
        for a, b in combinations(sorted(ids), 2):
            left, right = records[a].evidence, records[b].evidence
            if (records[a].status is MedicationStatus.ACTIVE and records[b].status is MedicationStatus.ACTIVE
                    and left.course_id != right.course_id):
                discrepancies.add(Discrepancy("parallel_active_courses", (a, b)))
            if ({left.kind, right.kind} == {EvidenceKind.PRESCRIPTION, EvidenceKind.REPORTED_USE}
                    and (fields := _differences(left, right, include_dates=False))):
                discrepancies.add(Discrepancy("prescription_reported_use_difference", (a, b), fields))
    return conflicts


def _differences(first, second, *, include_dates):
    a, b = asdict(first.regimen), asdict(second.regimen)
    if include_dates:
        a.update(start=_time(first.start), end=_time(first.end), ingredient=first.ingredient_id)
        b.update(start=_time(second.start), end=_time(second.end), ingredient=second.ingredient_id)
    return tuple(sorted(name for name in a if a[name] is not None and b[name] is not None and a[name] != b[name]))


def reconcile_medications(patient_id: str, evidence: Iterable[MedicationEvidence], *,
                          as_of: datetime) -> ReconciliationView:
    if not patient_id or as_of.utcoffset() is None:
        raise ReconciliationError("invalid_reconciliation_scope")
    at = as_of.astimezone(timezone.utc)
    events, duplicate_ids = {}, set()
    for row in evidence:
        if row.patient_id != patient_id:
            raise ReconciliationError("patient_scope_mismatch")
        if not row.source_event_id or not row.provenance.source or not row.medication_name:
            raise ReconciliationError("invalid_medication_evidence")
        _time(row.start)
        _time(row.end)
        if _relative(row.recorded_at, at) == 1:
            continue
        identity = row.evidence_id
        if identity in events:
            if row != events[identity]:
                raise ReconciliationError("conflicting_evidence_identity")
            duplicate_ids.add(identity)
        events[identity] = row

    successors, unresolved = _lineage(events)
    discrepancies = {Discrepancy("duplicate_evidence", (identity,)) for identity in duplicate_ids}
    records = {}
    signatures = defaultdict(list)
    for row in sorted(events.values(), key=_order):
        identity = row.evidence_id
        status = _status(row, at)
        start, end = _time(row.start), _time(row.end)
        if identity in unresolved:
            status = MedicationStatus.CONFLICT
            discrepancies.add(Discrepancy("unresolved_correction", (identity,)))
        if start is not None and end is not None and isinstance(start, datetime) == isinstance(end, datetime) and end < start:
            status = MedicationStatus.CONFLICT
            discrepancies.add(Discrepancy("end_precedes_start", (identity,), ("start", "end")))
        missing = _missing(row)
        if missing:
            discrepancies.add(Discrepancy("missing_information", (identity,), missing))
        if status is MedicationStatus.UNKNOWN and row.kind is EvidenceKind.COURSE:
            discrepancies.add(Discrepancy("unclear_course_status", (identity,)))
        records[identity] = MedicationRecord(row, status, successors.get(identity), missing)
        if identity not in successors:
            signatures[(row.kind, row.course_id, row.ingredient_id, row.medication_name,
                        row.regimen, row.start, row.end, row.recorded_at)].append(identity)

    for identities in signatures.values():
        if len(identities) > 1:
            discrepancies.add(Discrepancy("possible_duplicate_entries", tuple(sorted(identities))))
    for identity in _compare(records, discrepancies):
        record = records[identity]
        records[identity] = MedicationRecord(record.evidence, MedicationStatus.CONFLICT, record.superseded_by, record.missing)
    timeline, issues = tuple(records.values()), tuple(sorted(discrepancies))
    stamp = at.isoformat()
    key = fingerprint({"version": 1, "patient": patient_id, "as_of": stamp,
                       "records": [asdict(row) for row in timeline], "issues": [asdict(row) for row in issues]})
    return ReconciliationView(patient_id, stamp, key, timeline, issues)


def prepare_medication_safety(view: ReconciliationView) -> SafetyInputPreparation:
    """Prepare catalog identities, never a complete assessment or an interaction result."""
    blocked = {identity for issue in view.discrepancies
               if issue.code not in {"duplicate_evidence", "missing_information"}
               for identity in issue.evidence_ids}
    disputed_ingredients = {
        record.evidence.ingredient_id for record in view.timeline if record.evidence.evidence_id in blocked
        and record.evidence.ingredient_id is not None
    }
    confirmed, uncertain = [], []
    for record in view.timeline:
        row = record.evidence
        if record.superseded_by is not None or record.status in {
            MedicationStatus.COMPLETED, MedicationStatus.DISCONTINUED, MedicationStatus.HISTORICAL,
        }:
            continue
        if (record.status is MedicationStatus.ACTIVE and row.evidence_id not in blocked
                and row.ingredient_id in DRUG_DATABASE and row.ingredient_id not in disputed_ingredients):
            confirmed.append((row.ingredient_id, row.evidence_id))
        else:
            uncertain.append(row.evidence_id)
    return SafetyInputPreparation(view.patient_id, view.snapshot_id, tuple(confirmed), tuple(uncertain),
                                  ("allergy_history", "clinical_conditions", "renal_context", "hepatic_context"))
