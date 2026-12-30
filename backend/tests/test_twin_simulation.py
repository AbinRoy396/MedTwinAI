from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
from secrets import token_hex, token_urlsafe
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from ai.digital_twin.models import VitalSign, VitalType
from app import main, workspace, postgres_store
from app.seed_safety import seed
from app.twin_simulation import Settings, simulate, NOTICE


def readings():
    return [VitalSign(VitalType.eGFR, 90-i*3, "mL/min/1.73m2",
            datetime(2025, 1, 1, tzinfo=timezone.utc)+timedelta(days=i*30)) for i in range(4)]


def test_comparison():
    result = simulate(readings(), Settings(indicator="egfr", slope_multiplier=1.5, step_days=17))
    assert result.baseline.slope_per_day == -.1
    assert result.alternative.slope_per_day == -.15
    assert result.direction == "lower" and result.difference < 0
    assert len(result.baseline.points) == 6 and result.disclaimer == NOTICE
    assert simulate(readings(), Settings(indicator="egfr")).difference == 0


def test_ambiguous_and_incompatible():
    rows = readings()
    assert simulate(rows+rows, Settings(indicator="egfr")).status == "insufficient_data"
    for row in rows:
        row.unit = "mg"
    result = simulate(rows, Settings(indicator="egfr"))
    assert result.excluded == 4 and not result.history and result.difference is None


@pytest.mark.parametrize("indicator", ["egfr", "glucose"])
def test_quadratic_work_limit(indicator):
    from app.twin_forecast import forecast_egfr
    from app.twin_multidisease import forecast_indicator
    from fastapi import HTTPException
    rows = [VitalSign(VitalType(indicator), 90, "mg/dL" if indicator == "glucose" else "mL/min/1.73m2",
                      datetime(2020, 1, 1, tzinfo=timezone.utc)+timedelta(days=i)) for i in range(1001)]
    result = forecast_egfr(rows) if indicator == "egfr" else forecast_indicator(rows, indicator)
    assert not result["points"] and "1000" in result["reason"]
    with pytest.raises(HTTPException) as error:
        simulate(rows, Settings(indicator=indicator))
    assert error.value.status_code == 422


def populate(patient_id):
    with postgres_store.workspace_transaction(True, patient_id):
        timeline = main._convert_to_digital_twin(patient_id)
        rows = readings()
        for row in rows:
            row.recorded_at = row.measured_at
        timeline.vital_signs.extend(rows)
        main._save_twin(timeline)


