from dataclasses import replace
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json

import pytest

from scripts.v5_partition_audit import Record, audit_partitions


def test_development_partition_audit_rejects_overlapping_unavailable_and_invalid_records():
    start = datetime(2025, 1, 1, tzinfo=timezone.utc)
    records = []
    for index in range(4):
        stamp = start+timedelta(days=index)
        records.append(Record(f"synthetic-subject-{index}", f"synthetic-visit-{index}",
                              sha256(str(index).encode()).hexdigest(), stamp, stamp, index % 2,
                              {"x": None if index == 0 else index}))
    cutoffs = {"train":start+timedelta(days=1), "evaluation":start+timedelta(days=3)}
    def audit(row):
        return audit_partitions({"train":records[:2], "evaluation":[row,records[3]]},
                                cutoffs, {"x":(0,10)}, chronological=True)
    result = audit(records[2])
    assert result["partitions"]["train"] == {"negatives":1,"positives":1,"missing":{"x":1}}
    assert not result["independent_validation"]
    assert "synthetic-subject" not in json.dumps(result)
    for changes, message in (
        ({"subject":records[0].subject}, "overlap"),
        ({"encounter":records[0].encounter}, "overlap"),
        ({"source_sha256":records[0].source_sha256}, "overlap"),
        ({"source_sha256":"unknown"}, "digest"),
        ({"available":start+timedelta(days=4)}, "unavailable"),
        ({"observed":start}, "Temporal"),
        ({"label":True}, "label"),
        ({"measurements":{"x":float("nan")}}, "measurement"),
        ({"measurements":{}}, "feature contract"),
    ):
        with pytest.raises(ValueError,match=message):
            audit(replace(records[2], **changes))
