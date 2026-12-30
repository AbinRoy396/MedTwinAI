"""Tracked aggregate and governance consistency; no model binary or private row reads."""

from copy import deepcopy

import pytest

from scripts import v5_consistency


@pytest.fixture
def bundle():
    names = ("model_registry", "original_artifact_recheck", "candidate_registry",
             "protocol_matrix", "closure_checklist", "completion_state")
    return [v5_consistency.read(f"ai/evaluation/v5/{name}.json") for name in names]


def test_current_public_claims_and_runtime_metadata_agree(bundle):
    result = v5_consistency.check_bundle(*bundle)
    assert result == dict(originals=28, independent={"FAIL": 14, "BLOCKED": 14},
                          candidates=28, groups=67, closed=30, open=37,
                          clinical_approval=False)
    assert v5_consistency.check() == result


@pytest.mark.parametrize("index,mutate,error", [
    (0, lambda x: x[0].update(sha256="0"*64), "digest"),
    (0, lambda x: x[0].update(accepted=True), "promotion"),
    (0, lambda x: x[0].update(independent="PASS"), "classification"),
    (2, lambda x: x[0].update(served=True), "promotion"),
    (2, lambda x: x[0].update(receipt="../outside.json"), "reference"),
    (3, lambda x: x["candidates"][0].update(artifact_sha256="0"*64), "lineage"),
    (4, lambda x: next(item for item in x["items"] if item["item"] == "api")
     .update(current_status="PARTIAL"), "completion"),
    (5, lambda x: x["scope_counts"]["all"].update(completed=99), "counts"),
])
def test_conflicting_claims_fail_closed(bundle, index, mutate, error):
    changed = deepcopy(bundle)
    mutate(changed[index])
    with pytest.raises(ValueError, match=error):
        v5_consistency.check_bundle(*changed)
