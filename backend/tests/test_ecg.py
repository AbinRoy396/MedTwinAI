import base64
from contextlib import ExitStack
from secrets import token_hex, token_urlsafe

from fastapi.testclient import TestClient
import numpy as np
import pytest
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app import patient_access, workspace
from app.database import engine
from app.ecg_signal import Upload, analyze, decode, preview, synthetic
from app.ecg_api import ReviewInput
from app.main import app
from app.postgres_store import migrate
from app.seed_safety import seed

DEMO = dict(format="synthetic", recorded_at="2025-06-01T10:00:00Z", lead="II", sampling_hz=250, unit="mV")


def test_ecg_review_routes_are_explicitly_authorized_and_scoped():
    base = "/digital-twin/{patient_id}/experimental-ecg/{analysis_id}/reviews"
    assert ("GET", base) in workspace.CLINICIAN_ROUTES
    assert ("POST", base) in workspace.CLINICIAN_ROUTES
    assert patient_access.grant_scope_for_request("GET", base) == "records:read"
    assert patient_access.grant_scope_for_request("POST", base) == "clinical_records:amend"


def csv_payload():
    x, _ = synthetic(250, 10)
    data = "sample,value\n" + "\n".join(f"{i},{v:.6f}" for i,v in enumerate(x))
    return {**DEMO, "format":"csv", "waveform_b64":base64.b64encode(data.encode()).decode()}


def wfdb_payload():
    x, _ = synthetic(250, 10)
    raw = np.rint(x*1000).astype("<i2")
    checksum = (int(raw.sum())+32768)%65536-32768
    header = f"test 1 250 2500\ntest.dat 16 1000(0)/mV 16 0 {raw[0]} {checksum} 0 II"
    return {**DEMO, "format":"wfdb", "header":header, "waveform_b64":base64.b64encode(raw).decode()}


@pytest.mark.parametrize("fs", [125, 200, 250, 360, 500])
def test_known_peaks(fs):
    x, true = synthetic(fs, 65)
    result = analyze(x, fs)
    assert np.max(abs(true-result["peaks"])) <= .02*fs
    assert abs(result["measurements"]["rate_bpm"]-75) < 1
    assert result["measurements"]["rmssd_ms"] is not None
    assert len(preview(x,result["peaks"])) <= 4100


@pytest.mark.parametrize("x", [np.zeros(2500), np.random.default_rng(9).normal(0,.2,2500),
                               np.full(2500,np.nan), np.sin(np.arange(2500)*2*np.pi*50/250)])
def test_quality_abstention(x):
    result = analyze(x, 250)
    assert result["measurements"] is None and not result["peaks"]


@pytest.mark.parametrize("fs", [125, 250, 360, 500])
def test_clipped_signal(fs):
    x, _ = synthetic(fs)
    for polarity in (1, -1):
        result = analyze(polarity*x.clip(-.25, .25), fs)
        assert "clipping" in result["reason"] and result["measurements"] is None


def test_invalid_utc_conversion():
    with pytest.raises(ValidationError):
        Upload(**{**DEMO, "recorded_at": "0001-01-01T00:00:00+10:00"})


def test_segment_loss():
    x, _ = synthetic(250)
    x[1000:1250] = 0
    assert analyze(x,250)["quality"] == "insufficient"


@pytest.mark.parametrize("frequency,reason", [(.2,"wander"), (50,"power-line"),
                                               (60,"power-line"), (42,"noise")])
def test_interference_abstains(frequency,reason):
    x,_ = synthetic(250,10)
    x += .7*np.sin(2*np.pi*frequency*np.arange(len(x))/250)
    result = analyze(x,250)
    assert reason in result["reason"]
    assert not result["peaks"] and result["measurements"] is None


def test_motion_gain_and_lead_loss():
    from ai.ecg_quality import quality_issue
    x,_ = synthetic(250,10)
    assert analyze(1.2*x,250)["quality"] == "usable"
    assert analyze(.01*x,250)["measurements"] is None
    assert quality_issue(np.tile(x,(11,1)),250,12)
    x[500:750] *= 8
    assert analyze(x,250)["measurements"] is None


