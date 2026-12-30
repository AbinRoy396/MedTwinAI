from datetime import datetime, timedelta, timezone

import pytest
from app.twin_replay import Revision, replay, Settings, VitalType
from app.twin_multidisease import INDICATORS
from app.twin_simulation import Result

NOW = datetime(2025, 6, 1, tzinfo=timezone.utc)


def test_journal_api_requires_session():
    from fastapi.testclient import TestClient
    from app.main import app
    url = "/digital-twin/p/experimental-encounters"
    with TestClient(app, base_url="https://testserver") as client:
        assert client.get(url).status_code == 401
        assert client.get(url+"/fake/revisions").status_code == 401
        assert client.get(url+"/fake/representation").status_code == 401
        for suffix in ("", "/fake/revisions", "/fake/snapshot"):
            assert client.post(url+suffix, json={}).status_code == 401


def test_experimental_workspace_routes_have_explicit_clinician_permissions():
    from app.main import app
    from app import patient_access, workspace

    protected = {
        (method, route.path)
        for route in app.routes
        if route.path.startswith("/digital-twin/{patient_id}/experimental-")
        for method in route.methods
        if method not in {"HEAD", "OPTIONS"}
    }
    assert protected <= workspace.CLINICIAN_ROUTES
    representation = (
        "GET", "/digital-twin/{patient_id}/experimental-encounters/"
        "{encounter_id}/representation"
    )
    assert representation in protected
    assert patient_access.grant_scope_for_request(*representation) == "records:read"


def test_all_mounted_patient_routes_require_a_session(monkeypatch):
    import asyncio
    from fastapi import HTTPException, Request
    from app.main import app
    from app import workspace

    monkeypatch.setattr(workspace, "AUTH_ENABLED", True)
    no_session = workspace.principal
    checked = set()
    for route in app.routes:
        if "{patient_id}" not in route.path:
            continue
        for method in route.methods - {"HEAD", "OPTIONS"}:
            scope = {
                "type": "http", "method": method, "scheme": "https",
                "path": route.path.replace("{patient_id}", "synthetic-p"),
                "server": ("testserver", 443), "client": ("127.0.0.1", 1000),
                "headers": [], "route": route,
                "path_params": {"patient_id": "synthetic-p"},
            }
            with pytest.raises(HTTPException) as rejected:
                asyncio.run(workspace.authorize(Request(scope)))
            assert rejected.value.status_code == 401, (method, route.path)
            monkeypatch.setattr(workspace, "principal", lambda _: {
                "username": "synthetic-researcher", "role": "researcher",
            })
            try:
                with pytest.raises(HTTPException) as rejected:
                    asyncio.run(workspace.authorize(Request(scope)))
                assert rejected.value.status_code == 403, (method, route.path)
            finally:
                monkeypatch.setattr(workspace, "principal", no_session)
            checked.add((method, route.path))
    assert len(checked) >= 50  # A removed route family must trigger review.


def test_receipt_rejects_inconsistent_lineage():
    from app.twin_provenance import journal_receipt

    row = data()[0]
    settings = [Settings(indicator="egfr")]
    for entries in (
        [(row.model_copy(update={"patient":"another"}), NOW)],
        [(row, NOW), (row, NOW)],
        [(row.model_copy(update={"value":None}), NOW)],
    ):
        with pytest.raises(ValueError):
            journal_receipt(row.patient, row.encounter, NOW, entries, settings, "test")


