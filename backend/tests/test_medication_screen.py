from datetime import date
from contextlib import ExitStack
from secrets import token_hex, token_urlsafe

import pytest
from conftest import test_client as workspace_client
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import text

from app import medication_screen as ms, workspace
from app.main import app
from app.postgres_store import migrate
from app.safety_fixtures import fixture
from app.seed_safety import seed
from backend.scripts.evaluate_medication_safety import cases, run, score

DAY = date(2026,12,15)


def check(*names, chart=None):
    return ms.screen(chart,[ms.Candidate(name=n) for n in names],DAY)


@pytest.mark.parametrize("name,expected", [
    ("Lipitor","atorvastatin"),("  LOSARTAN ","losartan"),("17767","amlodipine"),
    ("statin","ambiguous"),("amlodipin","unrecognized"),("999999999","unrecognized")])
def test_identity(name,expected):
    med = check(name)["medications"][0]
    assert (med["ingredient"] or med["status"]) == expected


@pytest.mark.parametrize("fields", [
    dict(name="1x"),dict(name="1234567890"),dict(name="<script>"),dict(name="x';drop"),
    dict(name="x",strength="1 pill"),dict(name="x",strength="0 mg"),
    dict(name="x",strength="1e9 mg"),dict(name="x",unknown="private")])
def test_bad_input(fields):
    with pytest.raises(ValidationError):
        ms.Candidate(**fields)


def test_pair_states():
    r = check("warfarin","Cozaar","lithium","unknown","statin")
    assert len(r["pairs"]) == 10
    assert r["pairs"][0]["status"] == "no_interaction_identified"
    assert r["pairs"][1]["status"] == "insufficient_information"
    assert r["pairs"][2]["status"] == "unrecognized_medication"
    assert r["pairs"][3]["status"] == "insufficient_information"
    assert r["pairs"][4]["status"] == "documented_interaction"
    assert all(p["severity"] is None for p in r["pairs"])
    assert "No synthetic" in " ".join(r["warnings"])
    assert check("Norvasc","amlodipine")["pairs"][0]["duplication"] == "duplicate_ingredient"
    assert check("Lipitor","simvastatin")["pairs"][0]["duplication"] == "same_class"


def test_attributes_and_bounds():
    meds = [ms.Candidate(name="amlodipine",strength="5 mg",route="oral",form="tablet"),
            ms.Candidate(name="warfarin",route="unknown")]
    r = ms.screen(None,meds,DAY)
    assert r["medications"][0]["product"] == "matches selected attributes"
    assert r["pairs"][0]["status"] == "insufficient_information"
    with pytest.raises(ValueError):
        check(*(["amlodipine"]*13))


def test_context():
    assert any(f["kind"]=="allergy_match" for f in check(chart=fixture("allergy"))["context"])
    assert "eGFR missing" in " ".join(check(chart=fixture("missing"))["warnings"])
    assert "Allergy history" in " ".join(check(chart=fixture("missing"))["warnings"])
    assert "eGFR stale" in " ".join(check(chart=fixture("stale"))["warnings"])
    chart = fixture("declining")
    last = max((p for p in chart.observations if p.code=="egfr"),key=lambda p:p.measured)
    last.value = 29
    assert check(chart=chart)["context"][0]["kind"] == "contraindication"
    last.value = 30
    assert check(chart=chart)["context"][0]["kind"] == "monitoring"
    last.quality = "conflicting"
    assert not check(chart=chart)["context"]


def test_invalid_evidence(monkeypatch,tmp_path):
    data = ms.reference(DAY)
    data["pairs"].append(dict(data["pairs"][0],category="negative"))
    with pytest.raises(ms.EvidenceUnavailable):
        ms.validate(data,DAY)
    with pytest.raises(ms.EvidenceUnavailable):
        ms.reference(date(2028,1,1))
    monkeypatch.setattr(ms,"FILE",tmp_path/"absent")
    with pytest.raises(ms.EvidenceUnavailable):
        check("amlodipine")


