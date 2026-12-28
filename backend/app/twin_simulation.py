"""Patient-scoped research runs. The input snapshot is the digital twin vital series."""
from datetime import date, datetime, timezone
from hashlib import sha256
import json
from math import isfinite
from statistics import linear_regression, mean, median, stdev
from typing import Callable, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, FastAPI, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field

from ai.digital_twin.medical_history import chart_measurements, utc
from ai.digital_twin.models import VitalSign
from .twin_forecast import egfr_series, forecast_egfr, utc_timestamp
from .twin_multidisease import INDICATORS, forecast_indicator, indicator_series

Indicator = Literal["egfr", "glucose", "hba1c", "blood_pressure_systolic", "ldl_cholesterol",
                    "alt", "ast", "bilirubin", "oxygen_saturation", "respiratory_rate"]
NOTICE = ("This scenario modifies mathematical trend assumptions only. It does not estimate "
          "treatment effects or predict individual clinical outcomes.")
VERSION = "median_pairwise_slope/1.6"
BASE = "/digital-twin/{patient_id}/experimental-simulation"


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    indicator: Indicator
    horizon_days: int = Field(90, ge=1, le=365)
    step_days: int = Field(30, ge=1, le=90)
    slope_multiplier: float = Field(1., ge=.5, le=1.5)


class Reading(BaseModel):
    measured_at: datetime
    value: float


class Point(BaseModel):
    date: date
    estimate: float
    illustrative_lower: float
    illustrative_upper: float
    clipped: bool | None = None


class Projection(BaseModel):
    slope_per_day: float | None = None
    points: list[Point]


class PersonalBaseline(BaseModel):
    """Descriptive within-profile variability. No reference range or clinical score."""
    prior_median: float | None = None
    prior_mad: float | None = None
    prior_min: float | None = None
    prior_max: float | None = None
    prior_slope_per_day: float | None = None
    recent_three_sd: float | None = None
    previous_change: float | None = None
    latest_rate_per_day: float | None = None
    intervals_per_30_days: float | None = None
    previous_change_percent: float | None = None
    baseline_change_percent: float | None = None
    outside_prior_range: bool | None = None
    prior_count: int
    prior_mean: float
    prior_sd: float
    latest_change: float
    recent_three_mean: float
    previous_gap_days: float
    measurement_error: None = None
    diagnostic_approval: Literal[False] = False


def _percent_change(latest, reference):
    if not reference:
        return None
    result = 100 * (latest-reference) / reference
    return result if isfinite(result) else None


def personal_baseline(series):
    if len(series) < 4:
        return None
    stamps = [utc(t) for t, _ in series]
    gaps = [(b - a).total_seconds() / 86400 for a, b in zip(stamps, stamps[1:])]
    if min(gaps) < 1:
        return None
    prior = [v for _, v in series[:-1]]
    center = mean(prior)
    mid = median(prior)
    days = [(t - stamps[0]).total_seconds() / 86400 for t in stamps[:-1]]
    previous_change = series[-1][1] - prior[-1]
    return PersonalBaseline(prior_median=mid, prior_count=len(prior), prior_mean=center, prior_sd=stdev(prior),
                            prior_mad=median(abs(v-mid) for v in prior),
                            prior_min=min(prior), prior_max=max(prior),
                            prior_slope_per_day=linear_regression(days, prior).slope,
                            recent_three_sd=stdev(v for _, v in series[-3:]),
                            previous_change=previous_change,
                            previous_change_percent=_percent_change(series[-1][1], prior[-1]),
                            baseline_change_percent=_percent_change(series[-1][1], center),
                            outside_prior_range=not min(prior) <= series[-1][1] <= max(prior),
                            latest_rate_per_day=previous_change/gaps[-1],
                            intervals_per_30_days=30*len(gaps)/sum(gaps),
                            latest_change=series[-1][1] - center,
                            recent_three_mean=mean(v for _, v in series[-3:]),
                            previous_gap_days=gaps[-1])


class MeasurementQuality(BaseModel):
    # Aggregate only. Never echo user-entered source names.
    available_sources: int
    unknown_source_count: int
    repeated_utc_dates: int
    conflicting_utc_dates: int
    missing_units: int


def quality_summary(available, series):
    dates = {}
    for stamp, value in series:
        dates.setdefault(utc(stamp).date(), []).append(value)
    sources = [getattr(m, "source", None) for m in available]
    known = [s.strip().casefold() for s in sources if isinstance(s, str) and s.strip()]
    return MeasurementQuality(
        available_sources=len(set(known)), unknown_source_count=len(sources)-len(known),
        repeated_utc_dates=sum(len(v) > 1 for v in dates.values()),
        conflicting_utc_dates=sum(len(set(v)) > 1 for v in dates.values()),
        missing_units=sum(not isinstance(m.unit, str) or not m.unit.strip() for m in available),
    )


