"""Conservative line-based candidate extraction for the synthetic PDF pilot."""

from collections import defaultdict
from datetime import date
import math
import re
from uuid import NAMESPACE_URL, uuid5

PARSER_VERSION = "medtwin-document-rules/1"
# Internal pilot identifiers, with explicit unit spellings and no conversion.
LABS = {
    "hemoglobin": ("hemoglobin", {"g/dL", "g/L"}),
    "creatinine": ("creatinine", {"mg/dL", "µmol/L", "umol/L"}),
    "glucose": ("glucose", {"mg/dL", "mmol/L"}),
    "potassium": ("potassium", {"mmol/L", "mEq/L"}),
    "sodium": ("sodium", {"mmol/L", "mEq/L"}),
    "alt": ("alt", {"U/L"}),
    "ast": ("ast", {"U/L"}),
    "hba1c": ("hba1c", {"%"}),
}
INGREDIENTS = {"metformin", "lisinopril", "amlodipine", "acetaminophen", "ibuprofen"}
DATE_LINE = re.compile(
    r"(collection date|specimen date|prescription date|medication start date|"
    r"medication effective date|observation date)\s*:\s*(.{1,100})",
    re.IGNORECASE,
)
LAB_LINE = re.compile(
    r"(?P<name>[A-Za-z][A-Za-z0-9 ]{0,29}?)\s*[:=]?\s+"
    r"(?P<value>[+-]?(?:\d+(?:\.\d+)?|\.\d+))"
    r"(?:\s+(?P<unit>[^\s]+))?", re.ASCII,
)
MED_LINE = re.compile(r"(rx|prescription|medication|home medication)\s*:\s*(.+)", re.IGNORECASE)
TERM_LINE = re.compile(r"(diagnosis|clinical term)\s*:\s*(.{1,240})", re.IGNORECASE)
MAX_CANDIDATES = 250


class CandidateLimitExceeded(Exception):
    pass


def source_lines(page):
    offset = 0
    for original in page["text"].splitlines(keepends=True):
        text = original.rstrip("\r\n")
        if text.strip():
            yield {"page": page["number"], "text": text, "start": offset,
                   "end": offset + len(text), "box": None, "method": page["method"]}
        offset += len(original)


def stable_id(digest, *parts):
    return str(uuid5(NAMESPACE_URL, ":".join((PARSER_VERSION, digest, *map(str, parts)))))


def dates_for_page(lines):
    dates = defaultdict(list)
    for anchor in lines:
        match = DATE_LINE.fullmatch(anchor["text"].strip())
        if match:
            dates[match[1].lower()].append((match[2], anchor))
    return dates


def apply_date(entries, finding, flags):
    if not entries:
        flags.append("missing_date")
        return
    raw_values = {value for value, _ in entries}
    if len(raw_values) != 1:
        flags.append("conflicting_dates")
        return
    raw = next(iter(raw_values))
    try:
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", raw):
            raise ValueError
        finding["effective"] = {"precision": "day", "value": date.fromisoformat(raw).isoformat()}
    except ValueError:
        flags.append("ambiguous_date")


def laboratory(line, flags):
    # Accept a damaged value as a flagged candidate rather than correcting it.
    name_match = re.match(r"([A-Za-z][A-Za-z0-9 ]{0,29}?)\s*[:=]|^([A-Za-z]+)\s+", line)
    if not name_match:
        return None
    name = (name_match[1] or name_match[2]).strip()
    if name.lower() not in LABS:
        return None
    code, units = LABS[name.lower()]
    raw = line[name_match.end():].strip()
    fields = raw.split(maxsplit=1)
    match = LAB_LINE.fullmatch(f"{name} {raw}")
    unit = fields[1] if len(fields) == 2 else None
    value = float(match["value"]) if match and len(match["value"]) <= 30 else None
    if value is None or not math.isfinite(value):
        flags.append("unparsed_value")
        value = None
    if not unit:
        flags.append("missing_unit")
    elif unit not in units:
        flags.append("unsupported_unit")
    finding = {"kind": "observation", "code": code, "name": name, "value": value,
               "unit": unit, "effective": None}
    return finding, ["collection date", "specimen date", "observation date"], {
        "original_unit": unit, "original_value": fields[0] if fields else None,
    }