def test_denominators():
    s = score([("positive","abstain"),("positive","negative"),("negative","positive"),
               ("negative","negative"),("negative","abstain"),("positive","positive")])
    assert s["matrix"] == [[1,1,1],[1,1,1]]
    assert s["coverage"] == 4/6 and s["sensitivity"] == 1/3 and s["missed"] == 2
    assert s["precision"] == .5 and s["specificity"] == 1/3
    assert score([("positive","abstain")])["precision"] is None


def test_benchmark():
    dataset = cases()
    assert len(dataset) == 56
    a, b = [{r["evidence_reference"] for r in dataset if r["split"]==s and r["task"]=="ddi"}
            for s in ("development","held_out")]
    assert not a & b
    assert not (a|b) & {r["set_id"] for r in ms.reference(DAY)["sources"].values()}
    assert run("baseline")["held_out"]["ddi"]["all"]["matrix"] == [[3,0,21],[0,0,6]]
    first = run("v14")
    assert first == run("v14")
    assert first["held_out"]["ddi"]["all"]["matrix"] == [[18,0,6],[0,6,0]]


def test_migration(postgres_schema):
    migrate(postgres_schema)
    migrate(postgres_schema)
    with postgres_schema.connect() as c:
        assert c.exec_driver_sql("SELECT to_regclass('medtwin_medication_screen_history')").scalar_one()


@pytest.mark.skipif(not workspace.AUTH_ENABLED, reason="Authenticated PostgreSQL required")
def test_screen_isolation(monkeypatch,tmp_path):
    migrate()
    with ExitStack() as stack:
        def account(role):
            user, password = "med-"+token_hex(5),token_urlsafe(18)
            workspace.create_account(user,role,password)
            c = stack.enter_context(workspace_client(app,source="192.0.2.14",base_url="https://testserver"))
            assert c.post("/auth/login",json=dict(username=user,password=password)).is_success
            return user,c
        user, client = account("clinician_reviewer")
        owner, patient = account("patient")
        _, other = account("clinician_reviewer")
        pid = seed(user,owner)
        second = seed(user,account("patient")[0])
        url = f"/digital-twin/{pid}/experimental-medication-screen"
        payload = dict(additions=[dict(name="topiramate")])
        assert TestClient(app).get(url).status_code == 401
        for denied in (other,patient):
            assert denied.get(url).status_code == denied.post(url,json=payload).status_code == 403
        for bad in ([dict(name="<private-marker>")], [dict(name="a")]*500,
                    [{"name":"a","private-marker":"extra"}]):
            response = client.post(url,json=dict(additions=bad))
            assert response.status_code==422 and "private-marker" not in response.text
        before = client.get(url).json()
        preview = client.post(url,json=payload).json()
        assert not preview["analysis_id"]
        assert client.post(url,json=dict(**payload,expected="0"*64)).status_code==409
        assert not client.get(url).json()["history"]
        saved = client.post(url,json=dict(**payload,expected=preview["digest"])).json()
        detail = url+"/"+saved["analysis_id"]
        assert client.get(detail).json()["result"] == preview["result"]
        assert other.get(detail).status_code==403
        assert client.get(detail.replace(pid,second)).status_code==404
        after = client.get(url).json()
        assert len(after["history"])==1 and after["chart"]==before["chart"]
        with workspace.state_connection() as c:
            assert c.execute(text("""SELECT count(*) FROM medtwin_access_audit WHERE patient_id=:p
                AND username=:u AND action LIKE 'POST %experimental-medication-screen' AND status=200"""),
                dict(p=pid,u=user)).scalar_one() >= 2
        monkeypatch.setattr(ms,"FILE",tmp_path/"missing")
        assert client.post(url,json=payload).status_code==503
        assert client.get(url).json()["chart"] is None
        assert client.get(detail).status_code==200
