from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
from struct import pack

from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image
import pytest

from app import workspace
from app.document_lifecycle import DocumentServiceError
from app.document_postgres import PostgresDocumentTransaction
from app.medical_file_routes import build_medical_file_router
from app.medical_file_service import MedicalFileService
from app.medical_file_validation import validate_attachment
from test_document_postgres import PATIENT, SESSION, postgres_docs


PATH = f"/v2/patients/{PATIENT}/medical-files"


def image(kind="PNG", size=(9, 8), color="white"):
    buf = BytesIO()
    Image.new("RGB", size, color).save(buf, format=kind)
    return buf.getvalue()


def element(group, tag, vr, value):
    if isinstance(value, str):
        value = value.encode()
        if len(value) % 2:
            value += b"\x00" if vr == b"UI" else b" "
    header = b"\x00\x00" + pack("<I", len(value)) if vr in (b"OB", b"OW") else pack("<H", len(value))
    return pack("<HH", group, tag) + vr + header + value


def dicom(*, patient=None, study="2.25.1", series="2.25.2", sop="2.25.3", metadata=False,
          syntax="1.2.840.10008.1.2.1", modality="CT"):
    sop_class = "1.2.840.10008.5.1.4.1.1.2"
    meta = b"".join(element(2, tag, vr, value) for tag, vr, value in [
        (1, b"OB", b"\0\1"), (2, b"UI", sop_class), (3, b"UI", sop), (16, b"UI", syntax), (18, b"UI", "2.25.999"),
    ])
    body = [(8, 22, b"UI", sop_class), (8, 24, b"UI", sop),
            (32, 13, b"UI", study), (32, 14, b"UI", series)]
    if modality is not None:
        body.append((8, 96, b"CS", modality))
    if patient:
        body.append((16, 32, b"LO", patient))
    if metadata:
        body += [(8, 32, b"DA", "20260210"), (24, 21, b"CS", "CHEST"),
                 (40, 16, b"US", b"\x02\0"), (40, 17, b"US", b"\x02\0"),
                 (0x7FE0, 16, b"OW", b"\0" * 8)]
    return bytes(128) + b"DICM" + element(2, 0, b"UL", pack("<I", len(meta))) + meta + b"".join(
        element(*part) for part in sorted(body)
    )


@pytest.fixture
def harness(postgres_docs, monkeypatch):
    engine, repo, workflow = postgres_docs
    service = MedicalFileService(repo, workflow.storage, workflow.retention, max_file_size=4096,
                                 max_request_size=8192, max_files=2)
    monkeypatch.setattr(workspace, "AUTH_ENABLED", True)
    monkeypatch.setattr(workspace, "engine", engine)
    monkeypatch.setattr(workspace, "state_connection", engine.connect)
    app = FastAPI()
    app.include_router(build_medical_file_router(service))
    with TestClient(app, cookies={workspace.COOKIE: SESSION}) as client:
        yield engine, repo, workflow, service, client


@pytest.mark.parametrize("content,filename,mime,code", [
    (b"plain data", "report.png", "image/png", "unsupported_media_type"),
    (image(), "report.jpg", "image/png", "format_mismatch"),
    (image(), "report.png", "image/jpeg", "format_mismatch"),
    (image()[:-2], "report.png", "image/png", "malformed_medical_file"),
    (image(size=(4097, 1)), "report.png", "image/png", "image_dimensions_exceeded"),
    (image(), "../report.png", "image/png", "invalid_input"),
    (image(), "C:\\report.png", "image/png", "invalid_input"),
    (dicom(syntax="1.2.840.10008.1.2"), "report.dcm", "application/dicom", "unsupported_dicom_profile"),
    (dicom()[:-1], "report.dcm", "application/dicom", "malformed_medical_file"),
    (dicom(patient="unrelated"), "report.dcm", "application/dicom", "patient_metadata_conflict"),
])
def test_reject_unsafe_files(content, filename, mime, code):
    with pytest.raises(DocumentServiceError, match=code):
        validate_attachment(content, mime, filename, PATIENT)


def post(client, filename, content, mime, *, path=PATH, category="lab_report", **kwargs):
    return client.post(path, files={"file": (filename, content, mime)}, data={"category": category}, **kwargs)


def test_route_absent_on_main_app():
    from app.main import app
    assert not any("/medical-files" in path for path in app.openapi()["paths"])


