"""Patient-scoped storage and metadata for non-PDF medical attachments."""

from datetime import datetime, timezone
from hashlib import sha256
import json
from typing import Literal, get_args
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from .document_integration import AuditRecord, scoped_actor
from .document_lifecycle import DocumentServiceError, verify_integrity
from .document_storage import MAX_BYTES
from .medical_file_validation import dicom_category_error, validate_attachment


Category = Literal["lab_report", "prescription", "radiology_report", "chest_xray", "echocardiography",
                   "ecg_report", "kidney_ultrasound", "kidney_ct", "liver_ultrasound", "liver_ct",
                   "cardiac_ct_mri", "other_document", "other_imaging"]
Conflict = Literal["patient_identity_concern", "study_identity_concern"]
MAX_FILES = 4
DEFAULT_REQUEST_BYTES = 12 * 1024 * 1024 + 65536


class MedicalFileOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    file_id: UUID
    patient_id: str
    display_name: str
    mime: Literal["image/jpeg", "image/png", "application/dicom"]
    category: Category
    digest: str
    byte_count: int
    uploaded_at: datetime
    expires_at: datetime
    uploader_id: str
    study_uid: str | None
    series_uid: str | None
    sop_uid: str | None
    modality: str | None = None
    modality_status: Literal["dicom_metadata", "unverified", "legacy_incompatible"]
    body_part: str | None = None
    study_date: str | None = None
    study_time: str | None = None
    height: int | None = None
    width: int | None = None
    frames: int | None = None
    pixel_data_present: bool | None = None
    patient_identity: Literal["matching_tag", "not_documented"] | None = None
    processing_state: Literal["metadata_extracted"] = "metadata_extracted"
    review_state: Literal["awaiting_review", "metadata_conflict"]
    conflict_code: Conflict | None


class UploadItem(BaseModel):
    file: MedicalFileOutput
    duplicate: bool


def _output(row) -> MedicalFileOutput:
    fields = {key: row[key] for key in MedicalFileOutput.model_fields if key in row}
    status = "unverified"
    if row["mime"] == "application/dicom":
        status = ("legacy_incompatible" if dicom_category_error(row["category"], row["technical"].get("modality"))
                  else "dicom_metadata")
    return MedicalFileOutput(**fields, **row["technical"], modality_status=status)


def _active(row):
    if row["expires_at"] <= datetime.now(timezone.utc):
        raise DocumentServiceError("document_expired")


