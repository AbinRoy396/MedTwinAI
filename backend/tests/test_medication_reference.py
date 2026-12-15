import pytest
from fastapi import Depends, FastAPI
from pydantic import ValidationError

from app import workspace
from app.main import app
from app.medication_reference import ReviewScope, router
from conftest import test_client as make_client


@pytest.fixture
def clinician(monkeypatch):
    monkeypatch.setattr("app.patient_access.verified_doctor", lambda username: True)
    monkeypatch.setattr(workspace, "AUTH_ENABLED", True)
    monkeypatch.setattr(workspace, "principal", lambda token: (
        {"role": token, "username": "synthetic"} if token else None
    ))
    events = []
    monkeypatch.setattr(workspace, "audit", lambda *args: events.append(args))
    # The suite imports main in local mode, before the audit middleware is mounted.
    secured = FastAPI(dependencies=[Depends(workspace.authorize)])
    secured.middleware("http")(workspace.audit_request)
    secured.include_router(router)
    client = make_client(secured)
    client.cookies.set(workspace.COOKIE, "doctor")
    return client, events


@pytest.mark.parametrize("role,status", [
    (None, 401), ("researcher", 403), ("patient", 403), ("administrator", 403),
    ("doctor", 200), ("clinician_reviewer", 200),
])
@pytest.mark.parametrize("path", sorted(workspace.REFERENCE_READS))
def test_reference_access(clinician, role, status, path):
    client, events = clinician
    client.cookies.clear()
    if role:
        client.cookies.set(workspace.COOKIE, role)
    url = path.format(drug_id="ed6e6f87-ddd7-4c9d-a263-47154d3a9478")
    response = client.get(url, params={"q": "metformin"})
    assert response.status_code == status
    assert response.headers["cache-control"] == "no-store"
    assert events[-1][1:] == (f"GET {path}", [None], status)
    if status == 200 and path == "/medications/scope":
        assert response.json() == ReviewScope().model_dump(mode="json")


def test_scope_cannot_authorize_treatment():
    with pytest.raises(ValidationError):
        ReviewScope(prescribing_enabled=True)


@pytest.mark.parametrize("path", sorted(workspace.REFERENCE_READS))
def test_local_bypass_disabled(monkeypatch, path):
    monkeypatch.setattr(workspace, "AUTH_ENABLED", False)
    assert make_client(app).get(path.format(drug_id="unknown")).status_code == 401


def test_label_lookup(clinician):
    client, _ = clinician
    rows = client.get("/medications/search", params={"q": " METFORMIN  Hydrochloride "}).json()
    assert len(rows) == 1
    assert "renal_section_2_4" not in rows[0]
    label = client.get(f"/medications/{rows[0]['drug_id']}/references").json()
    assert label["jurisdiction"] == "US" and label["version"] == 103
    assert label["published"] <= label["retrieved"]
    assert label["source"].endswith(rows[0]["drug_id"])
    assert "diarrhea" in label["selected_adverse_effects_section_6_1"]
    assert label["scope"]["prescribing_enabled"] is False


def test_no_fuzzy_substitution(clinician):
    client, _ = clinician
    for q in ("met", "metformin + other", "unknown"):
        assert client.get("/medications/search", params={"q": q}).json() == []
    for q in (" ", "x" * 101):
        assert client.get("/medications/search", params={"q": q}).status_code == 422
    assert client.get("/medications/unknown/references").status_code == 422
    assert client.get("/medications/00000000-0000-0000-0000-000000000000/references").status_code == 404