def test_raster_upload_status_listing_download_duplicate_and_flag(harness):
    engine, _, _, _, client = harness
    content = image()
    response = post(client, "camera.png", content, "image/png")
    assert response.status_code == 201, response.text
    metadata = response.json()["file"]
    uri = f"{PATH}/{metadata['file_id']}"
    assert metadata["digest"] == sha256(content).hexdigest()
    assert metadata["width"] == 9 and metadata["modality"] is None
    assert metadata["uploader_id"] == "synthetic-doctor"
    assert "blob_reference" not in metadata
    jpeg = post(client, "export.jpeg", image("JPEG"), "image/jpeg", category="chest_xray")
    assert jpeg.status_code == 201 and jpeg.json()["file"]["study_uid"] is None
    assert client.get(f"{uri}/status").json() == client.get(uri).json() == metadata
    assert len(client.get(PATH).json()) == 2
    original = client.get(f"{uri}/original")
    assert original.content == content and original.headers["cache-control"] == "no-store"
    assert original.headers["content-disposition"] == 'attachment; filename="medical-file.png"'
    replay = post(client, "same-bytes.png", content, "image/png")
    assert replay.status_code == 200 and replay.json() == {"file": metadata, "duplicate": True}
    assert post(client, "same.png", content, "image/png", category="other_document").status_code == 409
    assert client.post(f"{uri}/flags", json={"code": "patient_identity_concern"}).json()["review_state"] == "metadata_conflict"
    assert client.post(f"{uri}/flags", json={"code": "study_identity_concern"}).status_code == 409
    assert client.get(f"{uri}/original").status_code == 409
    with engine.connect() as conn:
        assert conn.exec_driver_sql("SELECT count(*) FROM medtwin_medical_files").scalar_one() == 2
        assert conn.exec_driver_sql("SELECT count(*) FROM medtwin_documents").scalar_one() == 0


def test_session_origin_role_assignment_and_cross_patient(harness):
    engine, _, _, _, client = harness
    png = image()
    client.cookies.clear()
    assert post(client, "camera.png", png, "image/png").status_code == 401
    client.cookies.set(workspace.COOKIE, "research")
    assert post(client, "camera.png", png, "image/png").status_code == 403
    client.cookies.set(workspace.COOKIE, SESSION)
    assert post(client, "camera.png", png, "image/png", headers={"Origin": "https://outside.invalid"}).status_code == 403
    assert post(client, "camera.png", png, "image/png", path=PATH.replace(PATIENT, "synthetic-b")).status_code == 404
    file_id = post(client, "camera.png", png, "image/png").json()["file"]["file_id"]
    uri = f"{PATH}/{file_id}/original"
    assert client.get(uri, headers={"Origin": "https://outside.invalid"}).status_code == 403
    client.cookies.set(workspace.COOKIE, "research")
    assert client.get(uri).status_code == 403
    client.cookies.set(workspace.COOKIE, SESSION)
    with engine.begin() as conn:
        conn.exec_driver_sql("INSERT INTO medtwin_assignments VALUES ('synthetic-doctor', 'synthetic-b')")
    assert client.get(uri.replace(PATIENT, "synthetic-b")).status_code == 404
    with engine.begin() as conn:
        conn.exec_driver_sql("DELETE FROM medtwin_assignments WHERE patient_id = 'synthetic-a'")
    assert client.get(uri).status_code == 404


def test_dicom_grouping_conflicts_and_missing_metadata(harness):
    engine, _, _, _, client = harness
    category = "kidney_ct"
    for name, content in (
        ("instance", dicom(patient=PATIENT, metadata=True)),
        ("instance2.dcm", dicom(sop="2.25.4")),
        ("instance3.dcm", dicom(series="2.25.5", sop="2.25.6")),
    ):
        response = post(client, name, content, "application/dicom", category=category)
        assert response.status_code == 201, response.text
        row = response.json()["file"]
        assert row["study_uid"] == "2.25.1"
        if name == "instance":
            assert (row["modality"], row["study_date"], row["pixel_data_present"]) == ("CT", "2026-02-10", True)
        else:
            assert row["modality"] == "CT" and row["study_date"] is None
            assert row["patient_identity"] == "not_documented"
    assert post(client, "dup.dcm", dicom(), "application/dicom", category=category).status_code == 409
    conflict = post(client, "wrong.dcm", dicom(patient="unrelated"), "application/dicom", category=category)
    assert conflict.status_code == 409 and "unrelated" not in conflict.text
    assert conflict.json()["error"]["code"] == "patient_metadata_conflict"
    with engine.begin() as conn:
        assert conn.exec_driver_sql("SELECT count(*) FROM medtwin_imaging_series").scalar_one() == 2
        conn.exec_driver_sql("INSERT INTO medtwin_assignments VALUES ('synthetic-doctor', 'synthetic-b')")
    assert post(client, "wrong.dcm", dicom(sop="2.25.7"), "application/dicom", category=category,
                path=PATH.replace(PATIENT, "synthetic-b")).json()["error"]["code"] == "study_metadata_conflict"


