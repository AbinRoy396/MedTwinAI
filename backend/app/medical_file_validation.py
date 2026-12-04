"""Bounded technical recognition for medical photographs and a narrow DICOM subset."""

from datetime import datetime
from io import BytesIO
import re
from struct import unpack_from

from PIL import Image, ImageFile

from .document_lifecycle import DocumentServiceError


MAX_PIXELS = 12_000_000
MAX_DIMENSION = 4096
MAX_METADATA = 256 * 1024
MAX_ELEMENTS = 4096
EXPLICIT_LE = "1.2.840.10008.1.2.1"
EXTENSIONS = {"image/jpeg": {"jpg", "jpeg"}, "image/png": {"png"}, "application/dicom": {"dcm", "dicom", ""}}
LONG_VR = frozenset({b"OB", b"OD", b"OF", b"OL", b"OV", b"OW", b"SQ", b"SV", b"UC", b"UN", b"UR", b"UT", b"UV"})
SHORT_VR = frozenset({b"AE", b"AS", b"AT", b"CS", b"DA", b"DS", b"DT", b"FD", b"FL", b"IS", b"LO",
                      b"LT", b"PN", b"SH", b"SL", b"SS", b"ST", b"TM", b"UI", b"UL", b"US"})
FIELDS = {
    (2, 0): b"UL", (2, 1): b"OB", (2, 2): b"UI", (2, 3): b"UI", (2, 16): b"UI", (2, 18): b"UI",
    (8, 22): b"UI", (8, 24): b"UI", (8, 32): b"DA", (8, 48): b"TM", (8, 96): b"CS",
    (16, 32): b"LO", (24, 21): b"CS", (32, 13): b"UI", (32, 14): b"UI",
    (40, 8): b"IS", (40, 16): b"US", (40, 17): b"US",
}


def display_filename(raw: str, mime: str) -> str:
    if (not isinstance(raw, str) or not raw or len(raw) > 100 or raw in {".", ".."}
            or "/" in raw or chr(92) in raw or ":" in raw or not raw.isprintable()):
        raise DocumentServiceError("invalid_input")
    base, dot, ext = raw.rpartition(".")
    if (dot and not base) or (ext.casefold() if dot else "") not in EXTENSIONS[mime] or (
        not dot and mime != "application/dicom"
    ):
        raise DocumentServiceError("format_mismatch")
    # Restrict display text independently of generated, opaque storage references.
    return re.sub(r"[^A-Za-z0-9._ -]", "_", raw).strip(" .") or "medical-file"


def _dimensions(rows: int, columns: int):
    if (not 1 <= rows <= MAX_DIMENSION or not 1 <= columns <= MAX_DIMENSION
            or rows * columns > MAX_PIXELS):
        raise DocumentServiceError("image_dimensions_exceeded")


def _raster(content, mime):
    image_format, trailer = ("JPEG", bytes.fromhex("ffd9")) if mime == "image/jpeg" else (
        "PNG", bytes.fromhex("0000000049454e44ae426082"),
    )
    if not content.endswith(trailer):
        raise DocumentServiceError("malformed_medical_file")
    try:
        with Image.open(BytesIO(content), formats=[image_format]) as image:
            width, height = image.size
            _dimensions(height, width)
            if getattr(image, "n_frames", 1) != 1 or ImageFile.LOAD_TRUNCATED_IMAGES:
                raise DocumentServiceError("malformed_medical_file")
            image.verify()
        with Image.open(BytesIO(content), formats=[image_format]) as image:
            image.load()
    except DocumentServiceError:
        raise
    except Image.DecompressionBombError:
        raise DocumentServiceError("image_dimensions_exceeded") from None
    except (OSError, ValueError, SyntaxError, OverflowError):
        raise DocumentServiceError("malformed_medical_file") from None
    return {"width": width, "height": height, "frames": 1}


