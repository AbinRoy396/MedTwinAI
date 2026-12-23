"""Offline methods for a single authorized snapshot. Never issue clinical scores."""
from datetime import datetime, timezone
from math import isfinite
from typing import Literal
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator


class ReviewedExposure(BaseModel):
    """Evidence admission only. The caller must independently verify the review."""
    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True)
    endpoint: Literal["adr", "interaction", "response"]
    patient: str = Field(min_length=1)
    encounter: str = Field(min_length=1)
    drug: str = Field(min_length=1)
    dose: float = Field(gt=0, allow_inf_nan=False, strict=True)
    unit: str = Field(min_length=1)
    started: AwareDatetime
    ended: AwareDatetime
    assessed: AwareDatetime
    followup_end: AwareDatetime
    source: str = Field(min_length=1)
    review: str = Field(min_length=1)
    outcome: Literal["event", "verified_absent", "minor", "moderate", "major",
                     "response", "no_response"]
    concomitant: str | None = None
    concurrent_start: AwareDatetime | None = None
    concurrent_end: AwareDatetime | None = None
    baseline_at: AwareDatetime | None = None
    baseline_reference: str | None = None

    @model_validator(mode="after")
    def compatible(self):
        labels = {"adr":{"event","verified_absent"},
                  "interaction":{"minor","moderate","major","verified_absent"},
                  "response":{"response","no_response"}}
        if self.outcome not in labels[self.endpoint] or not (
                self.started < self.ended and self.started < self.assessed <= self.followup_end):
            raise ValueError("incompatible endpoint or timing")
        if self.outcome in ("verified_absent", "no_response") and (
                self.assessed != self.followup_end or self.ended > self.followup_end):
            raise ValueError("negative result requires complete observation")
        if self.endpoint=="interaction" and not (
                self.concomitant and self.concomitant.casefold()!=self.drug.casefold()
                and self.concurrent_start and self.concurrent_end
                and max(self.concurrent_start,self.started)<min(self.concurrent_end,self.ended,self.assessed)):
            raise ValueError("concurrent exposure missing")
        if self.endpoint=="response" and not (
                self.baseline_reference and self.baseline_at and self.baseline_at < self.started):
            raise ValueError("baseline missing")
        return self


def split_guard(partitions):
    """Check whole patient rosters before deriving encounter windows."""
    if set(partitions) != {"train","development","test"}:
        raise ValueError("expected three partitions")
    seen=set()
    for roster in partitions.values():
        if not isinstance(roster,list) or not roster:
            raise ValueError("missing roster")
        for key in roster:
            if type(key) is not str or not key or key.strip()!=key or key in seen:
                raise ValueError("invalid or repeated subject")
            seen.add(key)
    return len(seen)


def _history(points, cutoff: datetime):
    """Use one observation window for the filter, baseline and trend."""
    if cutoff.utcoffset() is None:
        raise ValueError("cutoff requires offset")
    rows=[]
    for p in points:
        if p.measured_at is None or p.recorded_at is None:
            continue
        if p.measured_at.utcoffset() is None or p.recorded_at.utcoffset() is None:
            continue
        if p.recorded_at>cutoff or p.measured_at>cutoff:
            continue
        if p.recorded_at<p.measured_at or isinstance(p.value, bool) or not isinstance(p.value, (int, float)) or not isfinite(p.value):
            raise ValueError("invalid observation")
        if getattr(p.vital_type, "value", None)!="egfr" or not isinstance(p.unit, str) or p.unit.lower().replace(" ","") not in (
                "ml/min/1.73m2","ml/min/1.73m²") or not 0<=p.value<=200:
            raise ValueError("incompatible measurement")
        rows.append((p.measured_at.astimezone(timezone.utc),p.value))
    return sorted(rows)


def baseline_at(points, cutoff):
    """Offline eGFR summary for one authorized profile. Exclude latest from baseline."""
    from statistics import mean, stdev

    rows = _history(points, cutoff)
    if len(rows) < 4 or len({t.date() for t, _ in rows}) != len(rows):
        return None
    latest, value = rows[-1]
    prior = [v for _, v in rows[:-1]]
    gaps = [(b[0] - a[0]).total_seconds() / 86400 for a, b in zip(rows, rows[1:])]
    if min(gaps) < 1:
        return None
    average = mean(prior)
    return dict(prior_count=len(prior), baseline_mean=average, baseline_sd=stdev(prior),
                change_from_baseline=value - average, latest=latest,
                age_days=(cutoff.astimezone(timezone.utc) - latest).total_seconds() / 86400,
                previous_gap_days=gaps[-1], max_gap_days=max(gaps),
                recent_three_mean=mean(v for _, v in rows[-3:]),
                research_only=True, diagnostic_approval=False)


def local_level(points, cutoff: datetime):
    """Random-walk filter with fixed relative process noise per elapsed month."""
    rows = _history(points, cutoff)
    return _filter(rows)


def _filter(rows):
    if len(rows)<3 or len({t.date() for t,_ in rows})!=len(rows):
        return None
    last,level=rows[0]
    variance=1.
    for t,value in rows[1:]:
        variance+=(t-last).total_seconds()/(30*86400)
        gain=variance/(variance+1)
        level+=gain*(value-level)
        variance*=1-gain
        last=t
    return dict(level=level, observations=len(rows), latest=last,
                research_only=True,diagnostic_approval=False)


def damped_trend(points, cutoff, days):
    """Synthetic benchmark only. Require a current observation and three dates."""
    if type(days) is not int or days not in (30, 90):
        raise ValueError("unsupported horizon")
    rows = _history(points, cutoff)
    state = _filter(rows)
    if not state or state["latest"] != cutoff:
        return None
    history = rows[-5:]
    elapsed = (history[-1][0] - history[0][0]).total_seconds()/86400
    if elapsed < 30:
        return None
    slope = (history[-1][1] - history[0][1])/elapsed
    prediction = history[-1][1] + slope * 30 * sum(.6**k for k in range(1, days//30+1))
    if not 0 <= prediction <= 200:
        return None
    return dict(value=prediction, days=days, research_only=True, diagnostic_approval=False)
