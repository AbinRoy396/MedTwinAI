import numpy as np
import pytest
from scripts.v2_data import near, overlap, review_manifest, REQUEST, read, FIELDS


def test_image_screen():
    a = np.zeros((1, 28, 28), dtype=np.uint8)
    assert near(a, np.concatenate([a, a + 1, a + 2, a + 3])) == 2


@pytest.mark.parametrize("model", REQUEST)
def test_contract(model):
    r = read("v170/replay.json")[str(model)]
    row = dict.fromkeys(FIELDS, "a" * 64)
    prior = [dict.fromkeys(FIELDS, "b" * 64)]
    plan = dict.fromkeys(REQUEST[model], "synthetic test reference")
    plan.update(
        authorized=True,
        endpoint_reviewed=True,
        linkage_verified=True,
        frozen=True,
        features=r["features"],
        labels=r["labels"],
        records=[row],
    )
    assert review_manifest(model, plan, prior)["confirmation_authorized"] is False
    for field in FIELDS:
        with pytest.raises(ValueError):
            review_manifest(model, plan, [{**prior[0], field: row[field]}])
    with pytest.raises(ValueError):
        review_manifest(model, {**plan, "features": []}, prior)
    with pytest.raises(ValueError):
        review_manifest(model, plan, [])
    with pytest.raises(ValueError):
        review_manifest(model, {**plan, "authorized": False}, prior)
    assert overlap([{}], [{}])["patient"] is None


def test_manifest_paths_are_independent_of_process_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert len(read("v170/replay.json")) == 28
