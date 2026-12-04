from io import BytesIO
import sys
from types import SimpleNamespace
from uuid import UUID, uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image
from pydantic import TypeAdapter
from sqlalchemy import text
from ai.digital_twin.models import DigitalTwinPatient, DigitalTwinTimeline
import pytest

from ai.ehr import _document_worker, document_processing
from ai.ehr.document_findings import extract_candidates
from app import workspace
from app.clinical_publication_postgres import PostgresClinicalPublication
from app.document_extraction_routes import PostgresDocumentExtraction, build_document_extraction_router
from app.document_integration import run_extraction
from app.document_routes import build_router
from app.medical_file_service import MedicalFileService
from test_document_postgres import PATIENT, SESSION, postgres_docs
from test_document_processing import pdf


ROOT = f"/v2/patients/{PATIENT}"


def page(text, method="native"):
    return {"number": 1, "text": text, "method": method, "issue": None}


def test_unknown_tests_text_flags_ranges_and_dates():
    rows = extract_candidates([page(
        "Collection date: 2026-10-01T08:30:00+05:30\nReport date: 2026-10-02\n"
        "Specimen: serum\nLaboratory: Synthetic Lab\n"
        "Ferritin  385 ng/mL (30-300) H\n"
        "Culture: not detected\n"
        "Transferrin saturation: 42 %\nUnknown assay: 4\n"
        "Method: synthetic assay"
    )], "lab_report", "synthetic")
    assert [row["proposed"]["name"] for row in rows] == [
        "Ferritin", "Culture", "Transferrin saturation", "Unknown assay",
    ]
    ferritin, culture, _, unknown = rows
    assert ferritin["proposed"]["code"] is None
    assert ferritin["proposed"]["unit"] == "ng/mL"
    assert ferritin["proposed"]["effective"]["precision"] == "instant"
    assert ferritin["evidence"]["reference_interval"] == "30-300"
    assert ferritin["evidence"]["reported_flag"] == "H"
    assert ferritin["evidence"]["specimen"] == "serum"
    assert ferritin["evidence"]["report_time"]["precision"] == "day"
    assert culture["evidence"]["text_result"] == "not detected"
    assert "missing_unit" in unknown["flags"]


def test_clinical_and_radiology_context():
    rows = extract_candidates([page(
        "Study date: 2026-01-02\nModality: CT\nBody part: Chest\n"
        "Findings: No focal opacity\nImpression: No acute findings\n"
        "Comparison: Prior report\nRecommendations: Clinical follow-up"
    )], "radiology_report", "synthetic")
    assert [row["evidence"]["section"] for row in rows] == [
        "modality", "body part", "findings", "impression", "comparison", "recommendations",
    ]
    assert rows[2]["evidence"]["assertion"] == "negated"
    assert rows[2]["proposed"]["effective"]["value"] == "2026-01-02"
    rows = extract_candidates([page("Diagnosis: Possible synthetic condition\nFamily history: synthetic condition\n"
                                    "Allergies: Denies reactions")], "clinical_note", "synthetic")
    assert [row["evidence"]["assertion"] for row in rows] == ["suspected", "family_history", "negated"]


def test_prescription_metadata_remains_document_evidence():
    row, = extract_candidates([page(
        "Rx: metformin; strength: 500 mg; dose: 500 mg; frequency: daily; route: oral; "
        "duration: 5 days; start date: 2026-11-01; end date: 2026-11-06; prescriber: Synthetic Clinician"
    )], "prescription", "synthetic")
    assert row["evidence"]["duration"] == "5 days"
    assert row["evidence"]["start_date"]["value"] == "2026-11-01"
    assert row["proposed"]["effective"] is None


def raster(fmt):
    target = BytesIO()
    image = Image.new("RGB", (14, 9))
    exif = Image.Exif()
    exif[274] = 6
    image.save(target, format=fmt, exif=exif)
    return target.getvalue()


@pytest.mark.parametrize("data_path", [
    "/usr/share/tesseract-ocr/5/tessdata",
    "/usr/share/tesseract-ocr/4.00/tessdata",
    "/usr/share/tessdata",
])
def test_open_ocr_uses_installed_system_language_data(monkeypatch, data_path):
    monkeypatch.setitem(sys.modules, "tesserocr", SimpleNamespace(
        PyTessBaseAPI=lambda **kwargs: kwargs,
    ))
    monkeypatch.setattr(
        _document_worker.Path,
        "is_file",
        lambda path: path.as_posix() == f"{data_path}/eng.traineddata",
    )

    assert _document_worker.open_ocr() == {"path": str(_document_worker.Path(data_path)), "lang": "eng"}