@pytest.mark.skipif(not workspace.AUTH_ENABLED, reason="Requires authenticated synthetic PostgreSQL")
def test_runs():
    with ExitStack() as stack:
        def login(role):
            username, password = "twin-"+token_hex(6), token_urlsafe(24)
            workspace.create_account(username, role, password)
            client = stack.enter_context(TestClient(main.app, base_url="https://testserver"))
            assert client.post("/auth/login", json=dict(username=username, password=password)).status_code == 200
            return username, client

        name, clinician = login("clinician_reviewer")
        owner, patient = login("patient")
        _, other = login("clinician_reviewer")
        pid = seed(name, owner)
        second = seed(name, login("patient")[0])
        from app.twin_replay import RevisionJournal, Revision
        from concurrent.futures import ThreadPoolExecutor
        def journal():
            return RevisionJournal(pid, "fixture", authorize=lambda _, p, e, w:
                                   name if (p, e) == (pid, "fixture") else None)
        stamp = datetime.now(timezone.utc)-timedelta(days=1)
        event = Revision(patient=pid, encounter="fixture", source="fixture", reference="r1",
                         measured=stamp, recorded=stamp, indicator=VitalType.eGFR,
                         unit="mL/min/1.73m2", value=90.)
        def append(_):
            try:
                return journal().append(event, expected=0)
            except ValueError as exc:
                assert str(exc) == "stale revision"
                return 0
        with ThreadPoolExecutor(2) as pool:
            assert sorted(pool.map(append, range(2))) == [0, 1]
        with postgres_store.engine.connect() as conn:
            cutoff = conn.execute(text("SELECT clock_timestamp()")).scalar_one()
        revision, chart = journal().snapshot(cutoff, Settings(indicator="egfr"))
        assert revision == 1 and chart.history[0].value == 90
        from sqlalchemy.exc import DBAPIError
        with pytest.raises(DBAPIError, match="Research journal revisions are immutable"):
            with postgres_store.engine.begin() as conn:
                conn.execute(text("UPDATE medtwin_twin_revisions SET payload='{}' WHERE patient_id=:p"),
                             {"p":pid})
        assert journal().snapshot(cutoff, Settings(indicator="egfr")) == (revision, chart)
        path = f"/digital-twin/{pid}/experimental-"
        encounters = path+"encounters"
        create = {"request_id": str(uuid4())}
        for client in (other, patient):
            assert client.post(encounters, json=create).status_code == 403
            assert client.get(encounters).status_code == 403
        stream = clinician.post(encounters, json=create).json()
        assert stream["research_only"] is True
        assert clinician.post(encounters, json=create).json() == stream
        prefix = encounters+"/"+stream["encounter_id"]
        write = prefix+"/revisions"
        event_body = dict(request_id=str(uuid4()), expected=0, source="synthetic", reference="r1",
                          indicator="egfr", value=80., unit="ml/min/1.73m2",
                          measured="2025-01-01T00:00:00Z", recorded="2025-01-01T00:00:00Z")
        assert clinician.post(write.replace(pid, second), json=event_body).status_code == 404
        assert clinician.post(write, json=dict(event_body, unit="lb")).status_code == 422
        assert clinician.post(write, json=dict(event_body, patient=second)).status_code == 422
        assert clinician.post(write, json=event_body).json()["revision"] == 1
        assert clinician.post(write, json=event_body).json()["revision"] == 1
        assert clinician.post(write, json=dict(event_body, value=100.)).status_code == 409
        def snapshot_body():
            return dict(cutoff=datetime.now(timezone.utc).isoformat(), settings={"indicator":"egfr"})
        old = snapshot_body()
        snapshot = prefix+"/snapshot"
        assert other.post(snapshot, json=old).status_code == 403
        assert clinician.post(snapshot.replace(pid, second), json=old).status_code == 404
        correction = dict(event_body, value=81., recorded="2025-01-02T00:00:00Z",
                          request_id=str(uuid4()), expected=1)
        assert clinician.post(write, json=correction).json()["revision"] == 2
        assert clinician.post(snapshot, json=snapshot_body()).json()["output"]["history"][0]["value"] == 81.
        withdrawal = dict(event_body, value=None, recorded="2025-01-03T00:00:00Z",
                          request_id=str(uuid4()), expected=2)
        assert clinician.post(write, json=withdrawal).json()["revision"] == 3
        assert clinician.get(encounters).json()[0]["revision"] == 3
        assert clinician.get(encounters, params={"cutoff":old["cutoff"]}).json()[0]["revision"] == 1
        assert other.get(write).status_code == patient.get(write).status_code == 403
        assert clinician.get(write.replace(pid, second)).status_code == 404
        assert [r["value"] for r in clinician.get(write).json()] == [None,81.,80.]
        assert [r["value"] for r in clinician.get(write, params={"before":3,"limit":1}).json()] == [81.]
        assert clinician.post(snapshot, json=snapshot_body()).json()["output"]["history"] == []
        assert clinician.post(snapshot, json=old).json()["output"]["history"][0]["value"] == 80.
        assert clinician.post(write, json=event_body).json()["revision"] == 1
        url = path+"simulation"
        assert TestClient(main.app).get(url).status_code == 401
        for client in (other, patient):
            assert client.get(url).status_code == 403
            assert client.post(url, json={"indicator":"egfr"}).status_code == 403
        for bad in ({"indicator":"stroke"}, {"horizon_days":366}, {"step_days":0},
                    {"slope_multiplier":1.6}, {"patient_id":second}, {"horizon_days":True}):
            assert clinician.post(url, json={"indicator":"egfr", **bad}).status_code == 422
        assert clinician.get(url+"?limit=51").status_code == 422
        for suffix, body in (("forecast", {}), ("indicator-forecast", {"indicator":"alt"})):
            for bad in ({"step_days":True}, {"horizon_days":"90"}, {"unexpected":1}):
                assert clinician.post(path+suffix, json={**body, **bad}).status_code == 422
            assert patient.post(path+suffix, json=body).status_code == 403
            assert other.post(path+suffix, json=body).status_code == 403
        assert clinician.post(url, json={"indicator":"alt"}).json()["status"] == "insufficient_data"
        populate(pid)
        assert clinician.post(path+"forecast", json={}).json()["status"] == "experimental"
        assert clinician.post(path+"indicator-forecast", json={"indicator":"alt"}).status_code == 200
        run = clinician.post(url, json={"indicator":"egfr","slope_multiplier":1.5}).json()
        assert run["output"]["direction"] == "lower"
        assert run["output"]["evidence"]["personal_baseline"]["prior_mean"] == 87
        saved = url+"/"+run["simulation_id"]
        assert clinician.get(saved).json() == run
        assert clinician.get(saved.replace(pid,second)).status_code == 404
        assert other.get(saved).status_code == 403
        assert patient.get(saved).status_code == 403
        assert clinician.get(url+"?limit=1&offset=1").json()[0]["status"] == "insufficient_data"
        assert clinician.get(url+"?indicator=egfr&order=asc").json()[0]["simulation_id"] == run["simulation_id"]
        with postgres_store.engine.connect() as conn:
            assert conn.execute(text("""SELECT count(*) FROM medtwin_access_audit WHERE patient_id=:p
                AND username=:u AND action LIKE 'POST %experimental-simulation' AND status=200"""),
                dict(p=pid,u=name)).scalar_one() == 2


