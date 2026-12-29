from dataclasses import replace
from datetime import datetime, timedelta, timezone

import numpy as np
import pytest

from ai.digital_twin.encoders import LinkedInput, encode_encounter


def test_scoped_representation_time_masks_and_signal_gain():
    now = datetime(2025, 1, 1, tzinfo=timezone.utc)
    def link(values):
        return LinkedInput("p", "e", "synthetic", "test", now, now, values)
    def encode(inputs):
        return encode_encounter("p", "e", now, inputs, tabular_fields=("x",), authorize=lambda *_: True)
    signal = np.tile(np.linspace(-1, 1, 1000), (12, 1))
    image = np.full((28, 28), 127)
    full = {"ecg": link(signal), "image": link(image), "tabular": link({"x": 3.5})}
    output = encode(full)
    assert output == encode(full)
    assert output["features"]["image"] == [127/255]*784
    assert output["features"]["tabular"] == [3.5]
    assert output["present"] == {"ecg": True, "image": True, "tabular": True, "longitudinal": False}
    assert not output["diagnostic_approval"] and not output["fusion_available"]
    changed = encode(dict(full, ecg=link(signal*20)))
    assert changed["features"]["ecg"] == pytest.approx(output["features"]["ecg"], abs=1e-12)
    future = encode({"image": replace(link(image), available=now+timedelta(seconds=1))})
    assert not future["present"]["image"] and future["age_seconds"]["image"] is None
    for item in (replace(link(signal), encounter="other"), replace(link(signal), source=""),
                 link(signal[:, :-1]), link(np.zeros(signal.shape)), link(signal*np.nan)):
        with pytest.raises(ValueError):
            encode({"ecg": item})
    with pytest.raises(PermissionError):
        encode_encounter("p", "e", now, full, tabular_fields=("x",), authorize=lambda *_: False)