class MedicalFileService:
    def __init__(self, repository, storage, retention, *, max_file_size=MAX_BYTES,
                 max_request_size=DEFAULT_REQUEST_BYTES, max_files=MAX_FILES):
        if (not storage or not retention or not 1 <= max_file_size <= MAX_BYTES
                or not max_file_size <= max_request_size <= DEFAULT_REQUEST_BYTES or not 1 <= max_files <= MAX_FILES):
            raise ValueError("invalid_attachment_configuration")
        self.repository, self.storage, self.retention = repository, storage, retention
        self.max_file_size, self.max_request_size, self.max_files = max_file_size, max_request_size, max_files

    @staticmethod
    def _scope(patient_id):
        if not patient_id or len(patient_id) > 128 or not patient_id.isprintable() or patient_id != patient_id.strip():
            raise DocumentServiceError("invalid_input")

    def upload(self, token, patient_id, category: Category, attachments: list[tuple[str, str, bytes]]) -> list[UploadItem]:
        self._scope(patient_id)
        if category not in get_args(Category):
            raise DocumentServiceError("invalid_input")
        if not 1 <= len(attachments) <= self.max_files:
            raise DocumentServiceError("payload_too_large")
        if any(len(data) > self.max_file_size for _, _, data in attachments) or sum(
            len(data) for _, _, data in attachments
        ) > self.max_request_size:
            raise DocumentServiceError("payload_too_large")
        staged = []
        try:
            with self.repository.transaction() as tx:
                scoped_actor(tx, token, patient_id)
                tx.lock_upload_scope(patient_id)
                actor = scoped_actor(tx, token, patient_id)
                rows = [self._save(tx, patient_id, actor.actor_id, category, *item, staged) for item in attachments]
                scoped_actor(tx, token, patient_id)
            return rows
        except IntegrityError:
            self._cleanup(patient_id, staged)
            raise DocumentServiceError("study_metadata_conflict") from None
        except (OSError, SQLAlchemyError):
            self._cleanup(patient_id, staged)
            raise DocumentServiceError("temporarily_unavailable") from None
        except Exception:
            self._cleanup(patient_id, staged)
            raise

    def _save(self, tx, patient, actor, category, filename, declared, content, staged):
        mime, name, technical = validate_attachment(content, declared, filename, patient)
        if mime == "application/dicom" and (error := dicom_category_error(category, technical.get("modality"))):
            raise DocumentServiceError(error)
        digest = sha256(content).hexdigest()
        existing = tx.execute("""
            SELECT * FROM medtwin_medical_files WHERE patient_id = :patient AND digest = :digest
        """, patient=patient, digest=digest).mappings().one_or_none()
        now = datetime.now(timezone.utc)
        if existing is not None:
            _active(existing)
            if existing["category"] != category:
                raise DocumentServiceError("version_conflict")
            tx.audit(AuditRecord(patient, existing["file_id"], actor, "medical_file_duplicate", now), 200)
            return UploadItem(file=_output(existing), duplicate=True)
        study, series, sop = (technical.pop(key, None) for key in ("study_uid", "series_uid", "sop_uid"))
        if study:
            self._associate(tx, patient, study, series)
            # Do not return another patient's identifiers on a global SOP collision.
            if tx.execute("SELECT 1 FROM medtwin_medical_files WHERE sop_uid = :sop",
                          sop=sop).scalar_one_or_none() is not None:
                raise DocumentServiceError("study_metadata_conflict")
        file_id = uuid4()
        expiry = self.retention.expires_at(patient, category, now)
        reference = self.storage.stage(patient, file_id, content, digest)
        staged.append((file_id, reference))
        row = tx.execute("""
            INSERT INTO medtwin_medical_files
            (patient_id, file_id, display_name, mime, category, digest, blob_reference, byte_count,
             uploaded_at, expires_at, uploader_id, study_uid, series_uid, sop_uid, technical)
            VALUES (:patient, :file, :name, :mime, :category, :digest, :reference, :size,
                    :now, :expiry, :actor, :study, :series, :sop, CAST(:technical AS jsonb))
            RETURNING *
        """, patient=patient, file=file_id, name=name, mime=mime, category=category, digest=digest,
            reference=reference, size=len(content), now=now, expiry=expiry, actor=actor, study=study, series=series,
            sop=sop, technical=json.dumps(technical)).mappings().one()
        tx.audit(AuditRecord(patient, file_id, actor, "medical_file_upload", now), 201)
        return UploadItem(file=_output(row), duplicate=False)

    @staticmethod
    def _associate(tx, patient, study, series):
        tx.execute("""
            INSERT INTO medtwin_imaging_studies (study_uid, patient_id)
            VALUES (:study, :patient) ON CONFLICT (study_uid) DO NOTHING
        """, study=study, patient=patient)
        found = tx.execute("""
            SELECT 1 FROM medtwin_imaging_studies WHERE study_uid = :study AND patient_id = :patient
        """, study=study, patient=patient).scalar_one_or_none()
        if found is None:
            raise DocumentServiceError("study_metadata_conflict")
        tx.execute("""
            INSERT INTO medtwin_imaging_series (series_uid, patient_id, study_uid)
            VALUES (:series, :patient, :study) ON CONFLICT (series_uid) DO NOTHING
        """, series=series, patient=patient, study=study)
        found = tx.execute("""
            SELECT 1 FROM medtwin_imaging_series
            WHERE series_uid = :series AND patient_id = :patient AND study_uid = :study
        """, series=series, patient=patient, study=study).scalar_one_or_none()
        if found is None:
            raise DocumentServiceError("study_metadata_conflict")

    def _cleanup(self, patient, staged):
        if not staged:
            return
        try:
            with self.repository.transaction() as tx:
                tx.lock_upload_scope(patient)
                for file_id, reference in staged:
                    if tx.execute("""
                        SELECT 1 FROM medtwin_medical_files WHERE patient_id=:patient AND file_id=:file
                    """, patient=patient, file=file_id).scalar_one_or_none() is None:
                        self.storage.purge(patient, file_id, reference)
        except (OSError, SQLAlchemyError, DocumentServiceError):
            # Unknown commit outcomes retain the object for grace-period reconciliation.
            pass

    @staticmethod
    def _record(tx, patient, file_id, *, lock=False):
        statement = "SELECT * FROM medtwin_medical_files WHERE patient_id=:patient AND file_id=:file"
        row = tx.execute(statement + (" FOR UPDATE" if lock else " FOR SHARE"),
                         patient=patient, file=file_id).mappings().one_or_none()
        if row is None:
            raise DocumentServiceError("not_found")
        _active(row)
        return row

    def list(self, token, patient_id, limit):
        self._scope(patient_id)
        if type(limit) is not int or not 1 <= limit <= 100:
            raise DocumentServiceError("invalid_input")
        with self.repository.transaction() as tx:
            scoped_actor(tx, token, patient_id)
            rows = tx.execute("""
                SELECT * FROM medtwin_medical_files WHERE patient_id=:patient AND expires_at > clock_timestamp()
                ORDER BY uploaded_at DESC, file_id DESC LIMIT :limit
            """, patient=patient_id, limit=limit).mappings()
            return [_output(row) for row in rows]

    def detail(self, token, patient_id, file_id):
        self._scope(patient_id)
        with self.repository.transaction() as tx:
            scoped_actor(tx, token, patient_id)
            return _output(self._record(tx, patient_id, file_id))

    def download(self, token, patient_id, file_id):
        self._scope(patient_id)
        with self.repository.transaction() as tx:
            actor = scoped_actor(tx, token, patient_id)
            row = self._record(tx, patient_id, file_id)
            if row["review_state"] == "metadata_conflict":
                raise DocumentServiceError("study_metadata_conflict")
            content = self.storage.read(patient_id, file_id, row["blob_reference"])
            if len(content) != row["byte_count"]:
                raise DocumentServiceError("integrity_failure")
            verify_integrity(content, row["digest"])
            _active(row)
            scoped_actor(tx, token, patient_id)
            tx.audit(AuditRecord(patient_id, file_id, actor.actor_id, "medical_file_download",
                                 datetime.now(timezone.utc)), 200)
            return row["mime"], content

    def flag(self, token, patient_id, file_id, conflict: Conflict):
        self._scope(patient_id)
        with self.repository.transaction() as tx:
            actor = scoped_actor(tx, token, patient_id)
            tx.lock_upload_scope(patient_id)
            # Serialize a conflict hold with review/publication against a linked document.
            tx.execute("SELECT medtwin_lock_document(:patient, :file)", patient=patient_id, file=file_id)
            prior = self._record(tx, patient_id, file_id, lock=True)
            if prior["review_state"] == "metadata_conflict":
                if prior["conflict_code"] != conflict:
                    raise DocumentServiceError("version_conflict")
                return _output(prior)
            row = tx.execute("""
                UPDATE medtwin_medical_files SET review_state='metadata_conflict', conflict_code=:conflict
                WHERE patient_id=:patient AND file_id=:file RETURNING *
            """, patient=patient_id, file=file_id, conflict=conflict).mappings().one()
            tx.audit(AuditRecord(patient_id, file_id, actor.actor_id, "medical_file_flagged",
                                 datetime.now(timezone.utc)), 200)
            return _output(row)