class Evidence(BaseModel):
    quality: MeasurementQuality | None = None
    personal_baseline: PersonalBaseline | None = None
    invalid_measurements: int | None = None
    cutoff: datetime
    days_since_reading: int | None = None
    horizon_elapsed: bool | None = None
    unavailable_at_cutoff: int
    observed_span_days: int
    longest_gap_days: int
    horizon_exceeds_history: bool
    calibrated: Literal[False] = False


class TimelineEntry(BaseModel):
    date: date
    category: str


def snapshot_events(chart, patient_id: str, cutoff: datetime) -> list[TimelineEntry]:
    if chart.patient.patient_id != patient_id:
        raise HTTPException(409, "Timeline identity mismatch")
    entries = []
    for event in chart.clinical_events:
        if utc(event.recorded_at) <= cutoff and utc(event.occurred_at) <= cutoff:
            entries.append(TimelineEntry(date=utc(event.occurred_at).date(),
                                         category=event.event_type.value))
    for med in chart.patient.current_medications:
        if utc(med.recorded_at) > cutoff:
            continue
        for label, stamp in (("medication_start", med.started_at), ("medication_stop", med.stopped_at)):
            if stamp and utc(stamp) <= cutoff:
                entries.append(TimelineEntry(date=utc(stamp).date(), category=label))
    return sorted(entries, key=lambda item: (item.date, item.category), reverse=True)[:30]


class SnapshotSources(BaseModel):
    version: Literal["chart/1"] = "chart/1"
    measurement_days: int
    medication_records: int
    research_events: int
    waveform_link: Literal["unverified"] = "unverified"
    image_link: Literal["unverified"] = "unverified"


def snapshot_sources(history: list[Reading], entries: list[TimelineEntry]) -> SnapshotSources:
    return SnapshotSources(
        measurement_days=len({utc(item.measured_at).date() for item in history}),
        medication_records=sum(item.category.startswith("medication_") for item in entries),
        research_events=sum(item.category == "prediction" for item in entries),
    )


class ScenarioExplanation(BaseModel):
    """Changes between two mathematical projections with identical history."""
    measurement_bounds: tuple[float, float]
    multiplier_bounds: tuple[float, float] = (.5, 1.5)
    applied_multiplier: float
    compared_days: list[int]
    differences: list[float]
    relative_percent: list[float | None] | None = None
    beyond_history: list[bool]
    missing_evidence: str | None = None
    calibrated: Literal[False] = False
    causal: Literal[False] = False


class Result(BaseModel):
    explanation: ScenarioExplanation | None = None
    sources: SnapshotSources | None = None
    timeline: list[TimelineEntry] | None = None
    evidence: Evidence | None = None  # Earlier snapshots had no recorded cutoff.
    status: Literal["experimental", "insufficient_data"]
    unit: str
    history: list[Reading]
    excluded: int
    baseline: Projection
    alternative: Projection
    difference: float | None = None
    direction: Literal["higher", "lower", "unchanged"] | None = None
    reason: str | None = None
    disclaimer: str = NOTICE


class Summary(BaseModel):
    simulation_id: UUID
    created_at: datetime
    configuration: Settings
    status: str
    method_version: str


class Run(Summary):
    output: Result
    fingerprint: str


def simulate(measurements: list[VitalSign], settings: Settings, *, cutoff: datetime | None = None) -> Result:
    key = settings.indicator
    relevant = [m for m in measurements if m.vital_type.value == key]
    total = len(relevant)
    if cutoff is not None:
        cutoff = utc_timestamp(cutoff)
        if cutoff is None:
            raise ValueError("A timezone-aware cutoff is required")
        relevant = [m for m in relevant if all(t is not None and t <= cutoff for t in
                    map(utc_timestamp, (m.measured_at, m.recorded_at)))]
    available_rows = relevant
    available = len(relevant)
    relevant = [m for m in relevant if type(m.value) in (int, float) and isinstance(m.unit, str)
                and (cutoff is None or utc(m.measured_at) <= utc(m.recorded_at))]
    renal = key == "egfr"
    series = egfr_series(relevant) if renal else indicator_series(relevant, key)
    unit = "mL/min/1.73 m²" if renal else INDICATORS[key]["units"][0]
    if len(series) > 1000:
        raise HTTPException(422, "Projection supports at most 1000 matching observations.")

    def project(multiplier: float) -> tuple[Projection, str | None]:
        opts = dict(horizon_days=settings.horizon_days, step_days=settings.step_days,
                    slope_multiplier=multiplier)
        raw = forecast_egfr(relevant, **opts) if renal else forecast_indicator(relevant, key, **opts)
        points = [Point.model_validate({**p, "estimate": p["estimated_egfr"] if renal else p["estimate"]})
                  for p in raw["points"]]
        return Projection(points=points, slope_per_day=raw.get("slope_per_day")), raw.get("reason")

    baseline, reason = project(1.)
    alternative = baseline if reason else project(settings.slope_multiplier)[0]
    delta = None if reason else round(alternative.points[-1].estimate - baseline.points[-1].estimate, 2)
    times = [utc(t) for t, _ in series]
    span = (times[-1] - times[0]).days if times else 0
    offsets = [(p.date - times[-1].date()).days for p in baseline.points]
    explanation = ScenarioExplanation(
        measurement_bounds=(0, 200) if renal else tuple(INDICATORS[key]["range"]),
        applied_multiplier=settings.slope_multiplier,
        compared_days=offsets,
        differences=[round(b.estimate - a.estimate, 2)
                     for a, b in zip(baseline.points, alternative.points, strict=True)],
        relative_percent=[round(100*(b.estimate-a.estimate)/a.estimate, 2) if a.estimate else None
                          for a, b in zip(baseline.points, alternative.points, strict=True)],
        beyond_history=[day > span for day in offsets],
        missing_evidence=reason,
    )
    evidence = None
    if cutoff is not None:
        evidence = Evidence(quality=quality_summary(available_rows, series),
                            cutoff=utc(cutoff), unavailable_at_cutoff=total-available,
                            invalid_measurements=available-len(series),
                            personal_baseline=personal_baseline(series),
                            days_since_reading=(utc(cutoff)-times[-1]).days if times else None,
                            horizon_elapsed=(baseline.points[-1].date <= utc(cutoff).date()
                                             if baseline.points else None),
                            observed_span_days=span,
                            longest_gap_days=max(((b-a).days for a, b in zip(times, times[1:])), default=0),
                            horizon_exceeds_history=settings.horizon_days > span)
    return Result(status="insufficient_data" if reason else "experimental", reason=reason, unit=unit,
                  evidence=evidence, explanation=explanation,
                  history=[Reading(measured_at=t, value=v) for t, v in series],
                  excluded=total-len(series), baseline=baseline, alternative=alternative,
                  difference=delta, direction=None if reason else
                  "higher" if delta > 0 else "lower" if delta < 0 else "unchanged")


