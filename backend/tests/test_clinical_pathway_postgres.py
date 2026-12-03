"""Synthetic, end-to-end clinical verification in disposable PostgreSQL 16 schemas."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
import json
from math import ceil
import os
import statistics
from time import perf_counter
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text

from app import workspace
from app.clinical_history_projection import PostgresClinicalHistoryProjection, _ORDER, _RECORDS
from app.clinical_publication import ClinicalPublicationPreparation
from app.document_integration import queue_extraction, run_extraction
from app.document_lifecycle import DocumentServiceError
from app.document_review import Decision, ReviewRequest
from test_clinical_publication_postgres import accepted, assert_database_state, publication
from test_document_deployment import synthetic_document_client
from test_document_postgres import PATIENT, SESSION, postgres_docs
from test_document_processing import pdf


def parser_isolation_enabled():
    return os.getenv("MEDTWIN_DOCUMENT_LINUX_DEPLOYMENT_TEST") == "1"


def test_document_to_committed_history_and_read_only_twin(publication, pdf, monkeypatch, caplog):
    engine, documents, service, writer, _ = publication
    client = synthetic_document_client(engine, service, monkeypatch)
    history = PostgresClinicalHistoryProjection(documents)
    content = pdf(["Collection date: 2026-01-02", "Glucose 95 mg/dL", "SYNTHETIC_PRIVATE_MARKER"])
    upload = client.post(
        f"/v2/patients/{PATIENT}/documents", headers={"Idempotency-Key": str(uuid4())},
        data={"kind": "lab_report"}, files={"file": ("synthetic.pdf", content, "application/pdf")},
    )
    assert upload.status_code == 202
    document_id = UUID(upload.json()["document_id"])
    document_path = f"/v2/patients/{PATIENT}/documents/{document_id}"
    assert client.get(document_path + "/original").status_code == 409
    queue_extraction(documents, PATIENT, document_id, 1)
    run = run_extraction(documents, service.storage, PATIENT, document_id, isolated=parser_isolation_enabled())
    assert run.result == "review_required" and len(run.candidates) == 1
    candidate = client.get(document_path + "/candidates").json()["items"][0]
    assert candidate["candidate_id"] == str(run.candidates[0].candidate_id)
    review_request = {"candidate_id": candidate["candidate_id"], "expected_revision": 1, "decision": "accept"}
    review_response = client.post(document_path + "/reviews", json=review_request,
                                  headers={"Idempotency-Key": str(uuid4())})
    assert review_response.status_code == 201
    review_id = UUID(review_response.json()["review_id"])
    plan = ClinicalPublicationPreparation(writer).prepare(SESSION, PATIENT, document_id, review_id)
    assert plan.eligible and history.page(SESSION, PATIENT).items == ()
    assert history.current_twin_candidates(SESSION, PATIENT, (plan.event_id,)) == ()
    receipt = writer.publish(SESSION, plan)
    assert writer.publish(SESSION, plan) == receipt
    with writer.snapshot() as tx:
        assert tx.publication_receipt(PATIENT, receipt.event_id) == receipt
    committed, = history.page(SESSION, PATIENT).items
    assert committed["review_id"] == str(review_id) and committed["event_id"] == str(receipt.event_id)
    assert committed["finding"] == {"value": 95, "unit": "mg/dL",
                                    "effective": {"precision": "day", "value": "2026-01-02"}}
    assert history.current_twin_candidates(SESSION, PATIENT, (receipt.event_id,) * 2) == (committed,)
    assert set(committed["source_anchors"][0]) == {"page", "anchor_id"}
    assert client.get(document_path + "/original").content == content

    denied = client.get(document_path.replace(PATIENT, "synthetic-b") + "/original")
    assert denied.status_code == 404 and denied.json()["error"]["code"] == "not_found"
    client.cookies.set(workspace.COOKIE, "research")
    denied = client.get(document_path + "/original")
    assert denied.status_code == 403 and denied.json()["error"]["code"] == "forbidden"
    with pytest.raises(DocumentServiceError, match="^forbidden$"):
        history.page("research", PATIENT)
    client.cookies.set(workspace.COOKIE, SESSION)
    with engine.begin() as conn:
        conn.exec_driver_sql("UPDATE medtwin_sessions SET expires_at = clock_timestamp() - interval '1 second'")
    denied = client.get(document_path + "/original")
    assert denied.status_code == 401 and denied.json()["error"]["code"] == "session_required"
    assert "SYNTHETIC_PRIVATE_MARKER" not in denied.text + caplog.text + json.dumps(committed)
    assert "Glucose 95 mg/dL" not in denied.text + caplog.text + json.dumps(committed)
    with pytest.raises(DocumentServiceError, match="^session_required$"):
        history.page(SESSION, PATIENT)
    assert_database_state(publication, 1)


def test_database_connection_loss_rolls_back_then_allows_publication_retry(publication, pdf, monkeypatch, caplog):
    engine, documents, _, writer, _ = publication
    plan = accepted(publication, pdf)
    original_insert = writer._insert

    def disconnect(tx, *args):
        original_insert(tx, *args)
        backend_pid = tx.execute("SELECT pg_backend_pid()").scalar_one()
        # Terminate only the in-flight backend belonging to this disposable test.
        with engine.begin() as control:
            assert control.execute(text("SELECT pg_terminate_backend(:pid, 5000)"),
                                   {"pid": backend_pid}).scalar_one() is True

    with monkeypatch.context() as patch:
        patch.setattr(writer, "_insert", disconnect)
        with pytest.raises(DocumentServiceError, match="^publication_unavailable$") as error:
            writer.publish(SESSION, plan)
        assert error.value.__suppress_context__
    assert_database_state(publication, 0)
    projection = PostgresClinicalHistoryProjection(documents)
    assert projection.page(SESSION, PATIENT).items == ()
    receipt = writer.publish(SESSION, plan)
    assert writer.publish(SESSION, plan) == receipt
    assert [event["event_id"] for event in projection.page(SESSION, PATIENT).items] == [str(receipt.event_id)]
    assert "Glucose 95 mg/dL" not in caplog.text
    assert_database_state(publication, 1)


def _latency(samples):
    sorted_samples = sorted(samples)
    return {
        "samples": len(sorted_samples), "p50_ms": round(statistics.median(sorted_samples) * 1000, 3),
        "p95_ms": round(sorted_samples[ceil(0.95 * len(sorted_samples)) - 1] * 1000, 3),
        "max_ms": round(sorted_samples[-1] * 1000, 3),
    }


def test_pilot_longitudinal_workload(publication, pdf):
    engine, documents, service, writer, _ = publication
    patients = tuple(f"synthetic-pilot-{index:02}" for index in range(12))
    dates = [(date(2025, 1, 1) + timedelta(days=14 * index)).isoformat() for index in range(16)]
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO medtwin_patients (patient_id, profile) VALUES (:patient, '{}')"),
                     [{"patient": patient} for patient in patients])
        conn.execute(text("INSERT INTO medtwin_assignments (username, patient_id) VALUES ('synthetic-doctor', :patient)"),
                     [{"patient": patient} for patient in patients])
    prepare = ClinicalPublicationPreparation(writer)
    projection = PostgresClinicalHistoryProjection(documents)
    publication_times, retry_times, twin_times = [], [], []

    def extract(patient, pages):
        uploaded = service.upload(SESSION, patient, uuid4(), pdf(*pages), "lab_report", "application/pdf", None)
        document = uploaded.record.document
        queue_extraction(documents, patient, document.document_id, document.revision)
        run = run_extraction(documents, service.storage, patient, document.document_id,
                             isolated=parser_isolation_enabled())
        assert run.result == "review_required" and len(run.candidates) == len(pages)
        return document.document_id, run.candidates

    def commit(patient, doc, candidate, target=None, correction=None):
        request = ReviewRequest(candidate.candidate_id, candidate.revision, Decision.ACCEPT)
        if correction is not None:
            request = ReviewRequest(candidate.candidate_id, candidate.revision, Decision.CORRECT,
                                    "Synthetic correction verified", {
                                        "kind": "observation", "code": "glucose", "name": "Glucose",
                                        "value": correction, "unit": "mg/dL",
                                        "effective": {"precision": "day", "value": dates[0]},
                                    })
        reviewed = service.review(SESSION, patient, doc, uuid4(), request)
        plan = prepare.prepare(SESSION, patient, doc, reviewed.review_id,
                               corrects_event_id=str(target.event_id) if target else None)
        assert plan.eligible
        start = perf_counter()
        published = writer.publish(SESSION, plan)
        publication_times.append(perf_counter() - start)
        return published, plan

    started = perf_counter()
    expected = {}
    for index, patient in enumerate(patients):
        doc, candidates = extract(patient, [
            [f"Collection date: {day}", f"Glucose {80 + index + offset} mg/dL"]
            for offset, day in enumerate(dates)
        ])
        roots = [commit(patient, doc, candidate)[0] for candidate in candidates]
        chain = [roots[0]]
        for revision in range(2):
            correction_doc, (candidate,) = extract(patient, [
                [f"Collection date: {dates[0]}", f"Glucose {130 + index + revision} mg/dL"],
            ])
            receipt, plan = commit(patient, correction_doc, candidate, chain[-1], 120 + index + revision)
            chain.append(receipt)
        start = perf_counter()
        assert writer.publish(SESSION, plan) == chain[-1]
        retry_times.append(perf_counter() - start)
        start = perf_counter()
        selected = projection.current_twin_candidates(SESSION, patient, tuple(item.event_id for item in chain))
        twin_times.append(perf_counter() - start)
        assert [item["event_id"] for item in selected] == [str(chain[-1].event_id)]
        expected[patient] = {str(item.event_id) for item in roots + chain[1:]}
    setup_seconds = perf_counter() - started
    assert_database_state(publication, 216)
    with engine.begin() as conn:
        assert conn.execute(text("""
            SELECT count(*) FROM medtwin_patients WHERE patient_id LIKE :prefix AND twin IS NOT NULL
        """), {"prefix": "synthetic-pilot-%"}).scalar_one() == 0
        for table in ("medtwin_clinical_lab_events", "medtwin_clinical_lab_provenance",
                      "medtwin_publication_receipts", "medtwin_document_candidates",
                      "medtwin_document_reviews", "medtwin_document_runs"):
            conn.exec_driver_sql(f"ANALYZE {table}")

    def traverse(patient):
        rows = []
        timings = []
        cursor = None
        while True:
            start = perf_counter()
            page = projection.page(SESSION, patient, limit=4, cursor=cursor)
            timings.append(perf_counter() - start)
            rows.extend(page.items)
            cursor = page.next_cursor
            if cursor is None:
                break
        ids = [row["event_id"] for row in rows]
        assert len(ids) == len(expected[patient]) and set(ids) == expected[patient]
        assert [(row["finding"]["effective"]["value"], row["event_id"]) for row in rows] == sorted(
            (row["finding"]["effective"]["value"], row["event_id"]) for row in rows
        )
        chain = [row for row in rows if row["finding"]["effective"]["value"] == dates[0]]
        assert len(chain) == 3 and sorted(row["event_revision"] for row in chain) == [1, 2, 3]
        return timings

    serial = [elapsed for patient in patients for elapsed in traverse(patient)]
    started = perf_counter()
    with ThreadPoolExecutor(max_workers=4) as pool:
        concurrent_pages = [elapsed for timings in pool.map(traverse, patients * 2) for elapsed in timings]
    concurrent_seconds = perf_counter() - started
    with writer.snapshot() as tx:
        plan = tx.execute(
            "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + _RECORDS + f" ORDER BY {_ORDER}, e.event_id LIMIT 4",
            patient=patients[0], watermark=projection._watermark(tx, patients[0]),
        ).scalar_one()[0]
    indexes = set()

    def collect_indexes(node):
        if "Index Name" in node:
            indexes.add(node["Index Name"])
        for child in node.get("Plans", []):
            collect_indexes(child)

    collect_indexes(plan["Plan"])
    print("CLINICAL_PILOT_METRICS", json.dumps({
        "patients": len(patients), "events": sum(map(len, expected.values())),
        "upload_documents": 36, "correction_chains": len(patients), "setup_seconds": round(setup_seconds, 3),
        "publication": _latency(publication_times), "exact_retry": _latency(retry_times),
        "current_twin_chain": _latency(twin_times), "serial_history_page": _latency(serial),
        "four_worker_history_page": _latency(concurrent_pages), "four_worker_seconds": round(concurrent_seconds, 3),
        "first_page_query_planning_ms": plan["Planning Time"], "first_page_query_execution_ms": plan["Execution Time"],
        "first_page_query_indexes": sorted(indexes),
    }, sort_keys=True))
