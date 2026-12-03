"""Cross-process lock for a local JSON store beside its atomic replacement file."""

import os
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def lock_store(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = path.with_name(f"{path.name}.lock")
    with lock_path.open("a+b") as handle:
        if os.name == "nt":
            from msvcrt import LK_LOCK, LK_UNLCK, locking

            handle.seek(0)
            locking(handle.fileno(), LK_LOCK, 1)
            try:
                yield
            finally:
                handle.seek(0)
                locking(handle.fileno(), LK_UNLCK, 1)
        else:
            from fcntl import LOCK_EX, LOCK_UN, flock

            flock(handle, LOCK_EX)
            try:
                yield
            finally:
                flock(handle, LOCK_UN)
