import json

import pytest
from fastapi import FastAPI
from pydantic import ValidationError

from app import clinical_api_contracts as contracts
from app import document_routes
from app import workspace
from app.clinical_evidence import _summarize
from app.clinical_history_projection import PostgresClinicalHistoryProjection
from app.main import app
from app.treatment_option_comparison import _compare
from test_clinical_evidence import capture
from test_clinical_publication_postgres import accepted, publication
from test_document_postgres import PATIENT as DB_PATIENT, SESSION, postgres_docs
from test_document_processing import pdf
from test_longitudinal_state import identifier, observation
from test_medication_reconciliation import PATIENT, evidence
from test_treatment_option_comparison import option, other, request


def test_actual_openapi_keeps_document_and_internal_contracts_off_live_app(monkeypatch):
    paths = app.openapi()["paths"]
    history = "/patients/{patient_id}/medical-history"
    assert paths[history]["get"]["responses"]["200"]["content"]["application/json"]["schema"]["items"]["$ref"].endswith(
        "/MedicalHistoryEvent")
    assert not any("/documents" in path for path in paths)
    assert "ComparisonContract" not in app.openapi()["components"]["schemas"]
    monkeypatch.delenv(document_routes.FEATURE_FLAG, raising=False)
    empty = FastAPI()
    document_routes.mount_document_api(empty)
    assert not empty.openapi()["paths"]
    monkeypatch.setenv(document_routes.FEATURE_FLAG, "1")
    with pytest.raises(RuntimeError):
        document_routes.mount_document_api(empty)


def test_actual_openapi_describes_cookie_auth_only_on_protected_routes(monkeypatch):
    previous_schema = app.openapi_schema
    monkeypatch.setattr(workspace, "AUTH_ENABLED", True)
    app.openapi_schema = None
    try:
        spec = app.openapi()
        assert spec["components"]["securitySchemes"]["WorkspaceSessionCookie"] == {
            "type": "apiKey",
            "in": "cookie",
            "name": "medtwin_session",
            "description": "Workspace session cookie set by POST /auth/login.",
        }
        assert spec["paths"]["/patients/{patient_id}/medical-history"]["get"]["security"] == [
            {"WorkspaceSessionCookie": []}
        ]
        assert spec["paths"]["/auth/logout"]["post"]["security"] == [{"WorkspaceSessionCookie": []}]
        for path in ("/health", "/auth/login", "/auth/session",
                     "/auth/register/patient", "/auth/register/doctor"):
            for operation in spec["paths"][path].values():
                if isinstance(operation, dict) and "responses" in operation:
                    assert "security" not in operation
    finally:
        app.openapi_schema = previous_schema


def test_document_test_router_openapi_preserves_limits_and_idempotency():
    test_app = FastAPI()
    test_app.include_router(document_routes.build_router(object()))
    spec = test_app.openapi()
    base = "/v2/patients/{patient_id}/documents"
    assert set(spec["paths"]) == {base, *(base + "/{document_id}" + suffix
                                       for suffix in ("", "/original", "/reviews", "/candidates"))}
    for path in (base, base + "/{document_id}/reviews"):
        params = spec["paths"][path]["post"]["parameters"]
        assert any(item["name"] == "Idempotency-Key" and item["required"] for item in params)
    candidates = spec["paths"][base + "/{document_id}/candidates"]["get"]["parameters"]
    assert any(item["name"] == "limit" and item["schema"]["maximum"] == 100 for item in candidates)


def test_offline_request_shapes_strip_no_bad_identifiers_or_actor_fields():
    body = {"options": [{"option_id": "a", "display_name": "Synthetic A", "kind": "other"},
                        {"option_id": "b", "display_name": "Synthetic B", "kind": "other"}]}
    assert contracts.ComparisonBody.model_validate_json(json.dumps(body)).options[0].option_id == "a"
    for invalid in ({**body, "reviewer_id": "untrusted"},
                    {**body, "candidate_refs": [{"candidate_id": "bad", "document_id": identifier(1)}]}):
        with pytest.raises(ValidationError):
            contracts.ComparisonBody.model_validate_json(json.dumps(invalid))
    with pytest.raises(ValidationError):
        contracts.PageQuery(limit=101)
    assert "ComparisonContract" in contracts.offline_schemas()


def test_response_projections_are_allowlisted_and_json_roundtrip():
    summary = _summarize(capture(observation(), medications=(evidence(medication_name="PRIVATE-MEDICATION-LABEL"),)))
    projected = contracts.project_evidence_summary(summary)
    assert contracts.EvidenceSummaryContract.model_validate_json(projected.model_dump_json()) == projected
    assert "PRIVATE-MEDICATION-LABEL" not in projected.model_dump_json()
    assert projected.longitudinal.observations[0].anchors[0].anchor_id == identifier(50001) or (
        str(projected.longitudinal.observations[0].anchors[0].anchor_id) == identifier(50001))
    assert len(projected.model_readiness) == 7
    comparison = _compare(PATIENT, request(option(), other(observation_ids=(identifier(1),))), summary)
    response = contracts.project_comparison(comparison)
    assert contracts.ComparisonContract.model_validate_json(response.model_dump_json()) == response
    assert "supporting_measurements" not in response.model_dump_json()
    assert "storage_reference" not in response.model_dump_json()
    assert "predictions" not in response.model_dump_json()


def test_committed_page_contract_preserves_receipt_and_date(publication, pdf):
    _, documents, _, writer, _ = publication
    receipt = writer.publish(SESSION, accepted(publication, pdf))
    projected = contracts.project_observation_page(PostgresClinicalHistoryProjection(documents).page(SESSION, DB_PATIENT))
    row, = projected.items
    assert row.receipt_id == receipt.event_id
    assert row.measurement.effective.precision == "day"
    assert not row.measurement.context.specimen
    assert "Glucose 95" not in projected.model_dump_json()
