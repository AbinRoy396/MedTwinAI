"""Read-only descriptive summaries from a single verified longitudinal snapshot."""

from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime
from math import isfinite

from .document_review import clinical_time
from .longitudinal_state import LongitudinalState, MeasurementContext, Observation, StateInputError


@dataclass(frozen=True)
class TrendSeries:
    code: str
    unit: str
    context: MeasurementContext
    observations: tuple[Observation, ...]
    count: int
    first: Observation
    last: Observation
    minimum: int | float | None
    maximum: int | float | None
    absolute_change: int | float | None
    percentage_change: float | None
    elapsed_seconds: float | None
    trend_eligible: bool
    limitations: tuple[str, ...]


@dataclass(frozen=True)
class TrendSummary:
    patient_id: str
    source_snapshot_id: str
    series: tuple[TrendSeries, ...]
    withheld_observations: tuple[Observation, ...]
    correction_history: tuple[Observation, ...]
    missing_measurements: tuple[str, ...]
    limitations: tuple[str, ...]


def _summarize(code, unit, context, rows, units, contexts) -> TrendSeries:
    limitations = [
        reason for value, reason in zip(context.components(), (
            "unknown_specimen", "unknown_collection_timing", "unknown_measurement_method",
        )) if value is None
    ]
    context_complete = not limitations
    if len(units) > 1:
        limitations.append("incompatible_units_separated")
    if len(contexts) > 1:
        limitations.append("different_measurement_contexts_separated")
    if len(rows) < 2:
        limitations.append("insufficient_observations")
    precision = {row.measurement.effective.precision for row in rows}
    if "day" in precision:
        limitations.append("imprecise_clinical_dates")
    if len(precision) > 1:
        limitations.append("mixed_clinical_date_precision")
    eligible = len(rows) >= 2 and context_complete and len(precision) == 1
    first, last = rows[0], rows[-1]
    minimum = maximum = change = percentage = elapsed = None
    if eligible or len(rows) == 1:
        values = [row.measurement.value for row in rows]
        minimum, maximum = min(values), max(values)
    if eligible:
        baseline, endpoint = first.measurement.value, last.measurement.value
        change = endpoint - baseline
        if baseline > 0 and endpoint >= 0:
            relative = (change / baseline) * 100
            if isfinite(relative):
                percentage = relative
            else:
                limitations.append("nonfinite_percentage_change")
        else:
            limitations.append("nonpositive_baseline_or_negative_endpoint")
        if precision == {"instant"}:
            start = clinical_time(asdict(first.measurement.effective))
            end = clinical_time(asdict(last.measurement.effective))
            if isinstance(start, datetime) and isinstance(end, datetime):
                elapsed = (end - start).total_seconds()
    return TrendSeries(code, unit, context, tuple(rows), len(rows), first, last, minimum, maximum,
                       change, percentage, elapsed, eligible, tuple(limitations))


def summarize_trends(patient_id: str, state: LongitudinalState) -> TrendSummary:
    """Summarize active evidence from the trusted builder, without writing state."""
    if not patient_id or patient_id != state.patient_id:
        raise StateInputError("patient_scope_mismatch")
    groups = defaultdict(list)
    units, contexts = defaultdict(set), defaultdict(set)
    for code, unit, rows in state.series:
        for row in rows:
            context = row.measurement.context
            groups[code, unit, context].append(row)
            units[code].add(unit)
            contexts[code].add(context)
    series = tuple(
        _summarize(code, unit, context, groups[code, unit, context], units[code], contexts[code])
        for code, unit, context in sorted(
            groups, key=lambda key: (key[0], key[1], tuple(value or "" for value in key[2].components())),
        )
    )
    corrections = tuple(
        row for row in state.timeline
        if row.corrects_event_id or row.superseded_by or row.correction_status != "root"
    )
    return TrendSummary(patient_id, state.snapshot_id, series, state.unsupported,
                        corrections, state.missing_measurements,
                        () if series else ("no_eligible_observations",))