def test_journal_api_scope_and_atomic_audit(tmp_path, monkeypatch):
    from pathlib import Path
    from uuid import UUID, uuid4
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine, event
    from app import postgres_store, workspace
    from app.twin_journal_api import mount_journal

    db = create_engine("sqlite:///" + str(tmp_path/"streams.db"))
    @event.listens_for(db, "before_cursor_execute", retval=True)
    def uuid_adapter(connection, cursor, statement, params, context, many):
        return statement, tuple(str(p) if isinstance(p, UUID) else p for p in params)
    migrations = Path(__file__).parents[1]/"migrations"
    with db.begin() as conn:
        conn.exec_driver_sql((migrations/"019_twin_revisions.sql").read_text())
        for sql in (migrations/"020_twin_research_encounters.sql").read_text().replace(
                "clock_timestamp()", "CURRENT_TIMESTAMP").split(";"):
            if sql.strip():
                conn.exec_driver_sql(sql)
    monkeypatch.setattr(postgres_store, "workspace_transaction", lambda *_: db.begin())
    app = FastAPI()
    mount_journal(app, lambda *_: "synthetic")
    url = "/digital-twin/p/experimental-encounters"
    with TestClient(app) as client:
        create = {"request_id": str(uuid4())}
        stream = client.post(url, json=create).json()
        assert client.post(url, json=create).json() == stream
        prefix = url+"/"+stream["encounter_id"]
        write = prefix+"/revisions"
        assert client.get(url, params={"cutoff":NOW.isoformat()}).json() == []
        assert client.get(url, params={"limit":51}).status_code == 422
        assert client.get(url, params={"cutoff":"2025-01-01"}).status_code == 422
        assert client.get(url, params={"cutoff":"2999-01-01T00:00:00Z"}).status_code == 422
        assert client.get(url.replace("/p/", "/q/")).json() == []
        assert client.get(write.replace("/p/", "/q/")).status_code == 404
        assert client.get(write, params={"cutoff":NOW.isoformat()}).status_code == 404
        assert client.get(write).json() == []
        assert client.get(url).json()[0]["revision"] == 0
        row = dict(request_id=str(uuid4()), expected=0, source="fixture", reference="r",
                   indicator="egfr", unit="ml/min/1.73m2", value=90,
                   measured=NOW.isoformat(), recorded=NOW.isoformat())
        for change in (dict(expected=True), dict(value=True), dict(source=" "), dict(unit="mg"),
                       dict(indicator="stroke"), dict(patient="q"), dict(recorded="2020-01-01")):
            assert client.post(write, json={**row, **change}).status_code == 422
        assert client.post(write.replace("/p/", "/q/"), json=row).status_code == 404
        def refuse(*_):
            raise RuntimeError("audit unavailable")
        with monkeypatch.context() as patch:
            patch.setattr(workspace, "audit_mutation", refuse)
            with pytest.raises(RuntimeError, match="audit unavailable"):
                client.post(write, json=row)
        snapshot = prefix+"/snapshot"
        def current():
            payload = dict(settings={"indicator":"egfr"}, cutoff=datetime.now(timezone.utc).isoformat())
            return client.post(snapshot, json=payload).json()
        assert current()["revision"] == 0
        assert client.post(write, json=row).json()["revision"] == 1
        assert client.post(write, json=row).json()["revision"] == 1
        assert client.post(write, json=dict(row, value=91)).status_code == 409
        duplicate = dict(row, expected=1, recorded=(NOW+timedelta(days=1)).isoformat(),
                         request_id=str(uuid4()))
        assert client.post(write, json=duplicate).status_code == 409
        assert current()["output"]["history"][0]["value"] == 90
        encoded = client.get(prefix+"/representation")
        assert encoded.status_code == 200
        assert "no-store" in encoded.headers["cache-control"]
        assert encoded.json()["features"]["tabular"][0] == 90
        assert encoded.json()["feature_present"]["tabular"][0] is True
        assert encoded.json()["present"]["medication"] is False
        assert encoded.json()["present"]["history"] is False
        assert encoded.json()["fusion_available"] is False
        assert encoded.json()["diagnostic_approval"] is False
        assert client.get((prefix+"/representation").replace("/p/", "/q/")).status_code == 404
        db.dispose()
        result = client.get(url)
        assert "no-store" in result.headers["cache-control"]
        assert result.json()[0]["encounter_id"] == stream["encounter_id"]
        assert result.json()[0]["revision"] == 1
        assert client.get(url, params={"offset":1}).json() == []
        before = client.get(write).json()[0]
        original_request = {"settings":{"indicator":"egfr"}, "cutoff":before["accepted_at"], "through_revision":1}
        original_snapshot = client.post(snapshot, json=original_request)
        assert original_snapshot.status_code == 200
        assert "no-store" in original_snapshot.headers["cache-control"]
        assert before["reference"] == "r" and before["value"] == 90
        assert not {"patient","encounter","username","request_id"} & before.keys()
        assert client.post(write, json=dict(duplicate, value=80)).status_code == 200
        withdrawn = dict(row, expected=2, recorded=(NOW+timedelta(days=2)).isoformat(),
                         request_id=str(uuid4()), value=None)
        assert client.post(write, json=withdrawn).status_code == 200
        assert client.get(write, params={"limit":1}).json()[0]["value"] is None
        assert [r["revision"] for r in client.get(write, params={"before":3}).json()] == [2,1]
        cutoff={"cutoff":before["accepted_at"]}
        assert client.get(write, params=cutoff).json() == [before]
        old_encoded = client.get(prefix+"/representation", params=cutoff).json()
        assert old_encoded["features"]["tabular"][0] == 90
        assert old_encoded["revision"] == 1
        assert client.get(prefix+"/representation").json()["present"]["tabular"] is False
        assert client.get(url, params=cutoff).json()[0]["revision"] == 1
        assert current()["output"]["history"] == []
        assert client.post(snapshot, json=original_request).json() == original_snapshot.json()
        old = original_snapshot.json()["provenance"]
        assert old["revision_count"] == 1 and len(old["journal_sha256"]) == 64
        assert current()["provenance"]["journal_sha256"] != old["journal_sha256"]
        evidence = client.get(prefix+"/evidence")
        assert evidence.status_code == 200 and "no-store" in evidence.headers["cache-control"]
        assert evidence.json()["withdrawn"] == 1 and evidence.json()["modalities"]["lab"]["count"] == 0
        historic = client.get(prefix+"/evidence", params={"cutoff":before["accepted_at"],"through_revision":1})
        assert historic.status_code == 200 and historic.json()["modalities"]["lab"]["count"] == 1
        assert not historic.json()["present"]["image"] and not historic.json()["fusion_available"]
        assert client.get((prefix+"/evidence").replace("/p/","/q/")).status_code == 404
        comparisons = client.post(snapshot, json={"settings": {"indicator": "egfr"},
            "cutoff": before["accepted_at"], "through_revision": 1, "multipliers": [.75, 1.25]})
        assert comparisons.status_code == 200
        assert comparisons.json()["revision"] == 1
        assert comparisons.json()["provenance"]["journal_sha256"] == old["journal_sha256"]
        assert comparisons.json()["provenance"]["configuration_sha256"] != old["configuration_sha256"]
        assert [r["multiplier"] for r in comparisons.json()["comparisons"]] == [.75, 1.25]
        assert all(r["projection"]["points"] == [] for r in comparisons.json()["comparisons"])
        assert client.post(snapshot, json={"settings": {"indicator": "egfr"},
            "cutoff": before["accepted_at"], "multipliers": [.75, .75]}).status_code == 422
        with db.begin() as conn:
            conn.exec_driver_sql("UPDATE medtwin_twin_revisions SET payload='{}' WHERE revision=1")
        assert client.get(write).status_code == 409
    db.dispose()


