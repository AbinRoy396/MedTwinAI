import sys
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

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
