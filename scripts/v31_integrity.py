"""Custodian only. Read-only local integrity inventory. Never print paths."""
from pathlib import Path
import json
import sys
from scripts.v24_vindr import manifest, verified


def checked(root, name):
    path = root / name
    if path.resolve() != path or path.is_symlink():
        raise ValueError("redirect")
    if path.exists() and (not path.is_file() or path.stat().st_nlink != 1):
        raise ValueError("unsafe file")
    return path


def inventory(root, expected=(9130, 7728, 1397)):
    root = root.absolute()
    if root.resolve() != root or not root.is_dir():
        raise ValueError("invalid root")
    items = manifest(checked(root, "SHA256SUMS.txt").read_text(encoding="utf8"))
    counts = tuple(sum(k.startswith(part + "/") and k.endswith((".dicom", ".dcm"))
                       for k in items) for part in ("train", "test"))
    if (len(items), *counts) != expected:
        raise ValueError("manifest coverage")
    report = dict(verified=0, missing=0, mismatch=0)
    for name, digest in items.values():
        path = checked(root, name)
        key = "missing" if not path.exists() else "verified" if verified(path, digest) else "mismatch"
        report[key] += 1
    return report


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "--offline-after-download":
        raise SystemExit("Requires explicit offline mode and local root")
    try:
        result = inventory(Path(sys.argv[2]))
    except Exception:
        raise SystemExit("Stopped. Check trusted manifest and local paths privately.")
    print(json.dumps(result))
    sys.exit(1 if result["missing"] or result["mismatch"] else 0)
