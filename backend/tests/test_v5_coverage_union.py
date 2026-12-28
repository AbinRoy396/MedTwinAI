import pytest
from scripts.v5_coverage_union import union


def report(executed, missing, excluded=()):
    return {"files": {"app/example.py": {"executed_lines": executed,
                                           "missing_lines": missing, "excluded_lines": list(excluded)}}}


def test_combined_coverage_counts_unique_executed_statements():
    result = union([report([1,2],[3,4]), report([2,3],[1,4])])
    assert result["totals"] == {"covered_lines": 3, "num_statements": 4, "percent_covered": 75.}
    assert result["files"]["app/example.py"]["missing_lines"] == [4]


@pytest.mark.parametrize("bad", [report([1],[2,4]), report([1,2],[2,3,4]), report([1,2],[3,4],[6])])
def test_mismatched_reports_rejected(bad):
    with pytest.raises(ValueError):
        union([report([1,2],[3,4]), bad])