def test_ecg_migration(postgres_schema):
    migrate(postgres_schema)
    migrate(postgres_schema)
    with postgres_schema.begin() as conn:
        assert conn.exec_driver_sql("SELECT to_regclass('medtwin_ecg_history')").scalar_one()
        with pytest.raises(IntegrityError), conn.begin_nested():
            conn.exec_driver_sql("""INSERT INTO medtwin_ecg_analyses
                (analysis_id,patient_id,requested_by,recorded_at,source_format,sampling_hz,
                 sample_count,lead,input_unit,version,result)
                VALUES (gen_random_uuid(),'missing','missing',now(),'csv',250,2500,'II','mV','test',
                  '{"quality":"insufficient","measurements":null,"classification":{},"method":"test",
                    "limitations":"test","preview":[]}')""")


@pytest.mark.parametrize("change", [dict(sampling_hz=0),dict(sampling_hz=501),dict(sampling_hz="250"),
    dict(lead="unknown"),dict(format="pdf"),dict(unit="V"),dict(recorded_at="2050-01-01T00:00:00Z"),
    dict(recorded_at="2025-01-01"),dict(header="unexpected"),dict(extra=1),dict(waveform_b64="x"*2000001)])
def test_metadata(change):
    with pytest.raises(ValidationError):
        Upload(**{**DEMO, **change})


def test_file_formats():
    expected, _ = synthetic(250,10)
    for payload in (csv_payload(), wfdb_payload()):
        actual = decode(Upload(**payload))
        assert np.max(abs(actual-expected)) < .001
        assert analyze(actual,250)["measurements"]["sd_rr_ms"] is None
    wf = wfdb_payload()
    for source, replacement in [("test.dat","../test.dat"),("1 250","2 250"),(" 16 "," 212 "),
                                ("mV","uV"),("2500","5000"),("1000(","0(")]:
        with pytest.raises(ValueError):
            decode(Upload(**{**wf,"header":wf["header"].replace(source,replacement)}))
    payload = csv_payload()
    raw = base64.b64decode(payload["waveform_b64"])
    for bad in (b"%PDF-1.4", b"\xff",raw.replace(b"\n5,",b"\n6,"),
                raw.replace(b"\n5,",b"\n5,nan"),raw+b"\n\n",b"sample,value\n0,1"):
        with pytest.raises(ValueError):
            decode(Upload(**{**payload,"waveform_b64":base64.b64encode(bad).decode()}))