def test_durable_revisions(tmp_path, monkeypatch):
    from pathlib import Path
    from sqlalchemy import create_engine
    from app import postgres_store
    from app.twin_replay import RevisionJournal
    db = create_engine("sqlite:///" + str(tmp_path/"journal.db"))
    migration = Path(__file__).parents[1]/"migrations"/"019_twin_revisions.sql"
    with db.begin() as conn:
        conn.exec_driver_sql(migration.read_text())
        conn.exec_driver_sql("ALTER TABLE medtwin_twin_revisions ADD COLUMN request_id uuid")
    monkeypatch.setattr(postgres_store, "workspace_transaction", lambda *_: db.begin())
    def journal():
        return RevisionJournal("p", "e", authorize=lambda *_: "fixture")
    opts = Settings(indicator="egfr")
    rows = data()
    for n, row in enumerate(rows):
        assert journal().append(row, expected=n) == n+1
    stamp = datetime.now(timezone.utc)
    db.dispose()
    assert journal().snapshot(stamp, opts)[0] == 4
    encoded = journal().representation_snapshot(stamp)
    assert encoded["revision"] == 4
    assert encoded["present"]["longitudinal"] is True
    assert encoded["features"]["longitudinal"] == [4., 90., 13.]
    assert encoded["features"]["tabular"][0] == 13.
    assert encoded["present"]["medication"] is False
    with pytest.raises(ValueError, match="duplicate"):
        journal().append(rows[-1], expected=4)
    with pytest.raises(ValueError, match="stale"):
        journal().append(rows[-1], expected=3)
    with pytest.raises(PermissionError):
        RevisionJournal("p", "e", authorize=lambda *_: False).snapshot(stamp, opts)
    with pytest.raises(PermissionError):
        RevisionJournal("p", "e", authorize=lambda *_: False).representation_snapshot(stamp)
    change = rows[-1].model_copy(update={"value": None, "recorded": NOW+timedelta(days=2)})
    assert journal().append(change, expected=4) == 5
    assert len(journal().snapshot(datetime.now(timezone.utc), opts)[1].history) == 3
    after_withdrawal = journal().representation_snapshot(datetime.now(timezone.utc))
    assert after_withdrawal["features"]["longitudinal"] == [3., 60., 12.]
    assert after_withdrawal["features"]["tabular"][0] == 12.
    assert journal().representation_snapshot(stamp, through_revision=4)["features"]["tabular"][0] == 13.
    assert len(journal().snapshot(stamp, opts, through_revision=4)[1].history) == 4
    revision, comparisons = journal().snapshot_many(
        stamp, [opts.model_copy(update={"slope_multiplier": m}) for m in (.75, 1., 1.25)],
        through_revision=4)
    assert revision == 4 and all(result.baseline == comparisons[0].baseline for result in comparisons)
    assert comparisons[0].difference < comparisons[1].difference < comparisons[2].difference
    with pytest.raises(ValueError, match="scenario count"):
        journal().snapshot_many(stamp, [])
    collision = rows[-2].model_copy(update={"reference": "same-day",
                                            "recorded": NOW+timedelta(days=3), "value": 99.})
    assert journal().append(collision, expected=5) == 6
    ambiguous = journal().representation_snapshot(datetime.now(timezone.utc))
    assert ambiguous["present"]["tabular"] is False
    assert ambiguous["present"]["longitudinal"] is False


