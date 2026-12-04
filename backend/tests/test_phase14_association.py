from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import workspace
from app.document_integration import queue_extraction, run_extraction
from app.medical_file_service import MedicalFileService
from app.scan_report_association import ScanReportAssociation, build_scan_association_router
from test_document_postgres import PATIENT, SESSION, postgres_docs
from test_document_processing import pdf
from test_phase12_medical_files import dicom


def test_match_review_replay_stale_identity_and_series(postgres_docs, pdf, monkeypatch):
    engine, repo, docs = postgres_docs
    files = MedicalFileService(repo, docs.storage, docs.retention)
    files.upload(SESSION, PATIENT, "other_imaging", [
        ("one.dcm", "application/dicom", dicom(metadata=True)),
        ("two.dcm", "application/dicom", dicom(series="2.25.8", sop="2.25.9", metadata=True)),
        ("other.dcm", "application/dicom", dicom(study="2.25.20", series="2.25.21", sop="2.25.22")),
    ])
    sample = pdf(["Study Instance UID: 2.25.1", "Modality: CT",
                  "Study date: 2026-02-11", "Impression: Synthetic report"])
    rec = docs.upload(SESSION, PATIENT, uuid4(), sample, "radiology_report", "application/pdf", None).record
    doc = rec.document.document_id
    queue_extraction(repo, PATIENT, doc, rec.document.revision)
    assert run_extraction(repo, docs.storage, PATIENT, doc).candidates
    monkeypatch.setattr(workspace, "AUTH_ENABLED", True)
    monkeypatch.setattr(workspace, "engine", engine)
    monkeypatch.setattr(workspace, "state_connection", engine.connect)
    app = FastAPI()
    app.include_router(build_scan_association_router(ScanReportAssociation(repo)))
    uri = f"/v2/patients/{PATIENT}/documents/{doc}/scan-associations"
    with TestClient(app, cookies={workspace.COOKIE: SESSION}) as client:
        data = client.get(uri).json()
        assert data["proposals"][0]["series_uids"] == ["2.25.2", "2.25.8"]
        assert data["proposals"][0]["status"] == "conflicting"
        body = {"study_uid": "2.25.1", "expected_revision": 0, "decision": "confirm",
                "note": "Synthetic metadata checked"}
        assert client.post(uri + "/reviews", headers={"Idempotency-Key": str(uuid4())}, json=body).status_code == 409
        headers = {"Idempotency-Key": str(uuid4())}
        body["corrected_study_date"] = "2026-02-11"
        result = client.post(uri + "/reviews", headers=headers, json=body)
        assert result.status_code == 201, result.text
        assert result.json()["evidence"]["assessed"]["status"] == "exact"
        assert result.json()["evidence"]["original"]["status"] == "conflicting"
        assert client.post(uri + "/reviews", headers=headers, json=body).json() == result.json()
        assert client.post(uri + "/reviews", headers={"Idempotency-Key": str(uuid4())}, json=body).status_code == 409
        assert client.get(uri.replace(PATIENT, "synthetic-b")).status_code == 404
        assert client.get(uri + "?after=0").json()["history"] == [result.json()]
    with engine.connect() as db:
        assert db.exec_driver_sql("""
            SELECT DISTINCT technical->>'study_date' FROM medtwin_medical_files WHERE study_uid='2.25.1'
        """).scalar_one() == "2026-02-10"


def test_legacy_modality_category_mismatch_is_not_rewritten_or_proposed(postgres_docs):
    engine, repo, docs = postgres_docs
    MedicalFileService(repo, docs.storage, docs.retention).upload(
        SESSION, PATIENT, "other_imaging",
        [("legacy-ct.dcm", "application/dicom", dicom(metadata=True))],
    )
    with engine.begin() as connection:
        connection.exec_driver_sql("""
            UPDATE medtwin_medical_files SET category='chest_xray' WHERE sop_uid='2.25.3'
        """)

    service = ScanReportAssociation(repo)
    with repo.transaction() as transaction:
        assert service._studies(transaction, PATIENT) == {}
    with engine.connect() as connection:
        row = connection.exec_driver_sql("""
            SELECT category, technical->>'modality' FROM medtwin_medical_files WHERE sop_uid='2.25.3'
        """).one()
    assert row == ("chest_xray", "CT")


def test_ambiguous_study_date_and_unmatched():
    from app.scan_report_association import _proposal
    study = {key: set() for key in ("study_uid", "series_uid", "study_date", "modality", "body_part")}
    study["study_date"] = {"2026-02-10"}
    assert _proposal({"study_date": {"2026-02-10", "2026-02-11"}}, study)["status"] == "conflicting"
    assert _proposal({}, study)["status"] == "unmatched"
