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
    assert output["present"] == {"ecg": True, "image": True, "tabular": True,
                                 "longitudinal": False, "medication": False, "history": False}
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


def test_medication_history_masks_quality_and_temporal_contracts():
    at = datetime(2025, 5, 1, tzinfo=timezone.utc)
    start = at - timedelta(days=10)
    def link(values, available=at, quality=None):
        return LinkedInput("p", "e", "synthetic", "source-1", start,
                           available, values, quality)
    def encode(inputs):
        return encode_encounter("p", "e", at, inputs, tabular_fields=("glucose", "egfr"),
                                medication_codes=("rx_a", "rx_b"),
                                history_codes=("condition_a",), authorize=lambda *_: True)
    medication = {"rx_a": {"dose_mg": 25.0, "route": "oral", "started": start,
                           "stopped": None}}
    history = {"condition_a": start}
    output = encode({"medication": link(medication, quality=.8),
                     "history": link(history),
                     "tabular": link({"glucose": 100., "egfr": None})})
    assert output["encoder_version"].endswith("/2")
    assert output["features"]["medication"] == [1., 1., 25., 1., 10., 0., 0., 0., 0., 0.]
    assert output["feature_present"]["medication"] == [True]*5 + [False]*5
    assert output["features"]["history"] == [1., 10.]
    assert output["feature_present"]["tabular"] == [True, False]
    assert output["quality"]["medication"] == .8
    assert output["provenance"]["history"]["reference"] == "source-1"
    assert not output["fusion_available"] and not output["diagnostic_approval"]
    future = encode({"medication": link(medication, at + timedelta(seconds=1))})
    assert not future["present"]["medication"]
    assert future["feature_present"]["medication"] == [False]*10
    for invalid in (
        {"rx_a": dict(medication["rx_a"], dose_mg=float("nan"))},
        {"rx_a": dict(medication["rx_a"], started=at + timedelta(days=1))},
        {"rx_a": dict(medication["rx_a"], stopped=at + timedelta(days=1))},
        {"unregistered": medication["rx_a"]},
    ):
        with pytest.raises(ValueError):
            encode({"medication": link(invalid)})
    with pytest.raises(ValueError):
        encode({"history": link({"condition_a": at + timedelta(days=1)})})
    with pytest.raises(ValueError):
        encode({"medication": link(medication, quality=float("nan"))})
    with pytest.raises(ValueError):
        encode_encounter("p", "e", at, {}, tabular_fields=("glucose",),
                         medication_codes=("rx_a", "rx_a"), authorize=lambda *_: True)