def test_simulation_availability_and_replay():
    rows = readings()
    cutoff = rows[2].measured_at
    for row in rows:
        row.recorded_at = row.measured_at
    opts = Settings(indicator="egfr")
    result = simulate(rows, opts, cutoff=cutoff)
    assert result.status == "experimental"
    assert result.evidence.observed_span_days == 60
    assert result.evidence.longest_gap_days == 30
    assert result.evidence.horizon_exceeds_history
    assert result.excluded == result.evidence.unavailable_at_cutoff == 1
    assert not result.evidence.calibrated
    rows[3].value = 1
    assert simulate(rows[::-1], opts, cutoff=cutoff) == result
    rows[0].recorded_at = cutoff + timedelta(seconds=1)
    withheld = simulate(rows, opts, cutoff=cutoff)
    assert withheld.excluded == 2
    assert withheld.status == "insufficient_data" and not withheld.alternative.points
    with pytest.raises(ValueError):
        simulate(rows, opts, cutoff=cutoff.replace(tzinfo=None))


@pytest.mark.parametrize("indicator,unit", [("egfr", "mL/min/1.73m2"), ("glucose", "mg/dL")])
def test_personal_baseline_is_time_scoped(indicator, unit):
    rows = readings()
    for row in rows:
        row.recorded_at = row.measured_at
        row.vital_type = VitalType(indicator)
        row.unit = unit
    cfg = Settings(indicator=indicator)
    cutoff = rows[-1].measured_at
    clean = simulate(rows, cfg, cutoff=cutoff)
    base = clean.evidence.personal_baseline
    assert (base.prior_mean, base.prior_sd, base.latest_change) == (87, 3, -6)
    assert base.recent_three_mean == 84 and base.previous_gap_days == 30
    assert base.measurement_error is None and base.diagnostic_approval is False
    assert simulate(rows[:3], cfg, cutoff=cutoff).evidence.personal_baseline is None
    assert simulate(rows + rows, cfg, cutoff=cutoff).evidence.personal_baseline is None
    from dataclasses import replace
    bad = [replace(rows[0], value=True), replace(rows[0], unit="wrong"),
           replace(rows[1], recorded_at=rows[0].measured_at),
           replace(rows[1], recorded_at=cutoff+timedelta(days=1)),
           replace(rows[1], recorded_at=cutoff.replace(tzinfo=None))]
    replay = simulate(rows + bad, cfg, cutoff=cutoff)
    assert replay.evidence.invalid_measurements == 3
    assert replay.evidence.unavailable_at_cutoff == 2
    assert replay.evidence.personal_baseline == base
    assert replay.baseline == clean.baseline


def test_legacy_snapshot_has_unknown_cutoff():
    from app.twin_simulation import Result
    snapshot = simulate(readings(), Settings(indicator="egfr")).model_dump()
    snapshot.pop("evidence")
    assert Result.model_validate(snapshot).evidence is None

def test_elapsed_projection_and_absent_history():
    rows = readings()[:3]
    for row in rows:
        row.recorded_at = row.measured_at
    opts = Settings(indicator="egfr", horizon_days=90)
    cutoff = rows[-1].measured_at + timedelta(days=90)
    evidence = simulate(rows, opts, cutoff=cutoff).evidence
    assert evidence.days_since_reading == 90 and evidence.horizon_elapsed
    missing = simulate([], opts, cutoff=cutoff).evidence
    assert missing.days_since_reading is None and missing.horizon_elapsed is None


def test_snapshot_events_bound_to_patient_and_availability():
    from types import SimpleNamespace
    from fastapi import HTTPException
    from ai.digital_twin.models import ClinicalEvent, EventType, MedicationEvent
    from app.twin_simulation import snapshot_events

    now=datetime.now(timezone.utc)
    later=now+timedelta(days=1)
    med=MedicationEvent("fixture","1","oral","daily",EventType.MEDICATION_START,
                        started_at=now,stopped_at=later,recorded_at=now)
    chart=SimpleNamespace(patient=SimpleNamespace(patient_id="one",current_medications=[med]),
            clinical_events=[ClinicalEvent(occurred_at=now,recorded_at=later),
                             ClinicalEvent(occurred_at=later,recorded_at=now)])
    assert [r.category for r in snapshot_events(chart,"one",now)]==["medication_start"]
    with pytest.raises(HTTPException):
        snapshot_events(chart,"two",now)


def test_snapshot_sources_never_infer_modality_linkage():
    from app.twin_simulation import snapshot_sources, TimelineEntry
    result = simulate(readings(), Settings(indicator="egfr"))
    assert result.sources is None
    item = result.history[0]
    entries = [TimelineEntry(category="prediction", date=item.measured_at.date())]
    evidence = snapshot_sources([item, item], entries)
    assert evidence.measurement_days == 1
    assert evidence.research_events == 1 and evidence.medication_records == 0
    assert evidence.image_link == evidence.waveform_link == "unverified"
