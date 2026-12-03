from io import BytesIO
import subprocess
import sys

import pytest
from pypdf import PdfWriter
from pypdf.generic import (
    DecodedStreamObject, DictionaryObject, NameObject, NumberObject,
)

from ai.ehr import document_processing as documents
from ai.ehr import _document_worker as worker
from ai.ehr._document_worker import ocr_page
from ai.ehr.document_findings import extract_candidates


@pytest.fixture
def pdf():
    """Build synthetic PDFs without external fixtures or real records."""
    def build(*pages, scanned=False, encrypted=False, active=False, malformed_stream=False,
              oversized_stream=False):
        writer = PdfWriter()
        for lines in pages:
            page = writer.add_blank_page(width=400, height=400)
            font = DictionaryObject({
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            })
            resources = DictionaryObject({
                NameObject("/Font"): DictionaryObject({NameObject("/F1"): font}),
            })
            page[NameObject("/Resources")] = resources
            stream = DecodedStreamObject()
            if scanned:
                image = DecodedStreamObject()
                image.update({
                    NameObject("/Type"): NameObject("/XObject"),
                    NameObject("/Subtype"): NameObject("/Image"),
                    NameObject("/Width"): NumberObject(16),
                    NameObject("/Height"): NumberObject(16),
                    NameObject("/ColorSpace"): NameObject("/DeviceGray"),
                    NameObject("/BitsPerComponent"): NumberObject(8),
                })
                image.set_data(bytes([255] * 256))
                resources[NameObject("/XObject")] = DictionaryObject({
                    NameObject("/Img"): writer._add_object(image),
                })
                stream.set_data(b"q 200 0 0 200 0 0 cm /Img Do Q")
            else:
                operations = ["BT /F1 12 Tf 14 TL 25 360 Td"]
                for line in lines:
                    operations.append(f"({line}) Tj T*")
                stream.set_data((" ".join(operations) + " ET").encode("ascii"))
            if malformed_stream:
                stream[NameObject("/Filter")] = NameObject("/BogusFilter")
            if oversized_stream:
                stream.set_data(b" " * 8_000_001)
                stream = stream.flate_encode()
            page[NameObject("/Contents")] = writer._add_object(stream)
        if encrypted:
            writer.encrypt("synthetic-password")
        if active:
            writer.root_object[NameObject("/OpenAction")] = DictionaryObject({
                NameObject("/S"): NameObject("/JavaScript"),
            })
        output = BytesIO()
        writer.write(output)
        return output.getvalue()

    return build


def process(content, kind="lab_report", **options):
    return documents.process_document(content, kind, "application/pdf", **options)


def test_lab_values_units_dates_and_metadata(pdf):
    content = pdf(["Collection date: 2026-01-02", "Hemoglobin: 13.2 g/dL",
                   "Potassium 4.2 mmol/L", "Creatinine 88 umol/L", "Glucose 6 weird"])
    result = process(content)
    assert result.status == "review_required"
    assert result.document == documents.validate_document(content, "lab_report", "application/pdf")
    assert result.document.page_count == 1
    assert result.document.byte_count == len(content)
    findings = [entry["proposed"] for entry in result.candidates]
    assert [entry["value"] for entry in findings] == [13.2, 4.2, 88.0, 6.0]
    assert findings[0]["effective"] == {"precision": "day", "value": "2026-01-02"}
    assert [entry["unit"] for entry in findings] == ["g/dL", "mmol/L", "umol/L", "weird"]
    assert result.candidates[3]["flags"] == ["unsupported_unit"]
    assert all(entry["latest_review"] is None for entry in result.candidates)


def test_missing_dates_preserve_anchors_and_determinism(pdf):
    content = pdf(["Sodium 140 mmol/L"], ["Glucose 92 mg/dL"])
    result = process(content)
    assert result == process(content)
    candidate = result.candidates[1]
    assert candidate["anchors"][0]["page"] == 2
    assert candidate["anchors"][0]["text"] == "Glucose 92 mg/dL"
    assert candidate["anchors"][0]["start"] == 0
    assert result.pages[1].text[:candidate["anchors"][0]["end"]] == candidate["anchors"][0]["text"]
    assert candidate["proposed"]["effective"] is None
    assert candidate["flags"] == ["missing_date"]


def test_conflicting_lab_values_survive(pdf):
    result = process(pdf(["Glucose 92 mg/dL", "Glucose 115 mg/dL"]))
    assert len(result.candidates) == 2
    assert all("potential_lab_conflict" in row["flags"] for row in result.candidates)


def test_prescriptions_and_discharge_mentions(pdf):
    prescription = pdf(["Prescription date: 2026-01-02", "Rx: metfornin; route: oral",
                        "Rx: metformin; dose: 500 mg; frequency: daily"])
    first, second = process(prescription, "prescription").candidates
    assert first["proposed"]["ingredient_code"] is None
    assert first["proposed"]["dose"] is None
    assert first["evidence"]["medication_context"] == "documented_prescription"
    assert second["proposed"]["ingredient_code"] == "metformin"
    assert second["proposed"]["dose"] == "500 mg"
    assert second["proposed"]["effective"] is None
    assert second["anchors"][1]["text"] == "Prescription date: 2026-01-02"
    mention, diagnosis = process(
        pdf(["Home medication: metformin", "Diagnosis: Synthetic condition"]),
        "discharge_summary",
    ).candidates
    assert mention["evidence"]["medication_context"] == "mention"
    assert diagnosis["proposed"]["text"] == "Synthetic condition"


