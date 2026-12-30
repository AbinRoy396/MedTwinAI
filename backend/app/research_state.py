"""Research-only, single-authorized-profile feature extraction."""
from datetime import timezone
from statistics import median

from app.research_longitudinal import local_level


def state_at(points, cutoff):
    rows=[]
    if cutoff.utcoffset() is None:
        raise ValueError("offset required")
    for p in points:
        if any(t is None or t.utcoffset() is None for t in (p.measured_at,p.recorded_at)):
            raise ValueError("ambiguous time")
        if p.recorded_at<=cutoff and p.measured_at<=cutoff:
            rows.append(p)
    state=local_level(rows,cutoff)
    if not state or state["latest"]!=cutoff:
        return None
    rows.sort(key=lambda p:p.measured_at)
    times=[p.measured_at.astimezone(timezone.utc) for p in rows]
    gaps=[(b-a).total_seconds()/86400 for a,b in zip(times,times[1:])]
    if min(gaps)<1 or gaps[-1]>90:
        return None
    slopes=[(b.value-a.value)/gap for a,b,gap in zip(rows,rows[1:],gaps)]
    center=median(slopes)
    state.update(baseline=median(p.value for p in rows),last=rows[-1].value,
                 max_gap=max(gaps),daily_increment=center,
                 increment_mad=median(abs(s-center) for s in slopes))
    return state


def horizons(points,cutoff):
    state=state_at(points,cutoff)
    if state is None:
        return None
    result={}
    for days in (30,60,90,180):
        estimate=state["last"]+.25*days*state["daily_increment"]
        result[days]=estimate if 0<=estimate<=200 else None
    return dict(state=state,estimates=result,diagnostic_approval=False,research_only=True)
