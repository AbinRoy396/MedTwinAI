"""Measure the in-process text parser after the real non-root OCR sandbox."""
from io import BytesIO
import json

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from ai.ehr.document_processing import process_document, process_photo


FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
EFFECTIVE = {"precision": "day", "value": "2026-01-02"}
CASES = [
    ("clean_jpeg", "JPEG", "Collection date: 2026-01-02\nGlucose 88 mg/dL\nFerritin: 55 ng/mL",
     [("glucose", 88., "mg/dL", EFFECTIVE), ("ferritin", 55., "ng/mL", EFFECTIVE)]),
    ("rotated_with_exif", "JPEG", "Collection date: 2026-01-02\nPotassium 4.2 mmol/L",
     [("potassium", 4.2, "mmol/L", EFFECTIVE)]),
    ("low_contrast_png", "PNG", "Collection date: 2026-01-02\nCreatinine 1.1 mg/dL",
     [("creatinine", 1.1, "mg/dL", EFFECTIVE)]),
    ("single_image_pdf", "PDF", "Ferritin: 55 ng/mL\nSodium 140",
     [("ferritin", 55., "ng/mL", None), ("sodium", 140., None, None)]),
    ("blank_png", "PNG", "", []),
]


def edit_distance(left, right):
    row = list(range(len(right) + 1))
    for i, a in enumerate(left, 1):
        new = [i]
        for j, b in enumerate(right, 1):
            new.append(min(row[j] + 1, new[-1] + 1, row[j - 1] + (a != b)))
        row = new
    return row[-1]


def fixture(name, fmt, text):
    image = Image.new("RGB", (1100, 450), "white")
    ImageDraw.Draw(image).multiline_text((35, 40), text, font=ImageFont.truetype(FONT, 42),
                                        fill="#a9a9a9" if name == "low_contrast_png" else "black", spacing=16)
    options = {}
    if name == "rotated_with_exif":
        image = image.transpose(Image.Transpose.ROTATE_90)
        exif = Image.Exif()
        exif[274] = 6
        options["exif"] = exif
    if name == "low_contrast_png":
        image = image.filter(ImageFilter.GaussianBlur(1.5))
    out = BytesIO()
    image.save(out, format=fmt, **options)
    return out.getvalue()


def run():
    rows = []
    for name, fmt, text, expected in CASES:
        content = fixture(name, fmt, text)
        result = (process_document(content, "lab_report", "application/pdf", enable_ocr=True, isolated=True)
                  if fmt == "PDF" else process_photo(content, "lab_report", "image/jpeg" if fmt == "JPEG" else "image/png"))
        actual = []
        for candidate in result.candidates:
            row = candidate["proposed"]
            if row["kind"] != "observation":
                continue
            assert "ocr_unverified_reading" in candidate["flags"]
            actual.append((row["name"].lower(), row["value"], row["unit"], row["effective"]))
        words = " ".join(text.split())
        recognized = " ".join(" ".join(page.text for page in result.pages).split())
        gold_by_name = {row[0]: row for row in expected}
        rows.append({"fixture": name, "status": result.status, "reference_characters": len(words),
                     "character_edits": edit_distance(words, recognized), "reference_words": len(words.split()),
                     "word_edits": edit_distance(words.split(), recognized.split()), "expected_fields": len(expected),
                     "emitted_fields": len(actual), "fully_correct_fields": sum(item in actual for item in expected),
                     "correct_unit_present_or_missing": sum(row[2] == gold_by_name[row[0]][2]
                                                           for row in actual if row[0] in gold_by_name),
                     "correct_date_present_or_missing": sum(row[3] == gold_by_name[row[0]][3]
                                                           for row in actual if row[0] in gold_by_name),
                     "actual": actual, "recognized_synthetic_text": recognized})
    return rows


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
