from dataclasses import replace
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import numpy as np

import pytest

from scripts.v5_partition_audit import Record, audit_partitions, image_signature, signal_signature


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


def test_alias_acquisition_and_similarity_screening_are_conservative():
    start = datetime(2025, 1, 1, tzinfo=timezone.utc)
    rows = [Record(f"subject-{i}", f"encounter-{i}", sha256(str(i).encode()).hexdigest(),
                   start+timedelta(days=i), start+timedelta(days=i), i % 2, {"x": i})
            for i in range(4)]
    cutoffs = {"train": start+timedelta(days=3), "eval": start+timedelta(days=3)}
    def audit(train=None, eval=None, **kwargs):
        return audit_partitions({"train": train or rows[:2], "eval": eval or rows[2:]},
                                cutoffs, {"x": (0, 4)}, **kwargs)
    alias = replace(rows[2], subject="alias-zero")
    with pytest.raises(ValueError, match="overlap"):
        audit(eval=[alias, rows[3]], aliases={"alias-zero": rows[0].subject})
    with pytest.raises(ValueError, match="Cyclic"):
        audit(aliases={"a": "b", "b": "a"})
    with pytest.raises(ValueError, match="acquisition overlap"):
        audit(train=[replace(rows[0], acquisition="scan-1"), rows[1]],
              eval=[replace(rows[2], acquisition="scan-1"), rows[3]])
    with pytest.raises(ValueError, match="acquisition overlap"):
        audit(train=[replace(rows[0], acquisition="scan-1"), rows[1]],
              eval=[replace(rows[2], acquisition="scan-alias"), rows[3]],
              acquisition_aliases={"scan-alias": "scan-1"})
    with pytest.raises(ValueError, match="overlap"):
        audit(eval=[replace(rows[2], encounter="visit-alias"), rows[3]],
              encounter_aliases={"visit-alias": rows[0].encounter})
    with pytest.raises(ValueError, match="encounter subject"):
        audit(eval=[rows[2], replace(rows[3], encounter=rows[2].encounter)])
    with pytest.raises(ValueError, match="duplicate labels"):
        audit(eval=[rows[2], replace(rows[3], subject=rows[2].subject,
                                     encounter=rows[2].encounter, observed=rows[2].observed)])

    image = np.random.default_rng(17).integers(0, 256, (32, 32), dtype=np.uint8)
    twin = image.copy()
    twin[0, 0] = 255 - twin[0, 0]
    fingerprint = image_signature(image)
    assert (fingerprint ^ image_signature(twin)).bit_count() <= 2
    signal = np.tile(np.sin(np.linspace(0, 8*np.pi, 512)), (12, 1))
    waveform = signal_signature(signal)
    assert waveform == signal_signature(signal*3)
    train = [replace(rows[0], image_signature=fingerprint, signal_signature=waveform), rows[1]]
    evaluation = [replace(rows[2], image_signature=image_signature(twin),
                          signal_signature=signal_signature(signal*3)), rows[3]]
    with pytest.raises(ValueError, match="Suspected"):
        audit(train=train, eval=evaluation)
    report = audit(train=train, eval=evaluation, block_suspects=False)
    assert report["suspected_cross_partition"] == {"image": 1, "signal": 1}
    assert report["independent_validation"] is False
    assert "subject-" not in json.dumps(report)
    with pytest.raises(ValueError, match="screening input"):
        image_signature(np.zeros((4, 4)))
    with pytest.raises(ValueError, match="screening input"):
        signal_signature(np.zeros((12, 512)))