def data(key="egfr"):
    unit = "ml/min/1.73m2" if key == "egfr" else INDICATORS[key]["units"][0]
    return [Revision(patient="p", encounter="e", source="fixture", reference=str(i),
                     measured=NOW-timedelta(days=90-30*i), recorded=NOW,
                     indicator=VitalType(key), unit=unit, value=10+i) for i in range(4)]


def run(rows, day=0, key="egfr"):
    return replay("p", "e", NOW+timedelta(days=day),
                  Settings(indicator=key, slope_multiplier=1.5, horizon_days=120),
                  authorize=lambda *_: True, load=lambda *_: rows)


@pytest.mark.parametrize("key", ["egfr", *INDICATORS])
def test_sensitivity(key):
    rows = data(key)
    r = run(rows, key=key)
    base = r.evidence.personal_baseline
    assert base.prior_median == base.prior_mean == 11 and base.prior_sd == 1
    assert base.latest_change == 2 and base.previous_gap_days == 30
    assert (base.prior_min, base.prior_max, base.prior_mad) == (10, 12, 1)
    assert base.prior_slope_per_day == pytest.approx(1/30)
    assert base.recent_three_sd == base.previous_change == base.intervals_per_30_days == 1
    assert base.latest_rate_per_day == pytest.approx(1/30)
    assert base.previous_change_percent == pytest.approx(100/12)
    assert base.baseline_change_percent == pytest.approx(200/11)
    assert base.outside_prior_range
    for a, b, percent in zip(r.baseline.points, r.alternative.points, r.explanation.relative_percent, strict=True):
        assert percent == round((b.estimate-a.estimate)*100/a.estimate, 2)
    assert r.explanation.differences[-1] == r.difference
    assert r.explanation.beyond_history == [False, False, False, True]
    assert r.explanation.compared_days == [30, 60, 90, 120]
    assert r.explanation.causal is False and not r.explanation.calibrated
    assert r == run(reversed(rows), key=key)
    assert Result.model_validate_json(r.model_dump_json()) == r
    assert Result.model_validate(r.model_dump(exclude={"explanation"})).explanation is None


def test_delayed_revision_and_withdrawal():
    rows = data()
    changes = [Revision(**{**rows[-1].model_dump(), "value": v, "recorded": NOW+timedelta(days=i)})
               for i, v in [(1, 180), (2, None)]]
    stream = rows + changes + rows
    assert run(stream) == run(rows)
    assert run(reversed(stream), 1).history[-1].value == 180
    assert len(run(stream, 2).history) == 3
    assert run([], 2).explanation.missing_evidence
    assert run(rows[:2]).explanation.differences == []


def test_irregular_baseline_and_zero_denominator():
    rows = data()
    readings = [r.model_copy(update={"value": float(90-30*i)}) for i, r in enumerate(rows)]
    result = run(readings)
    assert result.baseline.points[-1].estimate == 0
    assert result.explanation.relative_percent[-1] is None
    rows[-1] = rows[-1].model_copy(update={"measured": NOW-timedelta(days=15), "value": 150.})
    b = run(rows).evidence.personal_baseline
    assert b.prior_max == 12
    assert b.latest_rate_per_day == pytest.approx(138/15)
    assert b.intervals_per_30_days == pytest.approx(90/75)
    flat = run([r.model_copy(update={"value":0.}) for r in rows]).evidence.personal_baseline
    assert flat.previous_change_percent is None and flat.baseline_change_percent is None
    assert flat.outside_prior_range is False