def test_dicom_category_modality_contract_and_atomic_rejection(harness):
    engine, repo, workflow, _, client = harness

    xray = post(client, "chest.dcm", dicom(study="2.25.30", sop="2.25.31", modality="DX"),
                "application/dicom", category="chest_xray")
    assert xray.status_code == 201, xray.text
    assert xray.json()["file"]["modality"] == "DX"
    assert xray.json()["file"]["category"] == "chest_xray"
    assert xray.json()["file"]["modality_status"] == "dicom_metadata"

    ct = post(client, "ct.dcm", dicom(study="2.25.40", series="2.25.42", sop="2.25.41", modality="CT"),
              "application/dicom", category="other_imaging")
    assert ct.status_code == 201, ct.text
    assert ct.json()["file"]["modality"] == "CT"

    before = client.get(PATH).json()
    before_studies = len(before)
    mismatch = post(client, "mislabelled.dcm", dicom(study="2.25.50", sop="2.25.51", modality="CT"),
                    "application/dicom", category="chest_xray")
    assert mismatch.status_code == 422
    assert mismatch.json()["error"]["code"] == "modality_category_mismatch"
    assert post(client, "missing-modality.dcm", dicom(study="2.25.60", sop="2.25.61", modality=None),
                "application/dicom", category="other_imaging").json()["error"]["code"] == "missing_dicom_modality"
    assert post(client, "unsupported-modality.dcm", dicom(study="2.25.70", sop="2.25.71", modality="ZZ"),
                "application/dicom", category="other_imaging").json()["error"]["code"] == "unsupported_dicom_modality"
    assert post(client, "unknown-category.dcm", dicom(study="2.25.80", sop="2.25.81"),
                "application/dicom", category="unknown_category").json()["error"]["code"] == "invalid_input"
    assert len(client.get(PATH).json()) == before_studies

    batch = client.post(f"{PATH}/batch", data={"category": "kidney_ct"}, files=[
        ("files", ("valid-ct.dcm",
                   dicom(study="2.25.90", series="2.25.91", sop="2.25.92"), "application/dicom")),
        ("files", ("incompatible-xray.dcm",
                   dicom(study="2.25.93", series="2.25.94", sop="2.25.95", modality="DX"),
                   "application/dicom")),
    ])
    assert batch.status_code == 422
    assert batch.json()["error"]["code"] == "modality_category_mismatch"
    assert len(client.get(PATH).json()) == before_studies
    with engine.connect() as connection:
        assert connection.exec_driver_sql(
            "SELECT count(*) FROM medtwin_medical_files"
        ).scalar_one() == before_studies
        assert connection.exec_driver_sql(
            "SELECT count(*) FROM medtwin_imaging_studies WHERE study_uid IN ('2.25.90', '2.25.93')"
        ).scalar_one() == 0


def test_batch_limits_atomic_validation_and_replay(harness):
    _, _, _, _, client = harness
    files = [("files", ("cam.png", image(), "image/png")),
             ("files", ("cam2.png", image(color="black"), "image/png"))]
    def batch(parts):
        return client.post(f"{PATH}/batch", files=parts, data={"category": "lab_report"})
    assert batch(files + files).status_code == 413
    assert post(client, "large.png", b"x" * 4097, "image/png").status_code == 413
    assert post(client, "large.png", b"x" * 8193, "image/png").status_code == 413
    assert batch([files[0], ("files", ("fake.png", b"bad", "image/png"))]).status_code == 415
    assert client.get(PATH).json() == []
    assert batch(files).status_code == 201
    assert batch(files).status_code == 200


@pytest.mark.parametrize("failure", ["audit", "storage"])
def test_batch_rollback_removes_all_staged_originals(harness, monkeypatch, tmp_path, failure):
    engine, _, workflow, _, client = harness
    if failure == "audit":
        def fail(*args):
            raise OSError("private/storage/path")
        monkeypatch.setattr(PostgresDocumentTransaction, "audit", fail)
    else:
        stage = workflow.storage.stage
        def fail(patient, file_id, data, digest):
            if data == image(color="black"):
                raise OSError("private/storage/path")
            return stage(patient, file_id, data, digest)
        monkeypatch.setattr(workflow.storage, "stage", fail)
    response = client.post(f"{PATH}/batch", data={"category": "lab_report"}, files=[
        ("files", ("first.png", image(), "image/png")),
        ("files", ("second.png", image(color="black"), "image/png")),
    ])
    assert response.status_code == 503 and "private" not in response.text
    with engine.connect() as conn:
        assert conn.exec_driver_sql("SELECT count(*) FROM medtwin_medical_files").scalar_one() == 0
    assert list((tmp_path / "spool").iterdir()) == []


def test_concurrent_duplicates_and_download_integrity(harness, tmp_path):
    _, _, _, service, client = harness
    def upload():
        return service.upload(SESSION, PATIENT, "lab_report", [("camera.png", "image/png", image())])[0]
    with ThreadPoolExecutor(max_workers=2) as pool:
        left, right = [task.result() for task in [pool.submit(upload), pool.submit(upload)]]
    assert left.file.file_id == right.file.file_id
    assert sorted([left.duplicate, right.duplicate]) == [False, True]
    (next((tmp_path / "spool").iterdir())).write_bytes(b"tampered")
    response = client.get(f"{PATH}/{left.file.file_id}/original")
    assert response.status_code == 503 and b"tampered" not in response.content
