"""Single-document subprocess. Its only protocol is bytes in and JSON out."""

from io import BytesIO
import json
import logging
from pathlib import Path
import sys
import warnings

MAX_BYTES = 6 * 1024 * 1024
MAX_TEXT = 100_000
MAX_PAGES = 20
MAX_OBJECTS = 25_000
MAX_PIXELS = 4_000_000

# Conservative pilot policy. Reject these names even in indirect objects.
BLOCKED_NAMES = {
    "/AA", "/AcroForm", "/Annots", "/EF", "/EmbeddedFile", "/EmbeddedFiles",
    "/Encrypt", "/GoToR", "/ImportData", "/JavaScript", "/JBIG2Decode", "/JS",
    "/JPXDecode", "/Launch", "/Movie", "/OpenAction", "/Rendition", "/RichMedia",
    "/Sound", "/SubmitForm", "/URI", "/XFA", "/3D",
}


class Rejected(Exception):
    pass


class RejectParserWarnings(logging.Handler):
    def emit(self, record):
        raise Rejected("malformed_pdf")


def inspect_objects(reader):
    from pypdf.generic import DictionaryObject, IndirectObject, NameObject, NullObject, StreamObject

    pending = [reader.trailer]
    visited = set()
    for _ in range(MAX_OBJECTS):
        if not pending:
            return
        obj = pending.pop()
        if isinstance(obj, IndirectObject):
            key = (obj.idnum, obj.generation)
            if key not in visited:
                visited.add(key)
                resolved = obj.get_object()
                if resolved is None or isinstance(resolved, NullObject):
                    raise Rejected("malformed_pdf")
                pending.append(resolved)
        elif isinstance(obj, DictionaryObject):
            if BLOCKED_NAMES.intersection(obj) or (
                isinstance(obj, StreamObject) and {"/F", "/FFilter", "/FDecodeParms"}.intersection(obj)
            ):
                raise Rejected("suspicious_pdf")
            pending.extend(obj.values())
        elif isinstance(obj, list):
            pending.extend(obj)
        elif isinstance(obj, NameObject) and obj in BLOCKED_NAMES:
            raise Rejected("suspicious_pdf")
        if len(pending) > MAX_OBJECTS:
            break
    raise Rejected("pdf_resource_limit")


def ocr_image(image, engine):
    from PIL import ImageOps

    if image is None or image.width * image.height > MAX_PIXELS:
        return "", "unsupported_scan"
    image = ImageOps.exif_transpose(image)
    if getattr(image, "n_frames", 1) != 1:
        return "", "unsupported_scan"
    engine.SetImage(image.convert("RGB"))
    text = engine.GetUTF8Text() or ""
    return text, None if text.strip() else "unsupported_scan"


def open_ocr():
    try:
        from tesserocr import PyTessBaseAPI
        # Distribution packages and standalone wheels use different data paths.
        for installed_data in (
            Path("/usr/share/tesseract-ocr/5/tessdata"),
            Path("/usr/share/tesseract-ocr/4.00/tessdata"),
            Path("/usr/share/tessdata"),
        ):
            if (installed_data / "eng.traineddata").is_file():
                return PyTessBaseAPI(path=str(installed_data), lang="eng")
        return PyTessBaseAPI(lang="eng")
    except (ImportError, OSError, RuntimeError):
        return None


def ocr_page(page):
    """Local OCR for a simple single-image scanned PDF page."""
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = MAX_PIXELS
    warnings.simplefilter("error", Image.DecompressionBombWarning)
    engine = open_ocr()
    if engine is None:
        return "", "ocr_unavailable"
    with engine:
        images = page.images
        if len(images) != 1:
            return "", "unsupported_scan"
        return ocr_image(images[0].image, engine)


def extract_photo(content, format_name):
    from PIL import Image

    Image.MAX_IMAGE_PIXELS = MAX_PIXELS
    warnings.simplefilter("error", Image.DecompressionBombWarning)
    try:
        with Image.open(BytesIO(content), formats=[format_name]) as image:
            if image.width * image.height > MAX_PIXELS:
                raise Rejected("pdf_resource_limit")
            image.verify()
        engine = open_ocr()
        if engine is None:
            text, issue = "", "ocr_unavailable"
        else:
            with engine, Image.open(BytesIO(content), formats=[format_name]) as image:
                text, issue = ocr_image(image, engine)
    except (Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise Rejected("pdf_resource_limit") from None
    except (OSError, SyntaxError, ValueError):
        raise Rejected("format_mismatch") from None
    if len(text) > MAX_TEXT:
        raise Rejected("pdf_resource_limit")
    return {"pages": [{"number": 1, "text": text, "method": "ocr", "issue": issue}]}


def extract(content, enable_ocr):
    try:
        from pypdf import PdfReader, apply_configuration
        from pypdf.errors import PdfReadError
    except ImportError:
        raise Rejected("parser_unavailable") from None

    logger = logging.getLogger("pypdf")
    logger.addHandler(RejectParserWarnings())
    logger.propagate = False
    try:
        with apply_configuration(
            page_tree_maximum_entries=80, page_tree_maximum_depth=20,
            maximum_declared_stream_length=MAX_BYTES,
            zlib_maximum_output_length=8_000_000, lzw_maximum_output_length=8_000_000,
            run_length_maximum_output_length=8_000_000,
            stream_decoding_work_maximum_length=16_000_000,
            stream_parsing_work_maximum_count=150_000,
            image_maximum_buffer_size=16_000_000, jbig2dec_binary=None,
        ):
            reader = PdfReader(
                BytesIO(content), strict=True, xref_stream_maximum_entries=MAX_OBJECTS,
                xref_rebuild_maximum_entries=MAX_OBJECTS,
            )
            if reader.is_encrypted:
                raise Rejected("encrypted_pdf")
            inspect_objects(reader)
            if not 1 <= len(reader.pages) <= MAX_PAGES:
                raise Rejected("pdf_resource_limit")
            return read_pages(reader.pages, enable_ocr)
    except PdfReadError:
        raise Rejected("malformed_pdf") from None


def read_pages(pages, enable_ocr):
    extracted = []
    remaining = MAX_TEXT
    for number, page in enumerate(pages, 1):
        text = page.extract_text()
        issue = None
        method = "native"
        if not text.strip():
            if enable_ocr:
                text, issue = ocr_page(page)
                method = "ocr"
            else:
                issue = "unsupported_scan"
        remaining -= len(text)
        if remaining < 0:
            raise Rejected("pdf_resource_limit")
        extracted.append({"number": number, "text": text, "method": method, "issue": issue})
    return {"pages": extracted}


def main():
    if sys.platform.startswith("linux"):
        import resource

        memory = 384 * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (memory, memory))
        resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    try:
        content = sys.stdin.buffer.read(MAX_BYTES + 1)
        if len(content) > MAX_BYTES:
            raise Rejected("payload_too_large")
        mode = sys.argv[1]
        if mode in {"JPEG", "PNG"}:
            result = extract_photo(content, mode)
        else:
            result = extract(content, mode == "ocr")
    except Rejected as exc:
        result = {"error": str(exc)}
    except MemoryError:
        result = {"error": "pdf_resource_limit"}
    except Exception:
        result = {"error": "parser_failure"}
    sys.stdout.write(json.dumps(result))


if __name__ == "__main__":
    main()
