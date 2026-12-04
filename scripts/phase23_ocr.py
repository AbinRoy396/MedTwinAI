"""Measure local OCR on synthetic-only medical document fixtures."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from ai.ehr.document_processing import process_document, process_photo

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
COLLECTION_DATE = "Collection date: 2026-01-02"
LAB_PAGE_ONE = f"{COLLECTION_DATE}\nGlucose 88 mg/dL\nFerritin: 55 ng/mL"
LAB_PAGE_TWO = "Potassium 4.2 mmol/L\nSodium 140"
PRESCRIPTION = (
    "Prescription date: 2026-01-02\n"
    "Rx: metformin; dose: 500 mg; route: oral; frequency: daily"
)
EXPECTED_LABS = [
    ("glucose", 88.0, "mg/dL", {"precision": "day", "value": "2026-01-02"}),
    ("ferritin", 55.0, "ng/mL", {"precision": "day", "value": "2026-01-02"}),
]


def edit_distance(left, right):
    previous = list(range(len(right) + 1))
    for index, left_item in enumerate(left, start=1):
        current = [index]
        for right_index, right_item in enumerate(right, start=1):
            current.append(min(
                previous[right_index] + 1,
                current[-1] + 1,
                previous[right_index - 1] + (left_item != right_item),
            ))
        previous = current
    return previous[-1]


def image_page(text, style="clean", *, width=1600):
    image = Image.new("RGB", (width, 900), "white")
    draw = ImageDraw.Draw(image)
    draw.multiline_text(
        (90, 110), text, font=ImageFont.truetype(FONT_PATH, 54),
        fill="black", spacing=34,
    )
    if style == "low_contrast":
        image = ImageEnhance.Contrast(image).enhance(0.55)
        image = ImageEnhance.Brightness(image).enhance(0.92)
        image = image.filter(ImageFilter.GaussianBlur(1.0))
    elif style == "skewed":
        image = image.rotate(4, resample=Image.Resampling.BICUBIC, expand=False, fillcolor="white")
    elif style == "blurred":
        image = image.filter(ImageFilter.GaussianBlur(1.6))
    elif style == "phone_photo":
        canvas = Image.new("RGB", (1800, 1200), (183, 180, 171))
        shadow = Image.new("RGBA", (1700, 1000), (30, 30, 30, 90)).filter(
            ImageFilter.GaussianBlur(28)
        )
        canvas.paste(shadow, (76, 80), shadow)
        canvas.paste(image.resize((1600, 900)), (100, 100))
        image = canvas.rotate(-2.2, resample=Image.Resampling.BICUBIC, expand=False,
                              fillcolor=(168, 166, 159))
        image = ImageEnhance.Brightness(image).enhance(0.93)
    return image


def image_bytes(image, *, exif_orientation=None):
    from io import BytesIO

    output = BytesIO()
    options = {"format": "JPEG", "quality": 68, "optimize": True}
    if exif_orientation is not None:
        exif = Image.Exif()
        exif[274] = exif_orientation
        options["exif"] = exif
    image.save(output, **options)
    return output.getvalue()


def pdf_bytes(pages):
    from io import BytesIO

    output = BytesIO()
    pages[0].save(output, format="PDF", save_all=True, append_images=pages[1:])
    return output.getvalue()


def extract_case(name, media_type, content, expected_text, expected_fields, *,
                 kind="lab_report", expected_medications=()):
    if media_type == "application/pdf":
        result = process_document(content, kind, media_type, enable_ocr=True, isolated=True)
    else:
        result = process_photo(content, kind, media_type, isolated=True)
    actual_text = "\n".join(page.text.strip() for page in result.pages if page.text.strip())
    gold_text = "\n".join(expected_text.splitlines()).strip()
    normalized_actual = " ".join(actual_text.split())
    normalized_gold = " ".join(gold_text.split())
    char_errors = edit_distance(normalized_gold, normalized_actual)
    word_errors = edit_distance(normalized_gold.split(), normalized_actual.split())
    observations = [
        row for row in result.candidates
        if row["proposed"].get("kind") == "observation"
    ]
    medications = [
        row for row in result.candidates
        if row["proposed"].get("kind") == "medication"
    ]
    predicted = {row["proposed"]["name"].strip().lower(): row["proposed"] for row in observations}
    true_positive = sum(
        name in predicted
        and predicted[name].get("value") == value
        and predicted[name].get("unit") == unit
        and predicted[name].get("effective") == effective
        for name, value, unit, effective in expected_fields
    )
    matched_names = [
        (name, predicted[name]) for name, _, _, _ in expected_fields if name in predicted
    ]
    units_correct = sum(
        actual.get("unit") == unit
        for (name, actual), (_, _, unit, _) in zip(
            matched_names,
            [row for row in expected_fields if row[0] in predicted],
        )
    )
    dates_correct = sum(
        predicted[name].get("effective") == effective
        for name, _, _, effective in expected_fields if name in predicted
    )
    return {
        "fixture": name,
        "kind": kind,
        "media_type": media_type,
        "input_sha256": sha256(content).hexdigest(),
        "byte_count": len(content),
        "status": result.status,
        "page_count": result.document.page_count,
        "page_issues": [list(issue) for issue in result.page_issues],
        "reference_characters": len(normalized_gold),
        "character_edits": char_errors,
        "character_error_rate": char_errors / len(normalized_gold) if normalized_gold else None,
        "reference_words": len(normalized_gold.split()),
        "word_edits": word_errors,
        "word_error_rate": word_errors / len(normalized_gold.split()) if normalized_gold.split() else None,
        "expected_fields": len(expected_fields),
        "emitted_fields": len(observations),
        "exact_fields": true_positive,
        "unit_correct_count": units_correct,
        "unit_evaluated_count": len(matched_names),
        "date_correct_count": dates_correct,
        "date_evaluated_count": len(matched_names),
        "unknown_ferritin_preserved": any(
            row["proposed"]["name"].strip().lower() == "ferritin"
            and row["proposed"].get("code") is None
            for row in observations
        ),
        "recognized_text": actual_text,
        "observations": [row["proposed"] for row in observations],
        "expected_medications": len(expected_medications),
        "emitted_medications": len(medications),
        "exact_medications": sum(
            any(all(row["proposed"].get(key) == value for key, value in expected.items())
                for row in medications)
            for expected in expected_medications
        ),
        "medication_candidates": [row["proposed"] for row in medications],
        "medication_candidates_unverified": all(
            "ocr_unverified_reading" in row["flags"] for row in medications
        ),
    }


def aggregate(rows):
    text_rows = [row for row in rows if row["reference_characters"]]
    expected = sum(row["expected_fields"] for row in rows)
    emitted = sum(row["emitted_fields"] for row in rows)
    exact = sum(row["exact_fields"] for row in rows)
    units = sum(row["unit_correct_count"] for row in rows)
    unit_total = sum(row["unit_evaluated_count"] for row in rows)
    dates = sum(row["date_correct_count"] for row in rows)
    date_total = sum(row["date_evaluated_count"] for row in rows)
    expected_meds = sum(row["expected_medications"] for row in rows)
    emitted_meds = sum(row["emitted_medications"] for row in rows)
    exact_meds = sum(row["exact_medications"] for row in rows)
    char_total = sum(row["reference_characters"] for row in text_rows)
    char_edits = sum(row["character_edits"] for row in text_rows)
    word_total = sum(row["reference_words"] for row in text_rows)
    word_edits = sum(row["word_edits"] for row in text_rows)
    return {
        "document_count": len(rows),
        "text_bearing_document_count": len(text_rows),
        "pages": sum(row["page_count"] for row in rows),
        "character_error_rate": char_edits / char_total if char_total else None,
        "character_edits": char_edits,
        "reference_characters": char_total,
        "word_error_rate": word_edits / word_total if word_total else None,
        "word_edits": word_edits,
        "reference_words": word_total,
        "field_precision": exact / emitted if emitted else None,
        "field_recall": exact / expected if expected else None,
        "exact_fields": exact,
        "emitted_fields": emitted,
        "expected_fields": expected,
        "unit_accuracy_on_matched_names": units / unit_total if unit_total else None,
        "unit_correct": units,
        "unit_evaluated": unit_total,
        "date_accuracy_on_matched_names": dates / date_total if date_total else None,
        "date_correct": dates,
        "date_evaluated": date_total,
        "medication_precision": exact_meds / emitted_meds if emitted_meds else None,
        "medication_recall": exact_meds / expected_meds if expected_meds else None,
        "exact_medications": exact_meds,
        "emitted_medications": emitted_meds,
        "expected_medications": expected_meds,
        "page_failure_count": sum(
            bool(row["page_issues"]) or (row["reference_characters"] > 0 and not row["recognized_text"])
            for row in rows
        ),
        "definition": (
            "CER/WER use whitespace-normalized full-page OCR text. Field precision/recall require exact "
            "name/value/unit/date equality; unit/date accuracy is conditional on a predicted expected name."
        ),
    }


def run():
    clean = image_page(LAB_PAGE_ONE)
    rotated = image_page(f"{COLLECTION_DATE}\nPotassium 4.2 mmol/L")
    exif_image = rotated.rotate(90, expand=True)
    low_contrast = image_page(LAB_PAGE_ONE, "low_contrast")
    skewed = image_page(LAB_PAGE_ONE, "skewed")
    blurred = image_page(LAB_PAGE_ONE, "blurred")
    phone_photo = image_page(LAB_PAGE_ONE, "phone_photo")
    page_two = image_page(LAB_PAGE_TWO)
    blank = Image.new("RGB", (1200, 800), "white")
    prescription = image_page(PRESCRIPTION, width=2200)
    cases = [
        ("synthetic_clean_photo", "image/jpeg", image_bytes(clean), LAB_PAGE_ONE, EXPECTED_LABS, "lab_report"),
        ("synthetic_exif_rotated_photo", "image/jpeg", image_bytes(exif_image, exif_orientation=6),
         f"{COLLECTION_DATE}\nPotassium 4.2 mmol/L",
         [("potassium", 4.2, "mmol/L", {"precision": "day", "value": "2026-01-02"})], "lab_report"),
        ("synthetic_low_contrast_photo", "image/jpeg", image_bytes(low_contrast), LAB_PAGE_ONE,
         EXPECTED_LABS, "lab_report"),
        ("synthetic_skewed_photo", "image/jpeg", image_bytes(skewed), LAB_PAGE_ONE,
         EXPECTED_LABS, "lab_report"),
        ("synthetic_blurred_phone_photo", "image/jpeg", image_bytes(phone_photo), LAB_PAGE_ONE,
         EXPECTED_LABS, "lab_report"),
        ("synthetic_scanned_pdf", "application/pdf", pdf_bytes([clean]), LAB_PAGE_ONE,
         EXPECTED_LABS, "lab_report"),
        ("synthetic_two_page_scanned_pdf", "application/pdf", pdf_bytes([clean, page_two]),
         f"{LAB_PAGE_ONE}\n{LAB_PAGE_TWO}",
         EXPECTED_LABS + [
             ("potassium", 4.2, "mmol/L", None),
             ("sodium", 140.0, None, None),
         ], "lab_report"),
        ("synthetic_blank_photo", "image/jpeg", image_bytes(blank), "", [], "lab_report"),
    ]
    rows = [
        extract_case(name, media_type, content, expected_text, expected_fields, kind=kind)
        for name, media_type, content, expected_text, expected_fields, kind in cases
    ]
    rows.append(extract_case(
        "synthetic_prescription_photo", "image/jpeg", image_bytes(prescription), PRESCRIPTION, [],
        kind="prescription",
        expected_medications=[{
            "kind": "medication", "ingredient_code": "metformin", "name": "metformin",
            "dose": "500 mg", "route": "oral", "frequency": "daily", "effective": None,
        }],
    ))
    return {
        "runtime": {
            "python": sys.version,
            "platform": sys.platform,
            "all_documents_synthetic": True,
            "external_ocr_service_used": False,
            "patient_data_used": False,
        },
        "aggregate": aggregate(rows),
        "results_by_fixture": rows,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
