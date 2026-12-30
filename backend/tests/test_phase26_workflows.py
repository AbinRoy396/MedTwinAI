"""Exercise Phase 26 routes against a disposable authenticated PostgreSQL schema."""
import os
from uuid import uuid4

from fastapi import Depends, FastAPI
import pytest

from ai.research_inputs import CONTRACTS, LEADS
from ai.research_worker import predict
from app import workspace
from app.clinical_publication_postgres import PostgresClinicalPublication
from app.local_document_workflow import mount_workflow
from app.research_routes import ResearchModels, build_research_router
from conftest import test_client as loopback_client
from scripts.phase19_ocr import fixture
from test_document_postgres import PATIENT, SESSION, postgres_docs


def synthetic_inputs(task):
    if task == "ckd":
        values = [55, 80, 1.02, 0, 0, 0, 0, 0, 0, 100, 40, 1.1, 139, 4.2, 13, 44, 8000, 4.8, 0, 0, 0, 1, 0, 0]
        return dict(zip(CONTRACTS["phase22-ckd-extratrees"][3], values))
    if task == "diabetes_529":
        return {"age": 45, "gender": "female",
                **{key: "no" for key in CONTRACTS["phase22-diabetes-529-extratrees"][3][2:]}}
    if task == "liver":
        return dict(zip(CONTRACTS["phase22-ilpd-extratrees"][3], [52, 0, .8, .2, 110, 25, 28, 7., 4., 1.2]))
    if task == "ecg":
        return {"sampling_hz": 100, "unit": "mV", "lead_order": list(LEADS), "leads": [[.1]*1000 for _ in LEADS]}
    if task == "cxr":
        return {"pixels": [128]*784}
    if task == "sepsis_research_v1":
        return {"age": 55, "hours": [{"hour": 1, "HR": 80, "O2Sat": 98, "Temp": 37, "SBP": 120, "MAP": 80,
                                      "Resp": 16, "WBC": None, "Lactate": None}]}
    return {"RIDAGEYR": 55, "BMXBMI": 25., "RIAGENDR": 1, "BPQ020": 2}


@pytest.mark.parametrize("model_id,score", zip(CONTRACTS, (
    .1714787339, .1811343740, .3684003197, .4782048464, .9749214053, .3612191265, .2902394357,
)))
def test_all_approved_checkpoints_synthetic_replay(model_id, score):
    if os.getenv("MEDTWIN_REAL_RESEARCH_ARTIFACT_TEST") != "1":
        pytest.skip("Requires explicit trusted artifact roots and offline ML dependencies")
    task, modality, *_ = CONTRACTS[model_id]
    root = ResearchModels.root(model_id)
    body = {"modality": modality, "inputs": synthetic_inputs(task)}
    if task == "ecg":
        with pytest.raises(ValueError, match="insufficient_ecg_quality"):
            predict(model_id, root, body)
        import numpy as np
        seconds = np.arange(1000) / 100
        wave = np.sin(2 * np.pi * 3 * seconds).tolist()
        body["inputs"]["leads"] = [wave for _ in LEADS]
        assert 0 <= predict(model_id, root, body)["score"] <= 1
    else:
        assert predict(model_id, root, body)["score"] == pytest.approx(score, abs=2e-6)
    with pytest.raises(ValueError):
        predict(model_id, root, {"modality": "wrong", "inputs": body["inputs"]})
    with pytest.raises(ValueError):
        predict(model_id, root, {"modality": modality, "inputs": {}})


@pytest.fixture
def isolated(postgres_docs, monkeypatch):
    engine, repo, docs = postgres_docs
    monkeypatch.setattr(workspace, "AUTH_ENABLED", True)
    monkeypatch.setattr(workspace, "engine", engine)
    monkeypatch.setattr(workspace, "state_connection", engine.connect)
    return engine, repo, docs


def test_research_registry_route_authorization_and_disabled_inference(isolated, monkeypatch):
    app = FastAPI()
    app.include_router(build_research_router(ResearchModels()))
    with loopback_client(app) as client:
        assert client.get("/research/models").status_code == 401
        client.cookies.set(workspace.COOKIE, "expired-or-invalid")
        assert client.get("/research/models").status_code == 401
        client.cookies.set(workspace.COOKIE, SESSION)
        assert client.get("/research/models").status_code == 403
        client.cookies.set(workspace.COOKIE, "research")
        assert client.get("/research/models", headers={"Origin": "https://outside.invalid"}).status_code == 403
        result = client.get("/research/models")
        assert result.status_code == 200, result.text
        assert len(result.json()["models"]) == 7
        assert not any(row["inference_available"] for row in result.json()["models"])
        assert client.post("/research/inference/sepsis_research_v1", json={"bad": True}).json()["error"]["code"] == "research_disabled"
        assert client.get("/research/models/future_stroke_risk_research_v1").json()["artifact_status"] == "unavailable"
    with loopback_client(app, source="192.0.2.7") as client:
        client.cookies.set(workspace.COOKIE, "research")
        assert client.get("/research/models").status_code == 403


