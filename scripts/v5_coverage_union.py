"""Combine coverage.py data collected from the same CI source tree."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory


def combine(reports, output, *, source="app"):
    paths = [Path(p).resolve() for p in reports]
    output = Path(output).resolve()
    if not paths or len(set(paths)) != len(paths) or output in paths:
        raise ValueError("Distinct coverage inputs and output required")
    if output.exists():
        raise FileExistsError(output)
    if any(not p.is_file() or p.stat().st_size == 0 for p in paths):
        raise ValueError("Missing coverage data")
    from coverage import Coverage, CoverageData

    for path in paths:
        data = CoverageData(basename=str(path))
        data.read()
        if not data.measured_files():
            raise ValueError("Empty execution data")
    with TemporaryDirectory() as temp:
        cov = Coverage(data_file=str(Path(temp)/".coverage"), source=[source])
        cov.combine(data_paths=[str(p) for p in paths], strict=True, keep=True)
        cov.save()
        report = Path(temp)/"combined.json"
        cov.json_report(outfile=str(report))
        result = json.loads(report.read_text(encoding="utf8"))
        if not result["totals"]["num_statements"]:
            raise ValueError("No measured source statements")
        with output.open("x", encoding="utf8") as out:
            json.dump(result, out, indent=2, allow_nan=False)
            out.write("\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", type=Path, nargs="+")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(combine(args.reports, args.out)["totals"]))
