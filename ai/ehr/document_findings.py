"""Conservative line-based candidate extraction for the synthetic PDF pilot."""

from collections import defaultdict
from datetime import date, datetime
import math
import re
from uuid import NAMESPACE_URL, uuid5

PARSER_VERSION = "medtwin-document-rules/2"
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
    r"medication effective date|observation date|report date|study date)\s*:\s*(.{1,100})",
    re.IGNORECASE,
)
LAB_NAME = re.compile(r"[A-Za-z][A-Za-z0-9 ()/%.,+_-]{0,95}")
LAB_RESULT = re.compile(
    r"(?P<value>[<>]=?\s*[+-]?(?:\d+(?:\.\d+)?|\.\d+)|"
    r"[+-]?(?:\d+(?:\.\d+)?|\.\d+)(?:[eE][+-]?\d{1,3})?|"
    r"not detected|detected|nonreactive|reactive|positive|negative|trace|indeterminate)"
    r"(?:\s+(?P<unit>[^\s]+))?", re.I,
)
EXPLICIT_RANGE = re.compile(r"\s+(?:ref(?:erence)?(?: interval| range)?\s*[:=]\s*|\()"
                            r"(?P<range>[^\r\n]{1,80}?)\)?$", re.I)
ABNORMAL = re.compile(r"\s+\[?(H|L|HIGH|LOW|ABNORMAL)\]?$", re.I)
MED_LINE = re.compile(r"(rx|prescription|medication|home medication|historical medication|patient-reported medication)\s*:\s*(.+)", re.IGNORECASE)
TERM_LINE = re.compile(r"(diagnosis|clinical term|medical history|family history|allergies?|symptoms?|procedures?|discharge instructions|findings|impression|comparison|recommendations?|modality|body part|study (?:id|identifier|instance uid)|series (?:uid|instance uid))\s*:\s*(.{1,240})", re.IGNORECASE)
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


def typed_date(raw):
    try:
        if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", raw):
            return {"precision": "day", "value": date.fromisoformat(raw).isoformat()}
        if "T" in raw:
            instant = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            if instant.utcoffset() is not None:
                return {"precision": "instant", "value": instant.isoformat()}
    except ValueError:
        pass
    return None


def apply_date(entries, finding, flags):
    if not entries:
        flags.append("missing_date")
        return
    raw_values = {value for value, _ in entries}
    if len(raw_values) != 1:
        flags.append("conflicting_dates")
        return
    parsed = typed_date(next(iter(raw_values)))
    if parsed:
        finding["effective"] = parsed
    else:
        flags.append("ambiguous_date")


def laboratory(line, flags, kind):
    name, separator, raw = line.partition(":")
    if not separator:
        name, separator, raw = line.partition("=")
    if not separator:
        known = re.match(r"([A-Za-z]+)\s+(.+)", line)
        columns = re.split(r"\s{2,}|\t+", line, maxsplit=1)
        if known and known[1].lower() in LABS:
            name, raw = known.groups()
        elif kind == "lab_report" and len(columns) == 2:
            name, raw = columns
        elif kind == "lab_report" and (row := re.fullmatch(
            r"([A-Za-z][A-Za-z0-9 ()/%.,+_-]{0,95}?)\s+([<>+.-]?\d.+)", line
        )):
            name, raw = row.groups()
        else:
            return None
    name, raw = name.strip(), raw.strip()
    if not LAB_NAME.fullmatch(name):
        return None
    lab = LABS.get(name.lower())
    if not lab and kind != "lab_report":
        return None
    if name.lower() in {"collection date", "specimen date", "report date", "observation date",
                        "specimen", "specimen type", "laboratory", "lab", "method", "patient id"}:
        return None
    # Keep reference intervals and reported flags verbatim. Do not compute abnormality.
    abnormal = ABNORMAL.search(raw)
    if abnormal:
        raw = raw[:abnormal.start()]
    interval = EXPLICIT_RANGE.search(raw)
    if interval:
        raw = raw[:interval.start()]
    match = LAB_RESULT.fullmatch(raw)
    fields = raw.split(maxsplit=1)
    unit = match["unit"] if match else fields[1] if len(fields) == 2 else None
    original = match["value"] if match else fields[0] if fields else None
    value = None
    if match and len(original) <= 30:
        try:
            number = float(original)
            value = number if math.isfinite(number) else None
        except ValueError:
            pass
    if not lab:
        flags.append("unmapped_test")
    if value is None:
        flags.append("non_numeric_result" if match else "unparsed_value")
    if not unit and (value is not None or not match):
        flags.append("missing_unit")
    elif unit and lab and unit not in lab[1]:
        flags.append("unsupported_unit")
    finding = {"kind": "observation", "code": lab[0] if lab else None, "name": name,
               "value": value, "unit": unit, "effective": None}
    return finding, ["collection date", "specimen date", "observation date"], {
        "original_unit": unit, "original_value": original,
        **({"text_result": original} if match and value is None else {}),
        **({"reference_interval": interval["range"]} if interval else {}),
        **({"reported_flag": abnormal[1]} if abnormal else {}),
    }