@pytest.mark.parametrize("fmt", ["JPEG", "PNG"])
def test_photo_orientation_and_ocr_boundary(monkeypatch, fmt):
    class SyntheticOCR:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def SetImage(self, image):
            assert image.size == (9, 14)

        def GetUTF8Text(self):
            return "Glucose 88 mg/dL"

    monkeypatch.setattr(_document_worker, "open_ocr", SyntheticOCR)
    assert _document_worker.extract_photo(raster(fmt), fmt)["pages"] == [
        page("Glucose 88 mg/dL", "ocr"),
    ]
    with pytest.raises(_document_worker.Rejected, match="format_mismatch"):
        _document_worker.extract_photo(b"malformed", fmt)


@pytest.fixture
def clinical_app(postgres_docs, monkeypatch):
    engine, repo, docs = postgres_docs
    monkeypatch.setattr(workspace, "engine", engine)
    monkeypatch.setattr(workspace, "state_connection", engine.connect)
    monkeypatch.setattr(workspace, "AUTH_ENABLED", True)
    app = FastAPI()
    app.include_router(build_router(docs, enable_binary=True))
    app.include_router(build_document_extraction_router(
        PostgresDocumentExtraction(repo), publisher=PostgresClinicalPublication(repo)))
    with TestClient(app, cookies={workspace.COOKIE: SESSION}) as client:
        yield engine, repo, docs, client


def test_photo_bridge_is_scoped_idempotent_and_preserves_raw_evidence(clinical_app, monkeypatch):
    engine, repo, docs, client = clinical_app
    content = raster("PNG")
    item, = MedicalFileService(repo, docs.storage, docs.retention).upload(
        SESSION, PATIENT, "lab_report", [("camera.png", "image/png", content)]
    )
    doc = item.file.file_id
    path = f"{ROOT}/medical-files/{doc}/extraction"
    assert client.post(path.replace(PATIENT, "synthetic-b")).status_code == 404
    assert client.post(path).status_code == 202
    assert client.post(path).json()["status"] == "queued"
    monkeypatch.setattr(document_processing, "_run_worker", lambda *args, **kwargs: {
        "pages": [page("Collection date: 2026-01-02\nFerritin: 88 ng/mL", "ocr")],
    })
    run = run_extraction(repo, docs.storage, PATIENT, doc)
    assert run.result == "review_required"
    doc_path = f"{ROOT}/documents/{doc}"
    extracted = client.get(f"{doc_path}/extraction/text")
    assert extracted.headers["cache-control"] == "no-store"
    assert "Ferritin" in extracted.json()["extracted_pages"][0]["text"]
    candidate = run.candidates[0]
    details = client.get(f"{doc_path}/candidates/{candidate.candidate_id}").json()
    assert details["anchors"][0]["method"] == "ocr"
    reviewed = client.post(f"{doc_path}/reviews", headers={"Idempotency-Key": str(uuid4())}, json={
        "candidate_id": str(candidate.candidate_id), "expected_revision": 1,
        "decision": "correct_and_accept", "note": "Confirmed synthetic source text",
        "corrected": {**details["proposed"], "value": 89},
    })
    assert reviewed.status_code == 201, reviewed.text
    publication = client.post(f"{doc_path}/reviews/{reviewed.json()['review_id']}/publication")
    assert publication.status_code == 422, publication.text
    with engine.begin() as conn:
        assert conn.exec_driver_sql("SELECT count(*) FROM medtwin_document_runs").scalar_one() == 1
        assert conn.exec_driver_sql("SELECT count(*) FROM medtwin_clinical_lab_events").scalar_one() == 0
    MedicalFileService(repo, docs.storage, docs.retention).flag(SESSION, PATIENT, doc, "study_identity_concern")
    assert client.get(f"{doc_path}/extraction/text").status_code == 409


