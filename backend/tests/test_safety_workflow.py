from secrets import token_hex, token_urlsafe
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from statistics import median
from time import perf_counter

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app import workspace
from app.database import engine
from app.main import app
from app.seed_safety import seed


@pytest.fixture
def sessions():
    # Keep one event loop per actor, including the repeated latency measurements.
    with ExitStack() as stack:
        yield stack


@pytest.mark.skipif(not workspace.AUTH_ENABLED, reason="Requires migrated synthetic PostgreSQL workspace")
def test_synthetic_review(monkeypatch, sessions):
    password = token_urlsafe(24)

    def account(role):
        name = "fixture-" + token_hex(6)
        workspace.create_account(name, role, password)
        client = sessions.enter_context(TestClient(app, base_url="https://testserver"))
        assert client.post("/auth/login", json=dict(username=name, password=password)).status_code == 200
        return name, client

    reviewer, client = account("clinician_reviewer")
    owner, patient = account("patient")
    _, other = account("clinician_reviewer")
    pid = seed(reviewer, owner)
    path = f"/patients/{pid}/safety"
    assert TestClient(app).get(path).status_code == 401
    assert other.get(path).status_code in (403, 404)
    assert patient.get(path).json()["alerts"] == []
    assert client.get(f"/digital-twin/{pid}").status_code == 200
    prediction = client.post("/predict/diabetes", json={
        "patient_id": pid, "pregnancies": 0, "glucose": 148, "blood_pressure": 72,
        "skin_thickness": 35, "insulin": 0, "bmi": 33.6, "diabetes_pedigree": 0.627, "age": 56,
    })
    assert prediction.status_code == 200
    report = client.get(path).json()
    assert report["predictions"][0]["model_status"] == "candidate_unvalidated"
    assert report["predictions"][0]["model_version"]
    elapsed = []
    for _ in range(20):
        start = perf_counter()
        assert client.get(path).status_code == 200
        elapsed.append(1000 * (perf_counter() - start))
    print(f"Synthetic GET safety (TestClient, ms) p50={median(elapsed):.1f} p95={sorted(elapsed)[18]:.1f}")
    alert = next(a for a in report["alerts"] if a["finding"]["alert_type"] == "renal_review")
    payload = dict(alert_id=alert["alert_id"], revision=0, decision="reviewed", reason="Check updated results")
    assert patient.post(path + "/reviews", json=payload).status_code == 403
    assert client.post(path + "/reviews", json=dict(payload, reason=" ")).status_code == 422
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(lambda _: client.post(path + "/reviews", json=payload), range(2)))
    assert sorted(r.status_code for r in responses) == [200, 409]
    assert client.post(path + "/reviews", json=payload).status_code == 409
    released = patient.get(path).json()["alerts"]
    assert len(released) == 1 and released[0]["history"] == []
    for revision, decision in enumerate(("acknowledged", "further_assessment", "dismissed"), 1):
        response = client.post(path + "/reviews", json=dict(payload, revision=revision, decision=decision))
        assert response.status_code == 200
        current = next(a for a in response.json()["alerts"] if a["alert_id"] == alert["alert_id"])
        assert current["decision"] == decision and len(current["history"]) == revision + 1
        assert patient.get(path).json()["alerts"] == []
    assert client.post(path + "/entries", json={"recorded_name": "topiramate"}).status_code == 200
    assert patient.get(path).json()["alerts"] == []
    assert client.post(path + "/reviews", json=dict(payload, revision=4)).status_code == 409
    assert client.post(path + "/entries", json={"symptom": "nausea", "onset_day": "2026-04-30"}).status_code == 200
    assert client.post(path + "/entries", json={"symptom": "nausea", "onset_day": "2031-07-20"}).status_code == 422
    lab = dict(code="uacr", measured="2026-05-01", unit="mg/g", value=14, quality="verified")
    assert patient.post(path + "/entries", json=lab).status_code == 403
    assert client.post(path + "/entries", json=dict(lab, unit="wrong")).status_code == 422
    updated = client.post(path + "/entries", json=lab).json()
    assert updated["trend_quality"]["uacr"] == "single"
    assert len(updated["review_log"]) == 4 and not updated["review_log"][0]["current_snapshot"]
    assert patient.get(path).json()["review_log"] == []
    assert patient.get("/medications/search?q=losartan").status_code == 403
    assert patient.post("/drugs/dosage/adjust", json={}).status_code == 403
    assert patient.get("/drugs/conditions/diabetes/recommendations").status_code == 403
    assert client.post("/drugs/dosage/adjust", json={}).status_code == 403
    assert other.post(path+"/entries", json=lab).status_code == 403
    from app import safety_review
    from app.safety_store import EvidenceUnavailable

    def unavailable(_):
        raise EvidenceUnavailable("synthetic private marker")

    with monkeypatch.context() as patch:
        patch.setattr(safety_review, "require_reference", unavailable)
        response = client.post(path+"/entries", json={"symptom": "synthetic private marker"})
        assert response.status_code == 503 and "private marker" not in response.text
    assert "private marker" not in client.get(path).text
    with engine.connect() as conn:
        with pytest.raises(DBAPIError), conn.begin_nested():
            conn.execute(text("UPDATE medtwin_clinician_reviews SET reason='changed' WHERE patient_id=:p"), dict(p=pid))
        with pytest.raises(DBAPIError), conn.begin_nested():
            conn.execute(text("DELETE FROM medtwin_clinician_reviews WHERE patient_id=:p"), dict(p=pid))
        assert conn.execute(text("SELECT count(*) FROM medtwin_clinician_reviews WHERE patient_id=:p"), dict(p=pid)).scalar() == 4
        assert conn.execute(text("""SELECT count(*) FROM medtwin_access_audit WHERE patient_id=:p
            AND username=:actor AND status=200 AND action='POST /patients/{patient_id}/safety/reviews'"""),
            dict(p=pid, actor=reviewer)).scalar() == 4
