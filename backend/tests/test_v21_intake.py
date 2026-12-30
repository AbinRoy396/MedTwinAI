from scripts.v21_intake import intake, close_profile, read, ROLES
from scripts.v21_sources import compare
import pytest


def fixture():
    spec = read("v21/compatibility.json")["16"]
    p = {
        k: "a" * 64
        for k in [
            "authorization",
            "cross_site_linkage",
            "endpoint_review",
            "protocol",
            "training_exclusions",
            "units_review",
            "near_duplicate_review",
        ]
    }
    history = {r: [] for r in ROLES}
    prior = {
        k: "b" * 64 for k in ["patient", "record", "image", "study", "source_sha256"]
    }
    history["training"].append(prior)
    row = {k: "c" * 64 for k in ["patient", "record", "image", "study"]}
    row.update(
        index="2020-01-02T00:00:00Z", latest_available="2020-01-01T00:00:00Z", site="A"
    )
    return dict(
        p,
        history=history,
        rows=[row],
        model=16,
        weights=spec["sha256"],
        threshold=spec["threshold"],
        source_sha256="f" * 64,
    )


@pytest.mark.parametrize("field", ["patient", "image", "study", "record"])
def test_block_collision(field):
    p = fixture()
    assert intake(p)["confirmation_authorized"] is False
    p["rows"][0][field] = "b" * 64
    with pytest.raises(ValueError):
        intake(p)


@pytest.mark.parametrize(
    "field,value",
    [
        ("latest_available", "2020-01-03T00:00:00Z"),
        ("index", "2020-01-02"),
        ("outcome", 0),
    ],
)
def test_no_outcomes_or_future(field, value):
    p = fixture()
    p["rows"][0][field] = value
    with pytest.raises(ValueError):
        intake(p)


def test_repackaging():
    p = fixture()
    p["source_sha256"] = read("v21/acquisition.json")["files"]["45.zip"]["sha256"]
    with pytest.raises(ValueError):
        intake(p)
    assert compare([["1", " a "]], [["1.0", "A"]], 2)["matching_prior_rows"] == 1
    assert close_profile([1, 2], [1, 2.01], [0, 0.02])
    assert not close_profile([None], [None], [1])
    assert not close_profile([1, 2], [1, 2.01], [0, 0.001])