def test_registered_pdf_has_raw_text_and_explicit_publication(clinical_app, pdf):
    engine, repo, docs, client = clinical_app
    twin = DigitalTwinTimeline(DigitalTwinPatient(patient_id=PATIENT, display_name="Synthetic"))
    original_twin = TypeAdapter(DigitalTwinTimeline).dump_json(twin).decode()
    with engine.begin() as conn:
        conn.execute(text("UPDATE medtwin_patients SET twin=CAST(:twin AS jsonb) WHERE patient_id=:patient"),
                     {"twin": original_twin, "patient": PATIENT})
    upload = client.post(f"{ROOT}/documents", headers={"Idempotency-Key": str(uuid4())},
                         files={"file": ("report.pdf", pdf([
                             "Collection date: 2026-01-02", "Glucose 88 mg/dL"
                         ]), "application/pdf")}, data={"kind": "lab_report"})
    assert upload.status_code == 202, upload.text
    doc = upload.json()["document_id"]
    path = f"{ROOT}/documents/{doc}"
    assert client.post(f"{path}/extraction").status_code == 202
    run = run_extraction(repo, docs.storage, PATIENT, UUID(doc))
    assert "Glucose" in client.get(f"{path}/extraction/text").json()["extracted_pages"][0]["text"]
    assert client.post(f"{path}/reviews/{uuid4()}/publication").status_code == 404
    review = client.post(f"{path}/reviews", headers={"Idempotency-Key": str(uuid4())}, json={
        "candidate_id": str(run.candidates[0].candidate_id), "expected_revision": 1, "decision": "accept",
    })
    assert review.status_code == 201, review.text
    client.cookies.set(workspace.COOKIE, "research")
    assert client.get(f"{path}/extraction/text").status_code == 403
    client.cookies.set(workspace.COOKIE, SESSION)
    publish_path = f"{path}/reviews/{review.json()['review_id']}/publication"
    published = client.post(publish_path)
    assert published.status_code == 200, published.text
    assert published.json()["status"] == "committed"
    assert client.post(publish_path).json() == published.json()
    with engine.begin() as conn:
        event = conn.exec_driver_sql("SELECT payload FROM medtwin_clinical_lab_events").scalar_one()
        assert event["patient_id"] == PATIENT and event["finding"]["value"] == 88
        assert event["source_anchors"][0]["text"] == "Glucose 88 mg/dL"


def test_explicit_source_identity_conflict_blocks_correction(clinical_app, pdf):
    _, repo, docs, client = clinical_app
    content = pdf(["Patient ID: synthetic-b", "Collection date: 2026-01-02", "Glucose 88 mg/dL"])
    receipt = docs.upload(SESSION, PATIENT, uuid4(), content, "lab_report", "application/pdf", None)
    doc = receipt.record.document.document_id
    path = f"{ROOT}/documents/{doc}"
    assert client.post(f"{path}/extraction").status_code == 202
    run = run_extraction(repo, docs.storage, PATIENT, doc)
    candidate = run.candidates[0].candidate_id
    extracted = client.get(f"{path}/candidates/{candidate}").json()
    assert "patient_identity_conflict" in extracted["flags"]
    response = client.post(f"{path}/reviews", headers={"Idempotency-Key": str(uuid4())}, json={
        "candidate_id": str(candidate), "expected_revision": 1, "decision": "correct_and_accept",
        "note": "Synthetic", "corrected": {**extracted["proposed"], "value": 89},
    })
    assert response.status_code == 422


def test_photo_queue_audit_failure_rolls_back_link(clinical_app, monkeypatch):
    from app.document_postgres import PostgresDocumentTransaction

    engine, repo, docs, client = clinical_app
    item, = MedicalFileService(repo, docs.storage, docs.retention).upload(
        SESSION, PATIENT, "lab_report", [("camera.png", "image/png", raster("PNG"))]
    )

    def fail(*args, **kwargs):
        raise OSError("synthetic private details")

    monkeypatch.setattr(PostgresDocumentTransaction, "audit", fail)
    response = client.post(f"{ROOT}/medical-files/{item.file.file_id}/extraction")
    assert response.status_code == 503 and "private details" not in response.text
    with engine.begin() as conn:
        assert conn.exec_driver_sql("SELECT count(*) FROM medtwin_documents").scalar_one() == 0
        assert conn.exec_driver_sql("SELECT count(*) FROM medtwin_medical_files").scalar_one() == 1


def test_single_image_pdf_ocr_adapter(monkeypatch):
    from types import SimpleNamespace

    class SyntheticOCR:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def SetImage(self, image):
            assert image.size == (10, 10)

        def GetUTF8Text(self):
            return "Glucose 88 mg/dL"

    monkeypatch.setattr(_document_worker, "open_ocr", SyntheticOCR)
    image = SimpleNamespace(image=Image.new("RGB", (10, 10)))
    scan = SimpleNamespace(images=[image], extract_text=lambda: "")
    assert _document_worker.read_pages([scan], True)["pages"] == [page("Glucose 88 mg/dL", "ocr")]
    assert _document_worker.ocr_page(SimpleNamespace(images=[image, image])) == ("", "unsupported_scan")
