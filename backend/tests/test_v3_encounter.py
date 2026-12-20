from datetime import datetime, timezone, timedelta
import pytest
from app.encounter_evidence import EvidenceLink, inventory

now = datetime(2025, 1, 1, tzinfo=timezone.utc)


def link(**change):
    fields = dict(
        patient="synthetic",
        encounter="visit",
        source="fixture",
        reference="ref",
        modality="ecg",
        observed=now,
        available=now,
        quality="accepted",
    )
    return EvidenceLink(**(fields | change))


def test_visibility_and_abstention():
    rows = [
        link(),
        link(reference="two", quality="unknown"),
        link(reference="later", available=now + timedelta(seconds=1)),
    ]
    r = inventory("synthetic", "visit", now, rows)
    assert r["ecg"] == dict(count=1, withheld=1, latest=now)
    assert r["image"] == dict(count=0, withheld=0, latest=None)
    assert inventory("synthetic", "visit", now, rows[::-1]) == r


@pytest.mark.parametrize("change", [{"patient": "other"}, {"encounter": "wrong"}, {}])
def test_cross_record_and_duplicate_denial(change):
    with pytest.raises(ValueError):
        inventory("synthetic", "visit", now, [link(), link(**change)])


def test_bad_time():
    with pytest.raises(ValueError):
        link(available=now - timedelta(seconds=1))
    with pytest.raises(ValueError):
        inventory("synthetic", "visit", now.replace(tzinfo=None), [])
