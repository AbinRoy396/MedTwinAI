"""Run the Phase 29 synthetic journey against an explicitly disposable PostgreSQL target."""

import argparse
import os
from pathlib import Path
import sys
from uuid import uuid4

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ProgrammingError


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_DATABASE = "medtwin_phase29"
EXPECTED_SCHEMA = "phase29_clean"
TEST_PEER = "127.0.0.2"
URL_FILES = {
    "workspace": "workspace.database-url",
    "worker": "worker.database-url",
    "projection": "projection.database-url",
    "publisher": "publisher.database-url",
}


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def expect(response, expected, stage):
    if response.status_code != expected:
        code = None
        if response.headers.get("content-type", "").startswith("application/json"):
            body = response.json()
            code = body.get("error", {}).get("code") if isinstance(body, dict) else None
        raise AssertionError(f"{stage}: expected HTTP {expected}, received {response.status_code}; code={code}")
    return response


def announce(stage, evidence):
    print(f"{stage}: PASS; {evidence}", flush=True)


def credentials(config, name):
    values = (config / f"{name}.credentials").read_text(encoding="utf-8").splitlines()
    check(len(values) == 2 and all(values), f"Invalid private credential file for {name}.")
    return values


def confirm_database(config, expected_database, expected_schema):
    check(expected_database == EXPECTED_DATABASE, "Expected database must be medtwin_phase29.")
    check(expected_schema == EXPECTED_SCHEMA, "Expected schema must be phase29_clean.")
    urls = {}
    for role, filename in URL_FILES.items():
        path = config / filename
        check(path.is_file(), f"Missing private URL file for role {role}.")
        url = make_url(path.read_text(encoding="utf-8").strip())
        check(url.drivername == "postgresql+psycopg", f"{role} must use PostgreSQL/psycopg.")
        check(url.host in {"localhost", "127.0.0.1", "::1"}, f"{role} must use loopback PostgreSQL.")
        check(url.database == expected_database and not url.query, f"{role} URL targets an unexpected database.")
        urls[role] = url
        engine = create_engine(url, hide_parameters=True)
        try:
            with engine.connect() as connection:
                database, schema, version = connection.execute(text(
                    "SELECT current_database(), current_schema(), current_setting('server_version_num')"
                )).one()
                check(database == expected_database and schema == expected_schema,
                      f"{role} connected to an unexpected database/schema.")
                check(int(version) // 10000 == 16, "Phase 29 requires PostgreSQL 16.")
        finally:
            engine.dispose()
    check(len({(url.host, url.port or 5432, url.database) for url in urls.values()}) == 1,
          "All runtime roles must target the same database.")
    check(len({url.username for url in urls.values()}) == len(urls),
          "Each workflow role must use a distinct database login.")
    owner_path = config / "owner.database-url"
    check(owner_path.is_file(), "Missing private owner URL file.")
    owner_url = make_url(owner_path.read_text(encoding="utf-8").strip())
    check(owner_url.host in {"localhost", "127.0.0.1", "::1"} and owner_url.database == expected_database,
          "Owner URL must target the same loopback disposable database.")
    return owner_url


def run_journey(config, owner_url, storage_root):
    os.environ.update({
        "MEDTWIN_AUTH": "1",
        "MEDTWIN_STORAGE": "postgres",
        "MEDTWIN_LOCAL_DEVELOPMENT": "0",
        "MEDTWIN_AUTH_COOKIE_SECURE": "1",
        "MEDTWIN_LOCAL_DOCUMENT_WORKFLOW": "1",
        "MEDTWIN_LOCAL_DOCUMENT_PUBLICATION": "1",
        "MEDTWIN_LOCAL_RESEARCH_DATA_ONLY": "1",
        "MEDTWIN_LOCAL_RESEARCH_CATALOG": "1",
        "MEDTWIN_LOCAL_RESEARCH_INFERENCE": "0",
        "DATABASE_URL_FILE": str(config / URL_FILES["workspace"]),
        "MEDTWIN_WORKER_DATABASE_URL_FILE": str(config / URL_FILES["worker"]),
        "MEDTWIN_PROJECTION_DATABASE_URL_FILE": str(config / URL_FILES["projection"]),
        "MEDTWIN_PUBLICATION_DATABASE_URL_FILE": str(config / URL_FILES["publisher"]),
        "MEDTWIN_CURSOR_SIGNING_KEY_FILE": str(config / "cursor-signing.key"),
        "MEDTWIN_STORAGE_SCOPE_KEY_FILE": str(config / "storage-scope.key"),
        "MEDTWIN_PRIVATE_DOCUMENT_ROOT": str(storage_root),
        "BACKEND_CORS_ORIGINS": "https://localhost",
        "MEDTWIN_RESEARCH_ARTIFACT_ROOT": "/mnt/d/MedTwinAI-phase22/artifacts",
        "MEDTWIN_RESEARCH_PHASE25_ROOT": "/mnt/d/MedTwinAI-phase25/artifacts",
    })
    os.environ.pop("MEDTWIN_DOCUMENT_API", None)
    check(all(Path(os.environ[key]).is_file() for key in (
        "DATABASE_URL_FILE", "MEDTWIN_WORKER_DATABASE_URL_FILE", "MEDTWIN_PROJECTION_DATABASE_URL_FILE",
        "MEDTWIN_PUBLICATION_DATABASE_URL_FILE", "MEDTWIN_CURSOR_SIGNING_KEY_FILE",
        "MEDTWIN_STORAGE_SCOPE_KEY_FILE",
    )), "Required private Phase 29 configuration files are missing.")

    sys.path.insert(0, str(ROOT / "backend" / "tests"))
    from app.main import app
    from app import workspace
    from conftest import test_client
    from scripts.phase19_ocr import fixture
    from test_phase12_medical_files import dicom

    def login(client, name):
        username, password = credentials(config, name)
        return expect(client.post("/auth/login", json={"username": username, "password": password}), 200,
                      f"{name} login")

    def medical(client, patient, name, data, category):
        return client.post(f"/v2/patients/{patient}/medical-files", data={"category": category},
                           files={"file": (name, data, "application/dicom")})

    client = test_client(app, source=TEST_PEER, base_url="https://localhost")
    admin = clinician = unassigned = researcher = client
    with client:
        expect(admin.get("/patients"), 401, "unauthenticated patient list")
        cookie = login(admin, "phase29_admin").headers.get("set-cookie", "").lower()
        check(all(value in cookie for value in ("httponly", "secure", "samesite=strict")),
              "Session cookie security attributes are missing.")
        patient = expect(admin.post("/patients", json={
            "display_name": f"Phase 29 Synthetic Alpha {uuid4()}",
            "age": 55, "sex": "not_recorded", "notes": "Synthetic demonstration only",
        }), 201, "create synthetic Alpha").json()["patient_id"]
        other = expect(admin.post("/patients", json={
            "display_name": f"Phase 29 Synthetic Beta {uuid4()}",
            "age": 56, "sex": "not_recorded", "notes": "Synthetic isolation test",
        }), 201, "create synthetic Beta").json()["patient_id"]
        expect(admin.put(f"/auth/patients/{patient}/assignments",
                         json={"username": "phase29_clinician", "allowed": True}), 200,
               "assign clinician")
        denied_origin = admin.post(
            "/patients", headers={"Origin": "https://outside.invalid"},
            json={"display_name": "Rejected cross-origin write", "age": 55, "sex": "not_recorded"},
        )
        expect(denied_origin, 403, "disallowed Origin")
        announce("A_AUTH_PATIENT", "secure cookie, denied anonymous access, two synthetic patients, assignment")
        announce("H_ORIGIN", "disallowed-Origin write denied")
        expect(admin.post("/auth/logout"), 200, "administrator logout")

        login(clinician, "phase29_clinician")
        check(clinician.get("/auth/session").json()["user"]["role"] == "clinician_reviewer",
              "Clinician role was not established.")
        expect(clinician.get(f"/patients/{patient}"), 200, "assigned patient access")
        expect(clinician.get(f"/patients/{other}"), 403, "cross-patient access")
        expect(clinician.post("/auth/logout"), 200, "first clinician logout")
        login(unassigned, "phase29_unassigned")
        expect(unassigned.get(f"/patients/{patient}"), 403, "unassigned patient access")
        expect(unassigned.post("/auth/logout"), 200, "unassigned user logout")
        login(clinician, "phase29_clinician")
        announce("H_AUTHZ", "cross-patient and unassigned requests denied")
        med_id, correction_id = str(uuid4()), str(uuid4())

        def medication_payload(event_id, title, dose, corrects=None):
            body = {
                "event_id": event_id, "occurred_at": "2026-01-03T10:00:00Z", "title": title,
                "details": {"kind": "medication", "name": "Synthetic medication A", "dose": dose,
                            "route": "oral", "frequency": "daily", "status": "historical"},
            }
            if corrects:
                body["corrects_event_id"] = corrects
            return body

        expect(clinician.post(f"/patients/{patient}/medical-history/entries",
                              json=medication_payload(med_id, "Synthetic medication history", "500 mg")),
               200, "manual medication entry")
        expect(clinician.post(f"/patients/{patient}/medical-history/entries",
                              json=medication_payload(correction_id, "Synthetic medication correction", "250 mg",
                                                      med_id)),
               200, "manual medication correction")
        history = expect(clinician.get(f"/patients/{patient}/medical-history/entries"), 200,
                         "clinician-recorded medical history").json()
        check(any(row.get("author") == "phase29_clinician"
                  and (row.get("details") or {}).get("kind") == "medication" for row in history),
              "Clinician-authored medication history is absent.")
        announce("E_MEDICATION", "manual history and correction recorded without activating a medication course")

        document_root = f"/v2/patients/{patient}/documents"
        lab_pdf = fixture("single_image_pdf", "PDF", "Collection date: 2026-01-02\nGlucose 88 mg/dL")
        announce("C_LAB_FIXTURE", f"generated {len(lab_pdf)} synthetic PDF bytes")
        upload = expect(clinician.post(
            document_root, headers={"Idempotency-Key": str(uuid4())}, data={"kind": "lab_report"},
            files={"file": ("synthetic-lab.pdf", lab_pdf, "application/pdf")},
        ), 202, "upload synthetic lab PDF").json()
        announce("C_LAB_UPLOAD", "synthetic PDF accepted into quarantine")
        document_id = upload["document_id"]
        lab_path = f"{document_root}/{document_id}"
        expect(clinician.post(lab_path + "/extraction"), 202, "queue lab extraction")
        announce("C_LAB_QUEUE", "extraction queued")
        run = expect(clinician.post(lab_path + "/extraction/run"), 200, "run synthetic OCR")
        check(run.json()["status"] == "review_required", "Synthetic OCR did not produce review-required findings.")
        announce("C_LAB_OCR", "local OCR produced a review-required result")
        raw = expect(clinician.get(lab_path + "/extraction/text"), 200, "read OCR text").json()
        check("Glucose" in raw["extracted_pages"][0]["text"], "Expected synthetic OCR text is missing.")
        candidates = expect(clinician.get(lab_path + "/candidates"), 200, "read OCR candidates").json()["items"]
        candidate = next((row for row in candidates
                          if (row.get("proposed") or {}).get("code") == "glucose"), None)
        check(candidate is not None, "Synthetic glucose candidate was not extracted.")
        detail = expect(clinician.get(f"{lab_path}/candidates/{candidate['candidate_id']}"), 200,
                        "read OCR candidate").json()
        check(detail["anchors"][0]["method"] == "ocr", "Candidate provenance does not identify OCR.")
        corrected = {**detail["proposed"], "value": 89}
        review = expect(clinician.post(
            lab_path + "/reviews", headers={"Idempotency-Key": str(uuid4())},
            json={"candidate_id": str(candidate["candidate_id"]), "expected_revision": 1,
                  "decision": "correct_and_accept", "note": "Synthetic source checked", "corrected": corrected},
        ), 201, "clinician-correct OCR").json()
        publication_path = f"{lab_path}/reviews/{review['review_id']}/publication"
        first = expect(clinician.post(publication_path), 200, "publish corrected finding")
        second = expect(clinician.post(publication_path), 200, "repeat idempotent publication")
        check(first.json()["event_id"] == second.json()["event_id"], "Publication replay was not idempotent.")
        detail = expect(clinician.get(f"{lab_path}/candidates/{candidate['candidate_id']}"), 200,
                        "verify OCR correction").json()
        check(detail["proposed"]["value"] == 88 and detail["latest_review"]["corrected"]["value"] == 89,
              "Original OCR draft was not preserved alongside its clinician correction.")
        announce("C_DOCUMENT_OCR_PUBLICATION",
                 "synthetic OCR, clinician correction, explicit publication, immutable draft, idempotent replay")

        uid_engine = create_engine(owner_url, hide_parameters=True)
        try:
            with uid_engine.connect() as connection:
                study_count = connection.execute(text("SELECT count(*) FROM medtwin_imaging_studies")).scalar_one()
        finally:
            uid_engine.dispose()
        uid_base = f"2.25.{1_000_000 + study_count}"
        xray = expect(medical(clinician, patient, "synthetic-xray.dcm",
                              dicom(study=f"{uid_base}.1", series=f"{uid_base}.2", sop=f"{uid_base}.3",
                                    modality="DX"), "chest_xray"),
                      201, "valid DX ingestion").json()
        check(xray["file"]["modality"] == "DX", "DX modality was not preserved.")
        ct_study_uid = f"{uid_base}.4"
        ct_data = dicom(study=ct_study_uid, series=f"{uid_base}.5", sop=f"{uid_base}.6",
                        modality="CT", metadata=True)
        ct = expect(medical(clinician, patient, "synthetic-ct.dcm", ct_data, "other_imaging"),
                    201, "valid CT ingestion").json()
        check(ct["file"]["modality"] == "CT", "CT modality was not preserved.")
        before = len(expect(clinician.get(f"/v2/patients/{patient}/medical-files"), 200,
                            "list ingested studies").json())
        invalid_cases = [
            ("ct-as-xray", dicom(study=f"{uid_base}.10", sop=f"{uid_base}.11", modality="CT"),
             "chest_xray", "modality_category_mismatch"),
            ("missing-modality", dicom(study=f"{uid_base}.20", sop=f"{uid_base}.21", modality=None),
             "other_imaging", "missing_dicom_modality"),
            ("unsupported", dicom(study=f"{uid_base}.30", sop=f"{uid_base}.31", modality="ZZ"),
             "other_imaging", "unsupported_dicom_modality"),
            ("malformed", dicom()[:-1], "other_imaging", "malformed_medical_file"),
            ("unknown-category", dicom(study=f"{uid_base}.50", sop=f"{uid_base}.51"),
             "unknown_category", "invalid_input"),
        ]
        for name, payload, category, code in invalid_cases:
            response = medical(clinician, patient, f"{name}.dcm", payload, category)
            expect(response, 422, name)
            check(response.json()["error"]["code"] == code, f"{name} returned the wrong rejection code.")
        after = len(expect(clinician.get(f"/v2/patients/{patient}/medical-files"), 200,
                           "verify invalid studies were not persisted").json())
        check(before == after, "Invalid imaging submissions created persisted files.")
        announce("D_IMAGING_NEGATIVE", "DX/CT accepted; five invalid cases rejected without writes")

        report_pdf = fixture(
            "single_image_pdf", "PDF",
            f"Study Instance UID: {ct_study_uid}\nModality: CT\nBody part: CHEST\n"
            "Study date: 2026-02-10\n"
            "Impression: Synthetic imaging review statement",
        )
        announce("D_REPORT_FIXTURE", f"generated {len(report_pdf)} synthetic radiology PDF bytes")
        report_upload = expect(clinician.post(
            document_root, headers={"Idempotency-Key": str(uuid4())}, data={"kind": "radiology_report"},
            files={"file": ("synthetic-radiology.pdf", report_pdf, "application/pdf")},
        ), 202, "upload synthetic radiology report").json()
        announce("D_REPORT_UPLOAD", "synthetic radiology PDF accepted into quarantine")
        report_id = report_upload["document_id"]
        report_path = f"{document_root}/{report_id}"
        expect(clinician.post(report_path + "/extraction"), 202, "queue radiology extraction")
        announce("D_REPORT_QUEUE", "radiology extraction queued")
        report_run = expect(clinician.post(report_path + "/extraction/run"), 200,
                            "run radiology extraction")
        check(report_run.json()["status"] == "review_required", "Radiology metadata was not reviewable.")
        report_candidates = expect(clinician.get(report_path + "/candidates"), 200,
                                   "read radiology candidates").json()["items"]
        check(report_candidates, "Radiology report did not yield candidates.")
        for item in report_candidates:
            check("ocr_unverified_reading" in item["flags"],
                  "Synthetic OCR candidate was not marked as unverified.")
            expect(clinician.post(
                report_path + "/reviews", headers={"Idempotency-Key": str(uuid4())},
                json={"candidate_id": str(item["candidate_id"]), "expected_revision": 1,
                      "decision": "correct_and_accept", "note": "Synthetic source checked",
                      "corrected": item["proposed"]},
            ), 201, "review radiology metadata")
        association_path = report_path + "/scan-associations"
        proposals = expect(clinician.get(association_path), 200, "propose scan association").json()["proposals"]
        check(any(row["study_uid"] == ct_study_uid and row["status"] == "exact" for row in proposals),
              "Expected exact study metadata match was not proposed.")
        association = {"study_uid": ct_study_uid, "expected_revision": 0, "decision": "confirm",
                       "note": "Synthetic study UID and modality checked"}
        idempotency_key = str(uuid4())
        first = expect(clinician.post(association_path + "/reviews", headers={"Idempotency-Key": idempotency_key},
                                      json=association), 201, "confirm scan association")
        second = expect(clinician.post(association_path + "/reviews", headers={"Idempotency-Key": idempotency_key},
                                       json=association), 201, "replay scan association")
        check(first.json() == second.json(), "Scan association replay was not idempotent.")
        announce("D_IMAGING_ASSOCIATION", "clinician-reviewed exact metadata association and idempotent replay")

        evidence = expect(clinician.get(f"/v2/patients/{patient}/longitudinal-evidence"), 200,
                          "read longitudinal evidence").json()
        check(evidence["patient"]["patient_id"] == patient
              and any(row["measurement"]["value"] == 89 for row in evidence["committed_laboratory_history"])
              and any(row["study_uid"] == ct_study_uid and row["modality"] == ["CT"]
                      and row["association_status"] == "clinician_confirmed_metadata"
                      for row in evidence["imaging_studies"])
              and any(str(row["event_id"]) == correction_id and str(row["corrects_event_id"]) == med_id
                      for row in evidence["manual_history"]),
              "Longitudinal evidence omitted a reviewed correction, association, or source.")
        report = expect(clinician.get(f"/v2/patients/{patient}/clinician-report"), 200,
                        "read clinician report").json()
        check(report["patient"]["patient_id"] == patient and report["medication_reconciliation"]["timeline"]
              and any(row["finding"]["text"] == "Synthetic imaging review statement"
                      for row in report["reviewed_radiology_statements"]),
              "Clinician report omitted required synthetic provenance.")
        medication = next(row for row in report["medication_reconciliation"]["timeline"]
                          if str(row["evidence"]["source_event_id"]) == correction_id)
        check(medication["evidence"]["course_id"] is None, "Manual medication became an active course.")
        expect(clinician.get(f"/patients/{other}/clinician-report"), 404, "cross-patient clinician report")
        expect(clinician.post(f"{lab_path}/reviews/{review['review_id']}/publication",
                              headers={"Origin": "https://outside.invalid"}), 403,
               "disallowed-Origin publication")
        announce("F_TWIN_REPORT", "correction/provenance, metadata-only association, report scope, no active medication")
        expect(clinician.post("/auth/logout"), 200, "logout")
        expect(clinician.get(f"/patients/{patient}"), 401, "revoked session")
        announce("H_LOGOUT", "revoked session rejected")

        login(researcher, "phase29_researcher")
        catalogue = expect(researcher.get("/research/models"), 200, "research catalogue").json()["models"]
        check(len(catalogue) == 7 and not any(row["inference_available"] for row in catalogue),
              "Research catalogue exposed scoring.")
        future = expect(researcher.get("/research/models/future_stroke_risk_research_v1"),
                        200, "future stroke model metadata").json()
        check(future["artifact_status"] == "unavailable", "Unavailable future-risk model was presented as ready.")
        expect(researcher.post(f"{lab_path}/reviews/{review['review_id']}/publication"), 403,
               "researcher publication")
        expect(researcher.post(f"/patients/{patient}/medical-history/entries", json={
            "event_id": str(uuid4()), "occurred_at": "2026-01-04T10:00:00Z", "title": "Not authorized",
            "details": {"kind": "medication", "name": "Unauthorized", "status": "historical"},
        }), 403, "researcher clinical write")
        disabled = expect(researcher.post("/research/inference/sepsis_research_v1", json={"bad": True}),
                          503, "disabled research inference")
        check(disabled.json()["error"]["code"] == "research_disabled", "Research inference was not disabled.")
        expect(medical(researcher, patient, "unauthorized.dcm", dicom(), "other_imaging"), 403,
               "researcher imaging write")
        expect(researcher.post("/auth/logout"), 200, "researcher logout")
    announce("H_RESEARCH_SECURITY", "metadata-only catalogue; inference disabled; future-risk artifact unavailable")

    owner_engine = create_engine(owner_url, hide_parameters=True)
    try:
        with owner_engine.connect() as connection:
            predictions = connection.execute(text("SELECT count(*) FROM medtwin_predictions")).scalar_one()
            publications = connection.execute(text(
                "SELECT count(*) FROM medtwin_access_audit WHERE action LIKE '%clinical_publication%'"
            )).scalar_one()
            uploads = connection.execute(text(
                "SELECT count(*) FROM medtwin_access_audit WHERE action LIKE 'medical_file_upload:%'"
            )).scalar_one()
            check(predictions == 0 and publications >= 1 and uploads >= 2,
                  "Audit/prediction persistence guard failed.")
    finally:
        owner_engine.dispose()

    projection_url = make_url((config / URL_FILES["projection"]).read_text(encoding="utf-8").strip())
    projection_engine = create_engine(projection_url, hide_parameters=True)
    try:
        with projection_engine.begin() as connection:
            connection.exec_driver_sql("SET ROLE phase29_projection")
            try:
                connection.exec_driver_sql(
                    "UPDATE medtwin_access_audit SET status=200 WHERE id="
                    "(SELECT min(id) FROM medtwin_access_audit)"
                )
            except ProgrammingError as error:
                check(error.orig.sqlstate == "42501", "Projection write failed for an unexpected reason.")
            else:
                raise AssertionError("Projection role unexpectedly changed audit history.")
    finally:
        projection_engine.dispose()
    announce("G_AUDIT", f"audited publication/uploads; predictions={predictions}; projection audit mutation denied")
    print("PHASE29_CONNECTED_DEMO: PASS; configured FastAPI app completed all stages", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config-dir", type=Path, required=True,
                        help="Private directory containing Phase 29 role URLs, keys, and synthetic account credentials.")
    parser.add_argument("--storage-root", type=Path, required=True,
                        help="Existing private mode-0700 storage directory outside the repository.")
    parser.add_argument("--expected-database", required=True)
    parser.add_argument("--expected-schema", required=True)
    parser.add_argument("--confirm-disposable", action="store_true",
                        help="Explicitly confirm this run may write synthetic records to the named disposable target.")
    args = parser.parse_args()
    config = args.config_dir.resolve(strict=True)
    storage_root = args.storage_root.resolve(strict=True)
    check(args.confirm_disposable, "Pass --confirm-disposable to authorize synthetic writes.")
    check(ROOT not in config.parents and config != ROOT, "Private configuration must be outside the repository.")
    check(ROOT not in storage_root.parents and storage_root != ROOT,
          "Private document storage must be outside the repository.")
    owner_url = confirm_database(config, args.expected_database, args.expected_schema)
    print(f"TARGET_CONFIRMED: database={args.expected_database}, schema={args.expected_schema}, PostgreSQL=16",
          flush=True)
    run_journey(config, owner_url, storage_root)


if __name__ == "__main__":
    main()
