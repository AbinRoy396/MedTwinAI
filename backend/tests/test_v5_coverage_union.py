import runpy
import pytest
from scripts.v5_coverage_union import combine


def test_native_coverage_combines_executions(tmp_path):
    tool = pytest.importorskip("coverage")
    source = tmp_path/"fixture"
    source.mkdir()
    code = source/"example.py"
    code.write_text("if flag:\n    value = 1\nelse:\n    value = 2\n")
    paths = [tmp_path/(".coverage."+str(flag)) for flag in (0, 1)]
    for flag, path in zip((0, 1), paths):
        cov = tool.Coverage(data_file=str(path), source=[str(source)])
        cov.start()
        try:
            runpy.run_path(str(code), init_globals={"flag":flag})
        finally:
            cov.stop()
        cov.save()
    out = tmp_path/"report.json"
    result = combine(paths, out, source=str(source))
    assert result["totals"]["percent_covered"] == 100
    assert all(path.exists() for path in paths)
    with pytest.raises(FileExistsError):
        combine(paths, out, source=str(source))


@pytest.mark.parametrize("case", ["missing","duplicate","empty"])
def test_invalid_input_paths(tmp_path, case):
    path = tmp_path/"data"
    if case != "missing":
        path.write_bytes(b"data")
    paths = [path, path] if case == "duplicate" else [] if case == "empty" else [path]
    with pytest.raises(ValueError):
        combine(paths, tmp_path/"out.json")