def test_optional_enabled_research_http_detached(isolated, monkeypatch, tmp_path):
    engine, _, _ = isolated
    app = FastAPI()
    service = ResearchModels(enabled=True, python=os.getenv("MEDTWIN_RESEARCH_PYTHON"))
    app.include_router(build_research_router(service))
    with loopback_client(app) as client:
        client.cookies.set(workspace.COOKIE, "research")
        model_id = "stroke_status_research_v1"
        uri = f"/research/inference/{model_id}"
        if os.getenv("MEDTWIN_REAL_RESEARCH_ARTIFACT_TEST") != "1":
            monkeypatch.setattr(service, "root", lambda _: tmp_path)
            response = client.post(uri, json={"modality": "nhanes_cross_sectional", "inputs": synthetic_inputs(model_id)})
            assert response.status_code == 503, response.text
        else:
            response = client.post(uri, json={"modality": "nhanes_cross_sectional", "inputs": synthetic_inputs(model_id)})
            assert response.status_code == 200, response.text
            assert response.json()["task"] == "prior_stroke_status_classification"
            assert response.json()["score"] == pytest.approx(.2902394357)
            service.next_request = 0
            assert client.post(uri, json={"modality": "bad", "inputs": {}}).status_code == 422
        assert client.post(uri, content=b" " * (256 * 1024 + 1),
                           headers={"content-type": "application/json"}).status_code == 413
    with engine.connect() as db:
        assert db.exec_driver_sql("SELECT count(*) FROM medtwin_predictions").scalar_one() == 0


def test_local_workflow_composes_scoped_http_routes(isolated):
    engine, repo, docs = isolated
    app = FastAPI()
    mount_workflow(app, repo, repo, repo, docs.storage, docs.retention)
    with engine.begin() as conn:
        conn.exec_driver_sql("""UPDATE medtwin_patients SET twin='{"patient":{"patient_id":"synthetic-a",
                              "display_name":"Synthetic"}}' WHERE patient_id='synthetic-a'""")
    prefix = f"/v2/patients/{PATIENT}"
    with loopback_client(app) as client:
        assert client.get(prefix + "/clinician-report").status_code == 401
        client.cookies.set(workspace.COOKIE, SESSION)
        response = client.get(prefix + "/clinician-report")
        assert response.status_code == 200, response.text
        assert response.json()["patient"]["patient_id"] == PATIENT
        assert "medication_safety" in response.json()
        assert client.get(prefix.replace(PATIENT, "synthetic-b") + "/clinician-report").status_code == 404
    assert not any(path.endswith("/publication") for path in app.openapi()["paths"])


@pytest.mark.skipif(os.getenv("MEDTWIN_REAL_OCR_TEST") != "1", reason="Requires non-root POSIX with local OCR")
def test_composed_workflow_real_ocr_correction_and_publication(isolated):
    engine, repo, docs = isolated
    app = FastAPI()
    app.include_router(workspace.router, dependencies=[Depends(workspace.authorize)])
    mount_workflow(app, repo, repo, repo, docs.storage, docs.retention, publisher=PostgresClinicalPublication(repo))
    workspace.create_account("phase26-doctor", "clinician_reviewer", "synthetic-test-password")
    with engine.begin() as conn:
        conn.exec_driver_sql("""UPDATE medtwin_patients SET twin='{"patient":{"patient_id":"synthetic-a",
                              "display_name":"Synthetic"}}' WHERE patient_id='synthetic-a'""")
        conn.exec_driver_sql("INSERT INTO medtwin_assignments VALUES ('phase26-doctor','synthetic-a')")
    with loopback_client(app, base_url="https://localhost") as client:
        login = client.post("/auth/login", json={"username": "phase26-doctor", "password": "synthetic-test-password"})
        assert login.status_code == 200 and "HttpOnly" in login.headers["set-cookie"], login.text
        prefix = f"/v2/patients/{PATIENT}"
        headers = {"Idempotency-Key": str(uuid4())}
        data = fixture("single_image_pdf", "PDF", "Collection date: 2026-01-02\nGlucose 88 mg/dL")
        upload = client.post(prefix+"/documents", files={"file": ("fixture.pdf", data, "application/pdf")},
                             data={"kind": "lab_report"}, headers=headers)
        assert upload.status_code == 202, upload.text
        path = prefix+"/documents/"+upload.json()["document_id"]
        assert client.post(path+"/extraction").status_code == 202
        run = client.post(path+"/extraction/run")
        assert run.status_code == 200 and run.json()["status"] == "review_required", run.text
        candidate = client.get(path+"/candidates").json()["items"][0]
        assert "ocr_unverified_reading" in candidate["flags"]
        details = {"candidate_id": candidate["candidate_id"], "expected_revision": 1, "decision": "accept"}
        assert client.post(path+"/reviews", json=details, headers={"Idempotency-Key": str(uuid4())}).status_code == 422
        details.update(decision="correct_and_accept", note="Synthetic source confirmed",
                       corrected={**candidate["proposed"], "value": 89})
        approved = client.post(path+"/reviews", json=details, headers={"Idempotency-Key": str(uuid4())})
        assert approved.status_code == 201, approved.text
        response = client.post(path+"/reviews/"+approved.json()["review_id"]+"/publication")
        assert response.status_code == 200, response.text
        evidence = client.get(prefix+"/longitudinal-evidence")
        assert evidence.status_code == 200, evidence.text
        assert evidence.json()["committed_laboratory_history"][0]["measurement"]["value"] == 89
        assert client.post("/auth/logout").status_code == 200
        assert client.get(prefix+"/longitudinal-evidence").status_code == 401
