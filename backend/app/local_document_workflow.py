"""Compose the isolated, authenticated document workflow without a background scheduler."""
from pathlib import Path
import os
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

from . import workspace
from .clinical_publication_postgres import PostgresClinicalPublication
from .config import get_settings, read_secret
from .document_extraction_routes import PostgresDocumentExtraction, build_document_extraction_router
from .document_integration import DocumentIntegration, run_extraction
from .document_postgres import PostgresDocumentRepository
from .document_routes import DocumentRoute, build_router
from .document_storage import FixedDocumentRetention, PrivateFileStorage
from .medical_file_routes import build_medical_file_router
from .medical_file_service import MedicalFileService
from .patient_evidence_view import PatientEvidenceView, build_patient_evidence_router
from .research_routes import require_loopback
from .scan_report_association import ScanReportAssociation, build_scan_association_router


RUN_PATH = workspace.DOCUMENT_PREFIX + "/{document_id}/extraction/run"


def mount_workflow(app, documents, worker, projection, storage, retention, *, publisher=None):
    router = APIRouter(dependencies=[Depends(require_loopback)])
    service = DocumentIntegration(documents, documents, storage=storage, retention=retention)
    router.include_router(build_router(service, enable_binary=True))
    router.include_router(build_medical_file_router(MedicalFileService(documents, storage, retention)))
    router.include_router(build_document_extraction_router(PostgresDocumentExtraction(documents), publisher=publisher))
    router.include_router(build_scan_association_router(ScanReportAssociation(documents)))
    router.include_router(build_patient_evidence_router(PatientEvidenceView(projection, audit_repository=documents)))

    execution = APIRouter(route_class=DocumentRoute, dependencies=[Depends(workspace.authorize)])

    @execution.post(RUN_PATH)
    def extract(request: Request, patient_id: str, document_id: UUID):
        token = request.cookies.get(workspace.COOKIE)
        service.status(token, patient_id, document_id)
        run_extraction(worker, storage, patient_id, document_id, enable_ocr=True, isolated=True)
        return {"status": service.status(token, patient_id, document_id).document.state}

    router.include_router(execution)
    app.include_router(router)


def configured_workflow(app):
    if os.getenv("MEDTWIN_LOCAL_DOCUMENT_WORKFLOW") != "1":
        return
    if (not workspace.AUTH_ENABLED or not workspace.COOKIE_SECURE or os.name != "posix"
            or os.geteuid() == 0 or os.getenv("MEDTWIN_STORAGE", "postgres") != "postgres"
            or os.getenv("MEDTWIN_LOCAL_RESEARCH_DATA_ONLY") != "1"):
        raise RuntimeError("Local document workflow requires non-root POSIX, secure authentication and synthetic scope")
    from .clinical_grants import role_permissions_ok
    from .database import engine
    from .deployment_readiness import check_workspace

    publication = os.getenv("MEDTWIN_LOCAL_DOCUMENT_PUBLICATION") == "1"
    secret_names = {"worker": "MEDTWIN_WORKER_DATABASE_URL", "projection": "MEDTWIN_PROJECTION_DATABASE_URL"}
    if publication:
        secret_names["publisher"] = "MEDTWIN_PUBLICATION_DATABASE_URL"
    urls = {"workspace": make_url(get_settings().database_url)}
    for role, secret in secret_names.items():
        urls[role] = make_url(read_secret(secret, file_only=True) or "")
    if (any(url.drivername != "postgresql+psycopg" or url.host not in {"localhost", "127.0.0.1", "::1"}
            or url.query for url in urls.values())
            or len({(url.host, url.port or 5432, url.database) for url in urls.values()}) != 1
            or len({url.username for url in urls.values()}) != len(urls)):
        raise RuntimeError("Local document workflow requires separate roles on one loopback database")
    check_workspace()
    engines = {"workspace": engine, **{role: create_engine(urls[role], hide_parameters=True)
                                       for role in secret_names}}
    schemas = set()
    for role, bind in engines.items():
        with bind.connect() as connection:
            schemas.add(connection.exec_driver_sql("SELECT current_schema()").scalar_one())
            if not role_permissions_ok(connection, role):
                raise RuntimeError("Local document workflow runtime grants failed verification")
    if len(schemas) != 1 or schemas & {None, "public", "pg_catalog", "information_schema"}:
        raise RuntimeError("Local document workflow requires one dedicated schema")
    key = bytes.fromhex(read_secret("MEDTWIN_CURSOR_SIGNING_KEY", file_only=True) or "")
    scope = bytes.fromhex(read_secret("MEDTWIN_STORAGE_SCOPE_KEY", file_only=True) or "")
    if key == scope:
        raise RuntimeError("Distinct storage and cursor keys are required")
    repository = {role: PostgresDocumentRepository(bind, key) for role, bind in engines.items()}
    retention = FixedDocumentRetention(int(os.getenv("MEDTWIN_DOCUMENT_RETENTION_DAYS", "2")))
    storage = PrivateFileStorage(Path(os.getenv("MEDTWIN_PRIVATE_DOCUMENT_ROOT", "")), scope)
    mount_workflow(app, repository["workspace"], repository["worker"], repository["projection"], storage, retention,
                   publisher=PostgresClinicalPublication(repository["publisher"]) if publication else None)

    @app.on_event("shutdown")
    def close_workflow():
        storage.close()
        for role in secret_names:
            engines[role].dispose()