def test_page_level_medication_date_is_ambiguous_with_multiple_prescriptions(pdf):
    date = "Medication start date: 2026-01-02"
    single = process(pdf([date, "Rx: metformin"]), "prescription").candidates[0]
    assert single["proposed"]["effective"] == {"precision": "day", "value": "2026-01-02"}
    result = process(pdf([date, "Rx: metformin", "Rx: lisinopril"]), "prescription")
    assert all(row["proposed"]["effective"] is None for row in result.candidates)
    assert all("ambiguous_medication_date_scope" in row["flags"] for row in result.candidates)


def test_scanned_pdf_without_ocr(pdf):
    result = process(pdf([], scanned=True))
    assert result.status == "unsupported_scan"
    assert result.page_issues == ((1, "unsupported_scan"),)
    assert not result.candidates


def test_ocr_missing_dependency_returns_explicit_issue(monkeypatch):
    monkeypatch.setitem(sys.modules, "tesserocr", None)
    assert ocr_page(None) == ("", "ocr_unavailable")


def test_ocr_uncertainty_and_decimal_errors():
    pages = [{"number": 2, "method": "ocr",
              "text": "Creatinine 1..2 mg/dL\nPotassium 42 mmol/L"}]
    damaged, plausible = extract_candidates(pages, "lab_report", "synthetic")
    assert damaged["proposed"]["value"] is None
    assert damaged["evidence"]["original_value"] == "1..2"
    assert plausible["proposed"]["value"] == 42
    assert all("ocr_unverified_reading" in entry["flags"] for entry in (damaged, plausible))


@pytest.mark.parametrize(("payload", "media", "code"), [
    (b"synthetic text", "text/plain", "unsupported_media_type"),
    (b"synthetic text", "application/pdf", "format_mismatch"),
    (b"%PDF-1.4\n%%EOF", "application/pdf", "malformed_pdf"),
    (b"a" * (documents.MAX_DOCUMENT_BYTES + 1), "application/pdf", "payload_too_large"),
], ids=["unsupported", "mismatch", "malformed", "oversized"])
def test_rejects_invalid_inputs(payload, media, code):
    with pytest.raises(documents.DocumentError, match=f"^{code}$"):
        documents.validate_document(payload, "lab_report", media)


@pytest.mark.parametrize(("options", "code"), [
    ({"encrypted": True}, "encrypted_pdf"),
    ({"active": True}, "suspicious_pdf"),
    ({"malformed_stream": True}, "parser_failure"),
])
def test_rejects_unsafe_pdf(pdf, options, code):
    with pytest.raises(documents.DocumentError, match=f"^{code}$"):
        process(pdf(["Glucose 92 mg/dL"], **options))


def test_worker_timeout_hides_source_details(pdf, monkeypatch):
    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired("private text", 1)

    monkeypatch.setattr(documents.subprocess, "run", timeout)
    with pytest.raises(documents.DocumentError, match="^parser_timeout$"):
        process(pdf(["Glucose 92 mg/dL"]))


def test_worker_rejects_excessive_decoded_stream(pdf):
    with pytest.raises(documents.DocumentError, match="^(malformed_pdf|parser_failure|pdf_resource_limit)$"):
        process(pdf(["Glucose 92 mg/dL"], oversized_stream=True))


def test_worker_memory_error_is_sanitized(monkeypatch, capsys):
    from types import SimpleNamespace

    def exhausted(*args):
        raise MemoryError("synthetic private text")

    monkeypatch.setattr(worker, "sys", SimpleNamespace(
        platform="test", argv=["worker", "native"], stdin=SimpleNamespace(buffer=BytesIO(b"test")),
        stdout=sys.stdout,
    ))
    monkeypatch.setattr(worker, "extract", exhausted)
    worker.main()
    assert capsys.readouterr().out == '{"error": "pdf_resource_limit"}'


def test_unexpected_worker_termination(pdf, monkeypatch):
    def terminated(*args, **kwargs):
        raise subprocess.CalledProcessError(-9, "private command", output=b"private content")

    monkeypatch.setattr(documents.subprocess, "run", terminated)
    with pytest.raises(documents.DocumentError, match="^parser_failure$"):
        process(pdf(["Glucose 92 mg/dL"]))


def test_requested_sandbox_failure_never_starts_native_worker(pdf, monkeypatch):
    def unavailable(*args):
        raise OSError("sandbox unavailable")

    def native_started(*args, **kwargs):
        pytest.fail("sandbox setup failure invoked the native worker")

    monkeypatch.setattr(documents, "isolated_worker_command", unavailable)
    monkeypatch.setattr(documents.subprocess, "run", native_started)
    with pytest.raises(documents.DocumentError, match="^parser_failure$"):
        process(pdf(["Glucose 92 mg/dL"]), isolated=True)


@pytest.mark.parametrize("output", [b"{}", b"null", b'{"error":"private content"}', b"not JSON"])
def test_invalid_worker_protocol_fails_closed(pdf, monkeypatch, output):
    monkeypatch.setattr(documents.subprocess, "run",
                        lambda *a, **k: subprocess.CompletedProcess([], 0, stdout=output))
    with pytest.raises(documents.DocumentError, match="^parser_failure$"):
        process(pdf(["Glucose 92 mg/dL"]))
