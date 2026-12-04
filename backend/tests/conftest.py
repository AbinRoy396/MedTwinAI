import sys
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from uuid import uuid4

BACKEND_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_ROOT.parent
for root in [BACKEND_ROOT, PROJECT_ROOT]:
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))

if os.getenv("MEDTWIN_AUTH") != "1":
    os.environ["MEDTWIN_AUTH"] = "0"
    os.environ["MEDTWIN_LOCAL_DEVELOPMENT"] = "1"
    os.environ["MEDTWIN_STORAGE"] = "json"
    _test_state = TemporaryDirectory(prefix="medtwin-tests-")
    os.environ["MEDTWIN_STATE_FILE"] = str(Path(_test_state.name) / "state.json")


def test_client(app, *, source="127.0.0.1", base_url="http://localhost"):
    async def with_peer(scope, receive, send):
        if scope["type"] == "http":
            scope = {**scope, "client": (source, 50000)}
        await app(scope, receive, send)

    return TestClient(with_peer, base_url=base_url)


@pytest.fixture
def postgres_schema():
    url = os.getenv("MEDTWIN_DOCUMENT_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Requires a disposable loopback PostgreSQL 16 server (MEDTWIN_DOCUMENT_TEST_DATABASE_URL)")
    url = make_url(url)
    if url.host not in {"localhost", "127.0.0.1", "::1"} or url.query:
        pytest.fail("Document integration tests require an explicit loopback URL without overrides")
    root = create_engine(url)
    schema = "document_test_" + uuid4().hex
    with root.begin() as conn:
        assert int(conn.exec_driver_sql("SHOW server_version_num").scalar_one()) // 10000 == 16
        conn.exec_driver_sql(f"CREATE SCHEMA {schema}")
    engine = create_engine(url, connect_args={"options": f"-csearch_path={schema} -clock_timeout=5000"})
    try:
        yield engine
    finally:
        engine.dispose()
        with root.begin() as conn:
            conn.exec_driver_sql(f"DROP SCHEMA {schema} CASCADE")
        root.dispose()
