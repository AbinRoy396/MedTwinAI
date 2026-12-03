"""Run inside the release backend container with its normal state volume."""

import errno
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

if (os.geteuid(), os.getegid()) != (10001, 10001):
    raise SystemExit("The backend process is not running as UID/GID 10001.")

artifact = Path("/app/ai/models/release_manifest.json")
with artifact.open("rb") as stream:
    assert stream.read(1), "The artifact manifest is unreadable."
try:
    with artifact.open("ab"):
        raise AssertionError("The artifact manifest can be opened for writing.")
except OSError as error:
    if error.errno not in {errno.EACCES, errno.EPERM, errno.EROFS}:
        raise

with NamedTemporaryFile(dir="/var/lib/medtwinai") as state:
    state.write(b"synthetic")
    state.flush()
    assert Path(state.name).read_bytes() == b"synthetic"

print("Non-root UID/GID, artifact write denial, and writable state verified.")
