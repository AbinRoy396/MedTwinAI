"""Opt-in Linux component probe. Run as the intended non-root service user."""

from datetime import datetime, timedelta, timezone
import errno
from hashlib import sha256
import os
from pathlib import Path
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from uuid import uuid4

from ai.ehr import document_processing
from ai.ehr.document_sandbox import isolated_worker_command
from app.document_lifecycle import DocumentServiceError, verify_integrity
from app.document_storage import PrivateFileStorage


@unittest.skipUnless(sys.platform.startswith("linux") and os.geteuid() != 0, "Requires non-root Linux")
class LinuxDocumentProbe(unittest.TestCase):
    def test_private_storage_and_scope(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            root.chmod(0o755)
            key = b"synthetic-storage-probe-key-0123456789"
            with self.assertRaisesRegex(DocumentServiceError, "private_storage_permissions"):
                PrivateFileStorage(root, key)
            root.chmod(0o700)
            store = PrivateFileStorage(root, key)
            try:
                doc = uuid4()
                data = b"synthetic document"
                checksum = sha256(data).hexdigest()
                reference = store.stage("synthetic-a", doc, data, checksum)
                file = root / reference.split(".")[0]
                self.assertEqual(file.stat().st_mode & 0o777, 0o600)
                with self.assertRaisesRegex(DocumentServiceError, "not_found"):
                    store.read("synthetic-b", doc, reference)
                self.assertEqual(store.read("synthetic-a", doc, reference), data)
                file.write_bytes(b"tampered")
                with self.assertRaisesRegex(DocumentServiceError, "integrity_failure"):
                    verify_integrity(store.read("synthetic-a", doc, reference), checksum)
                store.purge("synthetic-a", doc, reference)
                store.purge("synthetic-a", doc, reference)
                self.assertFalse(file.exists())
            finally:
                store.close()

    def test_storage_interruption_and_orphan_cleanup(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            store = PrivateFileStorage(root, b"synthetic-storage-probe-key-0123456789")
            try:
                data = b"synthetic document"
                checksum = sha256(data).hexdigest()
                with patch("app.document_storage.os.fsync", side_effect=OSError(errno.ENOSPC, "synthetic full disk")):
                    with self.assertRaises(OSError):
                        store.stage("synthetic-a", uuid4(), data, checksum)
                self.assertEqual(list(root.iterdir()), [])
                name = store.stage("synthetic-a", uuid4(), data, checksum).split(".")[0]
                old = (datetime.now(timezone.utc) - timedelta(hours=2)).timestamp()
                os.utime(root / name, (old, old))
                cutoff = datetime.now(timezone.utc) - timedelta(hours=1)
                self.assertEqual(store.reconcile_orphans({name}, cutoff), 0)
                self.assertEqual(store.reconcile_orphans(set(), cutoff), 1)
            finally:
                store.close()

    def _limited_worker(self, operation):
        worker = Path(document_processing.__file__).with_name("_document_worker.py")
        probe = """
import runpy
import sys
def allocate(*args):
    bytearray(400 * 1024 * 1024)
def busy(*args):
    while True:
        pass
worker = runpy.run_path(sys.argv[1])
worker["main"].__globals__["extract"] = {"memory": allocate, "cpu": busy}[sys.argv[2]]
sys.argv = [sys.argv[1], "native"]
worker["main"]()
"""
        return subprocess.run([sys.executable, "-I", "-c", probe, str(worker), operation],
                              input=b"", capture_output=True, timeout=17)

    def _sandboxed_worker(self, operation):
        worker = Path(document_processing.__file__).with_name("_document_worker.py")
        with TemporaryDirectory() as folder:
            script = Path(folder) / "resource_probe.py"
            script.write_text(
                "import sys\nworker = {'__name__': 'probe_worker'}\n"
                f"exec({worker.read_text(encoding='utf-8')!r}, worker)\n"
                "def allocate(*args): bytearray(400 * 1024 * 1024)\n"
                "def busy(*args):\n    while True: pass\n"
                "worker['extract'] = {'memory': allocate, 'cpu': busy}[sys.argv[1]]\n"
                "sys.argv = [sys.argv[0], 'native']\nworker['main']()\n",
                encoding="utf-8",
            )
            return subprocess.run(isolated_worker_command(script, operation), input=b"",
                                  capture_output=True, timeout=17)

    def _probe_worker(self, operation):
        if os.getenv("MEDTWIN_DOCUMENT_LINUX_DEPLOYMENT_TEST") == "1":
            return self._sandboxed_worker(operation)
        return self._limited_worker(operation)

    def test_worker_memory_cap(self):
        process = self._probe_worker("memory")
        self.assertEqual(process.returncode, 0)
        self.assertEqual(process.stdout, b'{"error": "pdf_resource_limit"}')

    def test_worker_cpu_cap(self):
        process = self._probe_worker("cpu")
        expected = 128 + signal.SIGKILL if os.getenv("MEDTWIN_DOCUMENT_LINUX_DEPLOYMENT_TEST") == "1" else -signal.SIGKILL
        self.assertEqual(process.returncode, expected)

    def test_worker_timeout(self):
        with patch.object(document_processing, "WORKER_SECONDS", 0.001):
            with self.assertRaisesRegex(document_processing.DocumentError, "parser_timeout"):
                if os.getenv("MEDTWIN_DOCUMENT_LINUX_DEPLOYMENT_TEST") == "1":
                    document_processing.process_document(
                        b"%PDF-1.4\n%%EOF", "lab_report", "application/pdf", isolated=True,
                    )
                else:
                    document_processing.validate_document(b"%PDF-1.4\n%%EOF", "lab_report", "application/pdf")


if __name__ == "__main__":
    unittest.main()
