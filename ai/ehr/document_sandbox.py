"""Linux-only parser launch profile. The parser has no database or storage mounts."""

import os
from pathlib import Path
import sys


def isolated_worker_command(script: Path, *args: str) -> list[str]:
    """Return a fail-closed command for a trusted script and local Python runtime."""
    if not sys.platform.startswith("linux") or os.geteuid() == 0:
        raise OSError("isolated document processing requires non-root Linux")
    executable = Path(sys.executable)
    prefix = Path(sys.prefix)
    if not executable.resolve().is_relative_to("/usr"):
        raise OSError("unsupported sandbox Python runtime")
    command = [
        "/usr/bin/bwrap", "--unshare-all", "--unshare-net", "--new-session",
        "--die-with-parent", "--cap-drop", "ALL", "--clearenv",
        "--ro-bind", "/usr", "/usr", "--proc", "/proc", "--dev", "/dev",
        "--size", str(16 * 1024 * 1024), "--tmpfs", "/tmp",
        "--setenv", "TMPDIR", "/tmp", "--chdir", "/tmp",
    ]
    for directory in ("/lib", "/lib64", "/bin"):
        if Path(directory).is_symlink():
            command.extend(("--symlink", os.readlink(directory), directory))
        elif Path(directory).is_dir():
            command.extend(("--ro-bind", directory, directory))
    if sys.prefix != sys.base_prefix:
        executable = Path("/runtime") / executable.relative_to(prefix)
        command.extend(("--ro-bind", str(prefix), "/runtime"))
    command.extend(("--ro-bind", str(script.resolve()), "/worker.py",
                    "--remount-ro", "/", "--", str(executable), "-I", "-B", "/worker.py", *args))
    return command