def _dicom(content, patient_id):
    # Explicit VR little-endian, definite length and flat elements only. No
    # codec, recursive sequence traversal or pixel interpretation.
    if content[:128] != bytes(128):
        raise DocumentServiceError("unsupported_dicom_profile")
    raw = memoryview(content)
    values, offset, meta_end, previous, pixels = {}, 132, None, (-1, -1), False
    for _ in range(MAX_ELEMENTS):
        if offset == len(raw):
            break
        if offset > MAX_METADATA or len(raw) - offset < 8:
            raise DocumentServiceError("malformed_medical_file")
        tag = unpack_from("<HH", raw, offset)
        vr = bytes(raw[offset + 4:offset + 6])
        if tag <= previous or (offset == 132 and tag != (2, 0)):
            raise DocumentServiceError("malformed_medical_file")
        previous = tag
        if tag[0] < 2 or (meta_end is not None and ((offset < meta_end) != (tag[0] == 2))):
            raise DocumentServiceError("malformed_medical_file")
        if vr == b"SQ":
            raise DocumentServiceError("unsupported_dicom_profile")
        if vr in LONG_VR:
            if len(raw) - offset < 12 or raw[offset + 6:offset + 8] != b"\x00\x00":
                raise DocumentServiceError("malformed_medical_file")
            length, start = unpack_from("<I", raw, offset + 8)[0], offset + 12
        elif vr in SHORT_VR:
            length, start = unpack_from("<H", raw, offset + 6)[0], offset + 8
        else:
            raise DocumentServiceError("unsupported_dicom_profile")
        if length == 0xFFFFFFFF:
            raise DocumentServiceError("unsupported_dicom_profile")
        offset = start + length
        if length % 2 or offset > len(raw) or (tag[0] == 2 and meta_end is not None and offset > meta_end):
            raise DocumentServiceError("malformed_medical_file")
        if tag == (0x7FE0, 0x0010):
            if vr not in {b"OB", b"OW"} or not length or offset != len(raw):
                raise DocumentServiceError("unsupported_dicom_profile")
            pixels = True
            break
        if offset > MAX_METADATA or (tag in FIELDS and (vr != FIELDS[tag] or length > 128)):
            raise DocumentServiceError("malformed_medical_file")
        if tag in FIELDS:
            values[tag] = bytes(raw[start:offset])
        if tag == (2, 0):
            if length != 4:
                raise DocumentServiceError("malformed_medical_file")
            meta_end = offset + unpack_from("<I", raw, start)[0]
        if tag == (2, 16) and _tag_text(values, tag) != EXPLICIT_LE:
            raise DocumentServiceError("unsupported_dicom_profile")
    else:
        raise DocumentServiceError("malformed_medical_file")

    if not meta_end or meta_end > len(raw) or values.get((2, 1)) != b"\x00\x01":
        raise DocumentServiceError("malformed_medical_file")
    if _tag_text(values, (2, 16)) != EXPLICIT_LE:
        raise DocumentServiceError("unsupported_dicom_profile")
    _uid(values, (2, 18))  # Required implementation class for the Part 10 envelope.
    study, series, sop = (_uid(values, tag) for tag in ((32, 13), (32, 14), (8, 24)))
    if sop != _uid(values, (2, 3)) or _uid(values, (2, 2)) != _uid(values, (8, 22)):
        raise DocumentServiceError("malformed_medical_file")
    selected = _tag_text(values, (16, 32))
    if selected and selected != patient_id:
        raise DocumentServiceError("patient_metadata_conflict")
    tags = ((40, 16), (40, 17))
    if any(tag in values and len(values[tag]) != 2 for tag in tags):
        raise DocumentServiceError("malformed_medical_file")
    rows, columns = (unpack_from("<H", values[tag])[0] if tag in values else None for tag in tags)
    frame_value = _tag_text(values, (40, 8))
    if frame_value and not re.fullmatch(r"[1-9][0-9]{0,3}", frame_value):
        raise DocumentServiceError("malformed_medical_file")
    frames = int(frame_value) if frame_value else None
    if rows is not None or columns is not None or pixels:
        _dimensions(rows or 0, columns or 0)
    if (frames or 1) * (rows or 1) * (columns or 1) > 24_000_000:
        raise DocumentServiceError("image_dimensions_exceeded")
    study_date = _tag_text(values, (8, 32))
    if study_date:
        try:
            if not re.fullmatch(r"[0-9]{8}", study_date):
                raise ValueError
            study_date = datetime.strptime(study_date, "%Y%m%d").date().isoformat()
        except ValueError:
            raise DocumentServiceError("malformed_medical_file") from None
    study_time = _tag_text(values, (8, 48))
    if study_time and not re.fullmatch(r"(?:[01][0-9]|2[0-3])(?:[0-5][0-9](?:[0-5][0-9](?:\.[0-9]{1,6})?)?)?", study_time):
        raise DocumentServiceError("malformed_medical_file")
    modality, body_part = (_tag_text(values, tag) for tag in ((8, 96), (24, 21)))
    for label in (modality, body_part):
        if label and not re.fullmatch(r"[A-Z0-9_ ]{1,16}", label):
            raise DocumentServiceError("malformed_medical_file")
    return {"study_uid": study, "series_uid": series, "sop_uid": sop, "modality": modality,
            "body_part": body_part, "study_date": study_date, "study_time": study_time,
            "height": rows, "width": columns, "frames": frames, "pixel_data_present": pixels,
            "patient_identity": "matching_tag" if selected else "not_documented"}


def _tag_text(values, tag):
    try:
        return values.get(tag, b"").rstrip(b" \x00").decode("ascii") or None
    except UnicodeError:
        raise DocumentServiceError("malformed_medical_file") from None


def _uid(values, tag):
    value = _tag_text(values, tag)
    if not value or len(value) > 64 or not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*))+", value):
        raise DocumentServiceError("malformed_medical_file")
    return value


# This profile accepts metadata-only linkage for these DICOM modality codes.
# An anatomical label does not by itself establish a modality or a model task.
_RADIOGRAPHY = frozenset({"CR", "DX", "RG"})
_DICOM_MODALITIES = _RADIOGRAPHY | {"CT", "MR", "US", "ECG", "MG", "RF", "XA", "NM", "PT", "OT", "SC"}
_CATEGORY_MODALITIES = {
    "chest_xray": _RADIOGRAPHY,
    "echocardiography": {"US"},
    "ecg_report": {"ECG"},
    "kidney_ultrasound": {"US"},
    "kidney_ct": {"CT"},
    "liver_ultrasound": {"US"},
    "liver_ct": {"CT"},
    "cardiac_ct_mri": {"CT", "MR"},
    "other_imaging": _DICOM_MODALITIES,
}


def dicom_category_error(category: str, modality: str | None) -> str | None:
    if not modality:
        return "missing_dicom_modality"
    if modality not in _DICOM_MODALITIES:
        return "unsupported_dicom_modality"
    if modality not in _CATEGORY_MODALITIES.get(category, ()):
        return "modality_category_mismatch"
    return None


def validate_attachment(content: bytes, declared: str, filename: str, patient_id: str):
    if content.startswith(b"\xff\xd8\xff"):
        mime = "image/jpeg"
    elif content.startswith(bytes.fromhex("89504e470d0a1a0a")):
        mime = "image/png"
    elif content[128:132] == b"DICM":
        mime = "application/dicom"
    else:
        raise DocumentServiceError("unsupported_media_type")
    if declared.strip().lower() != mime:
        raise DocumentServiceError("format_mismatch")
    name = display_filename(filename, mime)
    return mime, name, _dicom(content, patient_id) if mime == "application/dicom" else _raster(content, mime)
