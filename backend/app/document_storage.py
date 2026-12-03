"""POSIX private document storage for an operator-provisioned encrypted volume."""

from datetime import datetime, timedelta
from hashlib import sha256
from hmac import compare_digest, digest
import os
from pathlib import Path
import re
import stat
from uuid import UUID, uuid4

from .document_lifecycle import DocumentServiceError, verify_integrity

MAX_BYTES = 6 * 1024 * 1024


class PrivateFileStorage:
    """No URL mapping. Only the storage service account may access the root."""

    def __init__(self, root: Path, scope_key: bytes):
        if os.name != "posix" or len(scope_key) < 32 or not root.is_absolute():
            raise DocumentServiceError("private_storage_configuration")
        self.scope_key = scope_key
        self.fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        info = os.fstat(self.fd)
        if info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o700:
            self.close()
            raise DocumentServiceError("private_storage_permissions")

    def close(self) -> None:
        os.close(self.fd)

    def _name(self, patient_id: str, document_id: UUID, reference: str) -> str:
        if not re.fullmatch(r"[a-f0-9]{32}\.[a-f0-9]{64}", reference):
            raise DocumentServiceError("not_found")
        name, signature = reference.split(".")
        message = f"{document_id.hex}/{name}/{patient_id}".encode()
        expected = digest(self.scope_key, message, "sha256").hex()
        if not compare_digest(expected, signature):
            raise DocumentServiceError("not_found")
        return name

    def stage(self, patient_id: str, document_id: UUID, content: bytes, digest_hex: str) -> str:
        if len(content) > MAX_BYTES:
            raise DocumentServiceError("payload_too_large")
        verify_integrity(content, digest_hex)
        name = uuid4().hex
        temporary = ".stage-" + name
        message = f"{document_id.hex}/{name}/{patient_id}".encode()
        reference = f"{name}.{digest(self.scope_key, message, 'sha256').hex()}"
        with os.fdopen(os.open(
            temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=self.fd,
        ), "wb") as destination:
            try:
                destination.write(content)
                destination.flush()
                os.fsync(destination.fileno())
                os.link(temporary, name, src_dir_fd=self.fd, dst_dir_fd=self.fd, follow_symlinks=False)
            finally:
                os.unlink(temporary, dir_fd=self.fd)
        os.fsync(self.fd)
        return reference

    def read(self, patient_id: str, document_id: UUID, reference: str) -> bytes:
        name = self._name(patient_id, document_id, reference)
        descriptor = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=self.fd)
        with os.fdopen(descriptor, "rb") as source:
            info = os.fstat(source.fileno())
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
                    or stat.S_IMODE(info.st_mode) != 0o600 or info.st_size > MAX_BYTES):
                raise DocumentServiceError("integrity_failure")
            content = source.read(MAX_BYTES + 1)
            if len(content) > MAX_BYTES:
                raise DocumentServiceError("integrity_failure")
            return content

    def purge(self, patient_id: str, document_id: UUID, reference: str) -> None:
        name = self._name(patient_id, document_id, reference)
        try:
            os.unlink(name, dir_fd=self.fd)
        except FileNotFoundError:
            pass
        os.fsync(self.fd)

    def reconcile_orphans(self, referenced_names: set[str], older_than: datetime) -> int:
        """Call only under the PostgreSQL exclusive storage-maintenance lock."""
        count = 0
        for name in os.listdir(self.fd):
            if not re.fullmatch(r"(?:\.stage-)?[a-f0-9]{32}", name) or name in referenced_names:
                continue
            info = os.stat(name, dir_fd=self.fd, follow_symlinks=False)
            if stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid() and info.st_mtime < older_than.timestamp():
                os.unlink(name, dir_fd=self.fd)
                count += 1
        os.fsync(self.fd)
        return count


class FixedDocumentRetention:
    def __init__(self, days: int):
        if type(days) is not int or not 1 <= days <= 3650:
            raise DocumentServiceError("invalid_retention")
        self.duration = timedelta(days=days)

    def expires_at(self, patient_id: str, kind: str, received_at: datetime) -> datetime:
        return received_at + self.duration