def medication(match, kind, flags):
    label, text = match[1].lower(), match[2]
    parts = [part.strip() for part in text.split(";")]
    name = parts[0]
    fields = defaultdict(list)
    for part in parts[1:]:
        key, _, value = part.partition(":")
        if key.lower() in {"dose", "route", "frequency", "strength", "duration", "start date", "end date", "prescriber"} and value.strip():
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
    context = {"historical medication": "historical", "patient-reported medication": "patient_reported"}
    evidence = {"medication_context": "documented_prescription" if prescription else context.get(label, "mention")}
    for key in ("strength", "duration", "start date", "end date", "prescriber"):
        unique = set(fields[key])
        if len(unique) > 1:
            flags.append("conflicting_" + key.replace(" ", "_"))
        elif unique:
            value = next(iter(unique))
            evidence[key.replace(" ", "_")] = typed_date(value) if key.endswith("date") else value
            if key.endswith("date") and evidence[key.replace(" ", "_")] is None:
                flags.append("ambiguous_" + key.replace(" ", "_"))
    return finding, ["medication start date", "medication effective date"] if prescription else [], evidence


def parse_line(line, kind, flags):
    if DATE_LINE.fullmatch(line):
        return None
    if match := MED_LINE.fullmatch(line):
        return medication(match, kind, flags)
    if match := TERM_LINE.fullmatch(line):
        label, text = match[1].lower(), match[2]
        assertion = "documented_statement"
        for pattern, status in (
            (r"no\b|denies\b|negative for\b|without\b", "negated"),
            (r"ruled out\b|excluded\b", "ruled_out"),
            (r"suspected\b|possible\b|rule out\b|query\b", "suspected"),
            (r"history of\b|prior\b", "historical"),
        ):
            if re.match(pattern, text, re.I):
                assertion = status
                break
        if label in {"family history", "medical history"}:
            assertion = "family_history" if label == "family history" else "historical"
        return ({"kind": "clinical_term", "code": None, "text": text, "effective": None},
                ["study date"] if kind == "radiology_report" else [],
                {"section": label, "assertion": assertion})
    return laboratory(line, flags, kind)


def extract_candidates(pages, kind, digest):
    candidates = []
    observations = defaultdict(list)
    for page in pages:
        lines = list(source_lines(page))
        dates = dates_for_page(lines)
        context = defaultdict(list)
        for source in lines:
            key, sep, value = source["text"].partition(":")
            key = key.strip().lower()
            if sep and key in {"specimen", "specimen type", "laboratory", "lab", "method", "patient id"}:
                if 0 < len(value.strip()) <= 160:
                    context[key].append((value.strip(), source))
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
            effective_labels = ("observation date",) if (
                finding["kind"] == "observation" and dates["observation date"]
            ) else date_labels
            evidence_dates = [entry for label in effective_labels for entry in dates[label]]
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
            extra_anchors = []
            if finding["kind"] == "observation":
                for key, labels in (
                    ("specimen", ("specimen", "specimen type")), ("method", ("method",)),
                    ("laboratory", ("laboratory", "lab")), ("collection_time", ("collection date", "specimen date")),
                    ("observation_time", ("observation date",)), ("report_time", ("report date",)),
                ):
                    entries = [item for label in labels for item in (dates if key.endswith("_time") else context)[label]]
                    if entries:
                        values = {value for value, _ in entries}
                        if len(values) == 1 and len(entries) <= 8:
                            value = next(iter(values))
                            evidence[key] = typed_date(value) if key.endswith("_time") else value
                            if evidence[key] is None:
                                flags.append("ambiguous_" + key)
                            extra_anchors.append(entries[0][1])
                        else:
                            flags.append("conflicting_" + key)
            if page["method"] == "ocr":
                flags.append("ocr_unverified_reading")
            candidate_id = stable_id(digest, kind, anchor["page"], anchor["start"])
            anchors = [
                {**source, "anchor_id": stable_id(digest, source["page"], source["start"])}
                for source in {source["start"]: source for source in
                               [anchor, *(entry[1] for entry in evidence_dates[:8] + context_dates[:2]),
                                *extra_anchors]}.values()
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
                observations[(finding["code"] or finding["name"].casefold(),
                              evidence.get("specimen"), evidence.get("method"))].append(candidate)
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