def medication(match, kind, flags):
    label, text = match[1].lower(), match[2]
    parts = [part.strip() for part in text.split(";")]
    name = parts[0]
    fields = defaultdict(list)
    for part in parts[1:]:
        key, _, value = part.partition(":")
        if key.lower() in {"dose", "route", "frequency"} and value.strip():
            fields[key.lower()].append(value.strip())
        else:
            flags.append("unparsed_medication_detail")
    # Free-form names are retained verbatim, including ambiguous spellings.
    code = name.lower() if name.lower() in INGREDIENTS else None
    if code is None:
        flags.append("unmapped_medication")
    finding = {"kind": "medication", "ingredient_code": code, "name": name, "effective": None}
    for key in ("dose", "route", "frequency"):
        unique = set(fields[key])
        finding[key] = next(iter(unique)) if len(unique) == 1 else None
        if len(unique) > 1:
            flags.append(f"conflicting_{key}")
        elif not unique:
            flags.append(f"missing_{key}")
    prescription = kind == "prescription" and label in {"rx", "prescription"}
    return finding, ["medication start date", "medication effective date"] if prescription else [], {
        "medication_context": "documented_prescription" if prescription else "mention",
    }


def parse_line(line, kind, flags):
    if match := MED_LINE.fullmatch(line):
        return medication(match, kind, flags)
    if match := TERM_LINE.fullmatch(line):
        return (
            {"kind": "clinical_term", "code": None, "text": match[2], "effective": None},
            [], {},
        )
    return laboratory(line, flags)


def extract_candidates(pages, kind, digest):
    candidates = []
    observations = defaultdict(list)
    for page in pages:
        lines = list(source_lines(page))
        dates = dates_for_page(lines)
        prescriptions = sum(
            bool(re.match(r"\s*(?:rx|prescription)\s*:", anchor["text"], re.IGNORECASE))
            for anchor in lines
        ) if kind == "prescription" else 0
        for anchor in lines:
            line = anchor["text"].strip()
            if len(line) > 500:
                continue
            flags = []
            parsed = parse_line(line, kind, flags)
            if parsed is None:
                continue
            finding, date_labels, evidence = parsed
            evidence_dates = [entry for label in date_labels for entry in dates[label]]
            context_dates = dates["prescription date"] if evidence.get(
                "medication_context"
            ) == "documented_prescription" else []
            # Multiple copies of a date add no evidence. Keep output bounded.
            if (evidence_dates and prescriptions > 1
                    and evidence.get("medication_context") == "documented_prescription"):
                flags.append("ambiguous_medication_date_scope")
            elif len(evidence_dates) > 8:
                flags.append("excess_date_labels")
            else:
                apply_date(evidence_dates, finding, flags)
            if page["method"] == "ocr":
                flags.append("ocr_unverified_reading")
            candidate_id = stable_id(digest, kind, anchor["page"], anchor["start"])
            anchors = [
                {**source, "anchor_id": stable_id(digest, source["page"], source["start"])}
                for source in [anchor, *(entry[1] for entry in evidence_dates[:8] + context_dates[:2])]
            ]
            candidate = {
                "candidate_id": candidate_id, "revision": 1, "parser_version": PARSER_VERSION,
                "anchors": anchors, "proposed": finding, "flags": flags,
                "evidence": evidence, "latest_review": None, "verification_status": "unverified",
            }
            candidates.append(candidate)
            if len(candidates) > MAX_CANDIDATES:
                raise CandidateLimitExceeded
            if finding["kind"] == "observation":
                observations[finding["code"]].append(candidate)
    for group in observations.values():
        flag_conflicts(group)
    for candidate in candidates:
        candidate["extraction_status"] = "needs_clarification" if candidate["flags"] else "parsed"
    return tuple(candidates)


def flag_conflicts(group):
    for candidate in group:
        finding = candidate["proposed"]
        for other in group:
            comparison = other["proposed"]
            if comparison["value"] is None or finding["value"] is None:
                continue
            if comparison["effective"] and finding["effective"] and comparison["effective"] != finding["effective"]:
                continue
            if (comparison["value"], comparison["unit"]) != (finding["value"], finding["unit"]):
                candidate["flags"].append("potential_lab_conflict")
                break