def mount_simulations(app: FastAPI, actor: Callable, timeline: Callable) -> None:
    from sqlalchemy import text
    from . import postgres_store, workspace

    router = APIRouter(tags=["digital twin"])
    roles = ("clinician_reviewer", "doctor")

    @router.post(BASE)
    def create(patient_id: str, request: Request, payload: Settings) -> Run:
        with postgres_store.workspace_transaction(True, patient_id) as conn:
            username = actor(request, patient_id, roles)
            chart = timeline(patient_id)
            cutoff = datetime.now(timezone.utc)
            entries = snapshot_events(chart, patient_id, cutoff)
            result = simulate(chart_measurements(chart), payload, cutoff=cutoff)
            result.timeline = entries
            result.sources = snapshot_sources(result.history, entries)
            fingerprint = sha256(json.dumps([payload.indicator, result.unit,
                [r.model_dump(mode="json") for r in result.history]], sort_keys=True).encode()).hexdigest()
            row = conn.execute(text("""INSERT INTO medtwin_twin_simulations
                (simulation_id,patient_id,requested_by,indicator,status,fingerprint,method_version,configuration,output)
                VALUES (:id,:p,:u,:key,:status,:hash,:version,CAST(:config AS jsonb),CAST(:output AS jsonb))
                RETURNING simulation_id,created_at,configuration,status,method_version,fingerprint,output"""),
                dict(id=uuid4(), p=patient_id, u=username, key=payload.indicator, status=result.status,
                     hash=fingerprint, version=VERSION, config=payload.model_dump_json(),
                     output=result.model_dump_json())).mappings().one()
            workspace.audit_mutation(request, conn)
            return Run.model_validate(row)

    @router.get(BASE)
    def history(patient_id: str, request: Request, indicator: Indicator | None = None,
                limit: int = Query(10, ge=1, le=50), offset: int = Query(0, ge=0, le=100000),
                order: Literal["asc", "desc"] = "desc") -> list[Summary]:
        direction = "ASC" if order == "asc" else "DESC"
        with postgres_store.workspace_transaction(False, patient_id) as conn:
            actor(request, patient_id, roles)
            rows = conn.execute(text(f"""SELECT simulation_id,created_at,configuration,status,method_version
                FROM medtwin_twin_simulations WHERE patient_id=:p
                AND (CAST(:key AS text) IS NULL OR indicator=:key)
                ORDER BY created_at {direction},simulation_id {direction} LIMIT :n OFFSET :skip"""),
                dict(p=patient_id, key=indicator, n=limit, skip=offset)).mappings()
            return [Summary.model_validate(row) for row in rows]

    @router.get(BASE + "/{simulation_id}")
    def detail(patient_id: str, simulation_id: UUID, request: Request) -> Run:
        with postgres_store.workspace_transaction(False, patient_id) as conn:
            actor(request, patient_id, roles)
            row = conn.execute(text("""SELECT simulation_id,created_at,configuration,status,method_version,
                fingerprint,output FROM medtwin_twin_simulations WHERE patient_id=:p AND simulation_id=:id"""),
                dict(p=patient_id, id=simulation_id)).mappings().first()
            if not row:
                raise HTTPException(404, "Simulation unavailable.")
            return Run.model_validate(row)

    app.include_router(router)
