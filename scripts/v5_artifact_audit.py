"""Read only explicitly identified original model artifacts; emit no local paths."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path, PureWindowsPath

from ai.served_contracts import inventory

ROOT = Path(__file__).resolve().parents[1]


def audit(roots=()):
    rows=inventory()
    pins=json.loads((ROOT/"scripts/v163_pins.json").read_text())["models"]
    roots=[Path(root).resolve(strict=True) for root in roots]
    if any(not root.is_dir() for root in roots):
        raise ValueError("Only explicit existing artifact directories are supported.")
    results=[]
    for row,pin in zip(rows,pins,strict=True):
        if (row["name"],row["sha256"],row["dataset_sha256"]) != (pin["model_id"],pin["expected"],pin["dataset_sha256"]):
            raise ValueError("Original inventory pin mismatch.")
        path=PureWindowsPath(pin["artifact"])
        if path.is_absolute():
            candidates=[(root/root_name,root) for root in roots for root_name in (path.name,)]
        else:
            candidates=[(ROOT/Path(path.as_posix()),ROOT)]
        matches=[]
        for candidate,root in candidates:
            if candidate.is_symlink() or not candidate.resolve().is_relative_to(root):
                raise ValueError("Artifact path escapes explicit root.")
            if candidate.is_file():
                matches.append(candidate)
        if len(matches)>1:
            raise ValueError("Ambiguous original artifact location.")
        status="missing"
        if matches:
            with matches[0].open("rb") as handle:
                status="verified" if file_digest(handle,"sha256").hexdigest()==row["sha256"] else "mismatch"
        results.append(dict(id=row["id"],name=row["name"],sha256=row["sha256"],status=status))
    return results


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-root",type=Path,action="append",default=[])
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    results=audit(args.artifact_root)
    with args.out.open("x",encoding="utf-8") as out:
        json.dump(results,out,indent=2)
    if any(r["status"]!="verified" for r in results):
        raise SystemExit(1)
