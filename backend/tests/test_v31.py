from datetime import datetime, timezone, timedelta
from hashlib import sha256
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from ai.medication import verified_inference as med
from app.encounter_evidence import EvidenceLink, snapshot
from scripts.v31_integrity import inventory
from scripts.v31_temporal import evaluate


def test_local_manifest(tmp_path):
    for split in ("train", "test"):
        (tmp_path / split).mkdir()
    h = sha256(b"fixture").hexdigest()
    (tmp_path / "SHA256SUMS.txt").write_text(f"{h} train/a.dcm\n{h} test/b.dcm")
    (tmp_path / "train/a.dcm").write_bytes(b"fixture")
    assert inventory(tmp_path, (2, 1, 1)) == dict(missing=1, verified=1, mismatch=0)
    (tmp_path / "test/b.dcm").write_bytes(b"wrong")
    assert inventory(tmp_path, (2, 1, 1))["mismatch"] == 1
    with pytest.raises(ValueError):
        inventory(tmp_path)


def test_snapshot():
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    def load(patient, encounter, cutoff):
        return [EvidenceLink(patient=patient, encounter=encounter, source="fixture",
                             reference=m, modality=m, observed=now-timedelta(seconds=2),
                             available=now, quality="accepted" if m=="vital" else "unknown")
                for m in ("vital","research")]
    with pytest.raises(PermissionError):
        snapshot("p","e",now,lambda *_: pytest.fail("early read"),authorize=lambda *_: 1)
    result = snapshot("p","e",now,load,authorize=lambda *_: True)
    assert result["present"]["vital"] and not result["present"]["research"]
    assert result["age_seconds"]["vital"] == 2
    assert not result["diagnostic_approval"] and not result["fusion_available"]


@pytest.mark.parametrize("age,values", [("2",[.1,.3,.6]),(True,[.1,.3,.6]),(4,[.1j,.3,.7-.1j])])
def test_invalid_medication_types(age,values):
    model = SimpleNamespace(classes_=med.ADR_LABELS,predict_proba=lambda _: np.array([values]))
    with pytest.raises(med.MedicationEvidenceError):
        med._probabilities(dict(model=model,labels=med.ADR_LABELS,feature_names=["age"]),
                           pd.Series({"age":age}),med.ADR_LABELS)


def test_smoothing_resets_between_stays():
    r=evaluate(np.array([0,.11]),np.array([0,1]),[1,1])
    assert r["detected"] == [1,1]