def test_ambiguous_and_unauthorized():
    rows = data()
    with pytest.raises(PermissionError):
        replay("p", "e", NOW, Settings(indicator="egfr"), authorize=lambda *_: False,
               load=lambda *_: pytest.fail("premature read"))
    for update in ({"patient": "other"}, {"encounter": "other"}, {"value": 91}):
        with pytest.raises(ValueError):
            run(rows + [Revision(**{**rows[0].model_dump(), **update})])


def test_clipped_and_bad_dates():
    rows = data("oxygen_saturation")
    high = [Revision(**{**r.model_dump(), "value": 60+12*i}) for i, r in enumerate(rows)]
    assert run(high, key="oxygen_saturation").alternative.points[-1].clipped
    for update in ({"value": True}, {"value": float("inf")}, {"source": " "},
                   {"recorded": NOW-timedelta(days=120)}, {"measured": NOW.replace(tzinfo=None)}):
        with pytest.raises(ValueError):
            Revision(**{**rows[0].model_dump(), **update})


def test_concurrent_revision_ingestion():
    from concurrent.futures import ThreadPoolExecutor
    from app.twin_replay import RevisionBuffer

    buffer = RevisionBuffer("p", "e")
    rows = data()
    cfg = Settings(indicator="egfr", slope_multiplier=1.5, horizon_days=120)
    correction = Revision(**{**rows[1].model_dump(), "recorded": NOW+timedelta(days=1), "value": 19})
    with pytest.raises(PermissionError):
        buffer.append(rows[0], authorize=lambda *_: False)
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda row: buffer.append(row, authorize=lambda *_: True),
                      ([correction] + rows[::-1])*30))
    for d in (0, 1):
        assert buffer.snapshot(NOW+timedelta(days=d), cfg, authorize=lambda *_: True) == run(rows+[correction], d)
    with pytest.raises(PermissionError):
        buffer.snapshot(NOW, cfg, authorize=lambda *_: False)
    with pytest.raises(ValueError):
        buffer.append(Revision(**{**rows[0].model_dump(), "value": 7}), authorize=lambda *_: True)


def test_deterministic_settings_mutations():
    from random import Random
    from pydantic import ValidationError

    rng = Random(812)
    for _ in range(500):
        field = rng.choice(["step_days", "horizon_days", "slope_multiplier"])
        bad = rng.choice([None, False, True, "1", {}, [], -rng.randrange(1, 10**6),
                          rng.randrange(366, 10**8), float("nan"), float("inf")])
        with pytest.raises(ValidationError):
            Settings.model_validate({"indicator": "egfr", field: bad})


@pytest.mark.parametrize("key", ["egfr", *INDICATORS])
def test_invalid_measurements_and_conflicting_dates(key):
    rows = data(key)
    wrong = [Revision(**{**rows[-1].model_dump(), "reference": "bad", **update})
             for update in ({"unit": "unknown"}, {"value": -1}, {"value": 9999})]
    for item in wrong:
        result = run(rows + [item], key=key)
        assert result.evidence.invalid_measurements == 1
        assert result.baseline == run(rows, key=key).baseline
    collision = Revision(**{**rows[-1].model_dump(), "reference": "other", "value": 12})
    assert run(rows + [collision], key=key).status == "insufficient_data"


def test_quality_only_counts_available_sources():
    from ai.digital_twin.models import VitalSign
    from app.twin_simulation import simulate

    def reading(value, source, unit="mg/dL", recorded=NOW):
        return VitalSign(VitalType.GLUCOSE, value, unit, NOW, source=source, recorded_at=recorded)

    rows = [reading(90, "private-name"), reading(95, "manual"), reading(60, "", ""),
            reading(101, "future", recorded=NOW+timedelta(days=2))]
    out = simulate(rows, Settings(indicator="glucose"), cutoff=NOW)
    quality = out.evidence.quality
    assert quality.available_sources == 2
    assert quality.unknown_source_count == quality.missing_units == 1
    assert quality.repeated_utc_dates == quality.conflicting_utc_dates == 1
    assert "private-name" not in out.model_dump_json()
    assert out.status == "insufficient_data"
