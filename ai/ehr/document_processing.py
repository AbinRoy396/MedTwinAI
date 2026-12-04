"""Internal, side-effect-free preparation of unverified document findings."""

from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

from .document_findings import CandidateLimitExceeded, extract_candidates
from .document_sandbox import isolated_worker_command

MAX_DOCUMENT_BYTES = 6 * 1024 * 1024
WORKER_SECONDS = 12
PDF_MEDIA_TYPE = "application/pdf"
KINDS = {"lab_report", "prescription", "discharge_summary", "radiology_report", "clinical_note"}
PHOTO_TYPES = {"image/jpeg": "JPEG", "image/png": "PNG"}
WORKER_ERRORS = {
    "encrypted_pdf", "malformed_pdf", "parser_failure", "parser_unavailable",
    "payload_too_large", "pdf_resource_limit", "suspicious_pdf",
}
PAGE_ISSUES = {None, "ocr_unavailable", "unsupported_scan"}


class DocumentError(ValueError):
    """The message and code are safe for transport and operational logs."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class DocumentMetadata:
    kind: str
    media_type: str
    byte_count: int
    sha256: str
    page_count: int


@dataclass(frozen=True)
class ExtractedPage:
    number: int
    text: str
    method: str
    issue: str | None


@dataclass(frozen=True)
class ExtractionResult:
    document: DocumentMetadata
    status: str
    candidates: tuple[dict, ...]
    page_issues: tuple[tuple[int, str], ...]
    pages: tuple[ExtractedPage, ...]


def _inspect(content: bytes, kind: str, declared_media_type: str, *, ocr: bool, isolated: bool = False) -> dict:
    if len(content) > MAX_DOCUMENT_BYTES:
        raise DocumentError("payload_too_large")
    if kind not in KINDS:
        raise DocumentError("invalid_document_kind")
    if declared_media_type.strip().lower() != PDF_MEDIA_TYPE:
        raise DocumentError("unsupported_media_type")
    if not re.match(rb"%PDF-(?:1\.[0-7]|2\.0)(?:\r\n|[\r\n])", content[:12]):
        raise DocumentError("format_mismatch")
    if not content.rstrip(b" \t\r\n\x00\x0c").endswith(b"%%EOF"):
        raise DocumentError("malformed_pdf")
    pages = _run_worker(content, "ocr" if ocr else "native", isolated=isolated)
    return _with_metadata(content, kind, PDF_MEDIA_TYPE, pages)


def _run_worker(content, mode, *, isolated):
    try:
        script = Path(__file__).with_name("_document_worker.py")
        command = isolated_worker_command(script, mode) if isolated else [sys.executable, "-I", str(script), mode]
        completed = subprocess.run(
            command,
            input=content, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=WORKER_SECONDS, check=True,
        )
        result = json.loads(completed.stdout)
    except subprocess.TimeoutExpired:
        raise DocumentError("parser_timeout") from None
    except (OSError, subprocess.CalledProcessError, ValueError):
        raise DocumentError("parser_failure") from None
    return _worker_result(result)


def _with_metadata(content, kind, media_type, result):
    return {**result, "metadata": DocumentMetadata(
        kind, media_type, len(content), sha256(content).hexdigest(), len(result["pages"]),
    )}


def _worker_result(result: object) -> dict:
    if isinstance(result, dict):
        error = result.get("error")
        if isinstance(error, str) and error in WORKER_ERRORS:
            raise DocumentError(error)
        pages = result.get("pages")
        if isinstance(pages, list) and 1 <= len(pages) <= 20 and all(
            isinstance(page, dict) and set(page) == {"number", "text", "method", "issue"}
            and type(page["number"]) is int and page["number"] == number
            and isinstance(page["text"], str) and "\x00" not in page["text"]
            and page["method"] in ("native", "ocr")
            and page["issue"] in tuple(PAGE_ISSUES)
            and (page["issue"] is None or not page["text"].strip())
            for number, page in enumerate(pages, 1)
        ) and sum(len(page["text"]) for page in pages) <= 100_000:
            return result
    raise DocumentError("parser_failure")


def validate_document(content: bytes, kind: str, declared_media_type: str) -> DocumentMetadata:
    """Inspect PDF structure in a worker and return safe metadata."""
    return _inspect(content, kind, declared_media_type, ocr=False)["metadata"]


def process_document(
    content: bytes, kind: str, declared_media_type: str, *, enable_ocr: bool = False, isolated: bool = False,
) -> ExtractionResult:
    """Produce transient review candidates. Call once for combined validation and extraction."""
    parsed = _inspect(content, kind, declared_media_type, ocr=enable_ocr, isolated=isolated)
    return _structured_result(parsed, kind)


def process_photo(content: bytes, kind: str, media_type: str, *, isolated: bool = True) -> ExtractionResult:
    if len(content) > MAX_DOCUMENT_BYTES:
        raise DocumentError("payload_too_large")
    if kind not in KINDS:
        raise DocumentError("invalid_document_kind")
    mode = PHOTO_TYPES.get(media_type)
    if mode is None:
        raise DocumentError("unsupported_media_type")
    return _structured_result(_with_metadata(content, kind, media_type,
                              _run_worker(content, mode, isolated=isolated)), kind)


def _structured_result(parsed, kind):
    try:
        candidates = extract_candidates(parsed["pages"], kind, parsed["metadata"].sha256)
    except CandidateLimitExceeded:
        raise DocumentError("candidate_limit") from None
    issues = tuple((page["number"], page["issue"]) for page in parsed["pages"] if page["issue"])
    if candidates:
        status = "review_required"
    elif any(issue == "ocr_unavailable" for _, issue in issues):
        status = "ocr_unavailable"
    elif issues:
        status = "unsupported_scan"
    else:
        status = "no_candidates"
    pages = tuple(ExtractedPage(**page) for page in parsed["pages"])
    return ExtractionResult(parsed["metadata"], status, candidates, issues, pages)
