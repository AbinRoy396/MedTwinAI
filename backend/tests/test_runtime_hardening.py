from contextlib import contextmanager
import os
import socket

import pytest

from app import deployment_readiness as readiness
from app.config import read_secret


def test_secret_file_rejects_directory_and_oversize_without_path_disclosure(tmp_path, monkeypatch):
    monkeypatch.setenv("SYNTHETIC_KEY_FILE", str(tmp_path))
    with pytest.raises(ValueError, match="^invalid_secret_source$"):
        read_secret("SYNTHETIC_KEY", file_only=True)
    large = tmp_path / "internal-key"
    large.write_bytes(b"x" * 8193)
    monkeypatch.setenv("SYNTHETIC_KEY_FILE", str(large))
    with pytest.raises(ValueError, match="^invalid_secret_source$"):
        read_secret("SYNTHETIC_KEY", file_only=True)


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="Requires POSIX FIFO")
def test_secret_file_rejects_fifo_without_waiting_for_writer(tmp_path, monkeypatch):
    fifo = tmp_path / "synthetic-fifo"
    os.mkfifo(fifo)
    monkeypatch.setenv("SYNTHETIC_KEY_FILE", str(fifo))
    with pytest.raises(ValueError, match="^invalid_secret_source$"):
        read_secret("SYNTHETIC_KEY", file_only=True)


def test_preflight_stops_at_unsupported_database_major(monkeypatch):
    class Probe:
        disposed = False

        @contextmanager
        def connect(self):
            yield self

        def execute(self, statement):
            assert str(statement) == "SHOW server_version_num"
            return self

        def scalar_one(self):
            return "150013"

        def dispose(self):
            self.disposed = True

    probe = Probe()
    monkeypatch.setenv("MEDTWIN_STORAGE", "postgres")
    monkeypatch.setattr(readiness, "create_engine", lambda *args, **kwargs: probe)
    with pytest.raises(readiness.ReadinessError, match="^workspace_database_version_unsupported$"):
        readiness.check_workspace()
    assert probe.disposed


def test_preflight_unavailable_loopback_database_suppresses_credentials(monkeypatch):
    monkeypatch.setenv("MEDTWIN_STORAGE", "postgres")
    monkeypatch.delenv("DATABASE_URL_FILE", raising=False)
    with socket.socket() as unavailable:
        unavailable.bind(("127.0.0.1", 0))
        port = unavailable.getsockname()[1]
        monkeypatch.setenv("DATABASE_URL", f"postgresql+psycopg://synthetic:private-test@127.0.0.1:{port}/synthetic")
        with pytest.raises(readiness.ReadinessError, match="^workspace_database_unavailable$") as caught:
            readiness.check_workspace()
    assert "private-test" not in str(caught.value)
    assert caught.value.__suppress_context__