@pytest.mark.skipif(not workspace.AUTH_ENABLED, reason="Requires authenticated PostgreSQL")
def test_ecg_permissions_and_storage():
    with ExitStack() as stack:
        def login(role):
            name, password = "ecg-"+token_hex(6), token_urlsafe(22)
            workspace.create_account(name,role,password)
            client = stack.enter_context(TestClient(app, base_url="https://testserver"))
            assert client.post("/auth/login",json=dict(username=name,password=password)).status_code == 200
            return name, client
        reviewer, client = login("clinician_reviewer")
        owner, patient = login("patient")
        _, other = login("clinician_reviewer")
        pid = seed(reviewer,owner)
        pid2 = seed(reviewer,login("patient")[0])
        url = f"/digital-twin/{pid}/experimental-ecg"
        assert TestClient(app).get(url).status_code == 401
        for denied in (patient,other):
            assert denied.post(url,json=DEMO).status_code == 403
            assert denied.get(url).status_code == 403
        bad = client.post(url,json={**csv_payload(),"waveform_b64":"private-marker!"})
        assert bad.status_code == 422 and "private-marker" not in bad.text
        for body in (DEMO, csv_payload(), wfdb_payload()):
            created = client.post(url,json=body)
            assert created.status_code == 201
            data = created.json()
            assert "waveform_b64" not in created.text and "requested_by" not in created.text
            assert data["result"]["measurements"]["rate_bpm"] == 75
            saved = url+"/"+data["analysis_id"]
            assert client.get(saved).json() == data
            assert client.get(saved+"/classification").json()["status"] == "withheld"
            assert client.get(saved+"/reviews").json() == []
            assert other.get(saved+"/reviews").status_code == 403
            assert patient.post(saved+"/reviews",json={"disposition":"reviewed","notes":"Not authorized"}).status_code == 403
            assert client.post(saved+"/reviews",json={"disposition":"reviewed","notes":""}).status_code == 422
            review = client.post(saved+"/reviews",json={
                "disposition":"reviewed","notes":"Measurements inspected; diagnosis withheld."})
            assert review.status_code == 201
            assert review.json()["reviewed_by"] == reviewer
            assert review.json()["purpose"] == "research_annotation"
            assert review.json()["diagnostic_approval"] is False
            assert client.get(saved+"/reviews?offset=1").json() == []
            assert review.json()["disposition"] == "reviewed"
            assert len(client.get(saved+"/reviews").json()) == 1
            assert client.post(saved.replace(pid,pid2)+"/reviews",json={
                "disposition":"reviewed","notes":"Wrong patient"}).status_code == 404
            assert other.get(saved+"/reviews").status_code == 403

            assert client.get(saved.replace(pid,pid2)).status_code == 404
            assert other.get(saved).status_code == 403
        assert len(client.get(url+"?limit=2&offset=1").json()) == 2
        assert client.get(url+"?limit=51").status_code == 422
        flat = csv_payload()
        flat["waveform_b64"] = base64.b64encode(
            ("sample,value\n"+"".join(f"{i},0\n" for i in range(2500))).encode()
        ).decode()
        poor = client.post(url,json=flat).json()
        assert poor["result"]["quality"] == "insufficient"
        route = url+"/"+poor["analysis_id"]+"/reviews"
        assert client.post(route,json={"disposition":"reviewed","notes":"Invalid"}).status_code == 422
        assert client.post(route,json={"disposition":"uninterpretable","notes":"Flat signal"}).status_code == 201
        assert client.get(route.removesuffix("reviews")+"classification").json()["status"] == "withheld"
        with engine.connect() as conn:
            for statement in ("UPDATE medtwin_ecg_reviews SET notes='edited'", "DELETE FROM medtwin_ecg_reviews"):
                with pytest.raises(IntegrityError), conn.begin_nested():
                    conn.execute(text(statement+" WHERE review_id=:id"),dict(id=review.json()["review_id"]))
            with pytest.raises(IntegrityError), conn.begin_nested():
                conn.execute(text("""INSERT INTO medtwin_ecg_reviews
                    SELECT gen_random_uuid(),:other,analysis_id,reviewed_by,disposition,notes,created_at
                    FROM medtwin_ecg_reviews WHERE review_id=:id"""),
                    dict(other=pid2,id=review.json()["review_id"]))
            assert conn.execute(text("""SELECT count(*) FROM medtwin_access_audit WHERE patient_id=:p
                AND username=:u AND action LIKE 'POST %experimental-ecg%/reviews' AND status=201"""),
                dict(p=pid,u=reviewer)).scalar_one() == 4
            assert conn.execute(text("""SELECT count(*) FROM medtwin_access_audit WHERE patient_id=:p
                AND username=:u AND action LIKE 'POST %experimental-ecg' AND status=201"""),
                dict(p=pid,u=reviewer)).scalar_one() == 4


@pytest.mark.parametrize("payload", [
    {"disposition":"approved","notes":"No AI validation"},
    {"disposition":"reviewed","notes":"Rejected","diagnostic_approval":True},
    {"disposition":"reviewed","notes":"   "},
    {"disposition":"reviewed","notes":"x"*2001},
    {"disposition":"reviewed","notes":"okay","diagnosis":"normal"},
])
def test_ecg_review_input_rejects_unsupported_or_empty_annotations(payload):
    with pytest.raises(ValidationError):
        ReviewInput.model_validate(payload)


def test_ecg_review_input_accepts_supported_disposition():
    for disposition in ("reviewed","needs_follow_up","uninterpretable"):
        assert ReviewInput.model_validate({
            "disposition":disposition,"notes":"Measurement reviewed, no diagnosis."
        }).disposition == disposition
