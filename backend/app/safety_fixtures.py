from .safety_chart import Chart, UNITS

SCENARIOS = ("stable", "declining", "allergy", "interaction", "symptom", "duplicate",
             "missing", "conflict", "liver", "review", "unknown", "stale", "urgent",
             "dual", "angioedema", "hepatic", "cardiac", "postcourse", "ambiguous", "ckd")


EXTRA = {
    "potassium_pair": ("spironolactone", "losartan"),
    "class_overlap": ("empagliflozin", "dapagliflozin"),
    "liver_change": ("atorvastatin",),
    "stenosis": ("amlodipine",),
    "anuria": ("furosemide",),
    "unknown_start": ("glimepiride",),
    "albuminuria": ("empagliflozin",),
    "brand_overlap": ("amlodipine", "amlodipine"),
    "volume": ("furosemide", "dapagliflozin"),
}
SCENARIOS += tuple(EXTRA)


def fixture(name: str) -> Chart:
    if name not in SCENARIOS:
        raise ValueError("Unknown synthetic scenario")
    course = dict(recorded_name="metformin", strength="500 mg", route="oral",
                  formulation="immediate-release tablet", started="2025-12-01",
                  schedule="synthetic morning record")
    courses = [course]
    if name in {"dual", "angioedema", "hepatic", "postcourse", "ambiguous", "ckd"}:
        courses = [dict(course, recorded_name="Zestril", strength="10 mg", formulation="tablet")]
    if name in {"dual", "ambiguous"}:
        courses.append(dict(course, recorded_name="Cozaar", strength="25 mg", formulation="film-coated tablet"))
    if name == "postcourse":
        courses[0]["stopped"] = "2026-02-01"
    if name in {"duplicate", "conflict"}:
        courses.append(dict(course, strength="850 mg" if name == "conflict" else "500 mg"))
    if name in {"interaction", "unknown"}:
        courses.append(dict(recorded_name="topiramate" if name == "interaction" else "unknown",
                            started="2026-01-01"))
    if name in EXTRA:
        from .medication_reference import CATALOG
        courses = [dict(course, recorded_name=k, strength=CATALOG[k].strength[0],
                        formulation=CATALOG[k].formulation) for k in EXTRA[name]]
        if name == "brand_overlap":
            courses[0]["recorded_name"] = "Norvasc"
        if name == "unknown_start":
            courses[0]["started"] = None
    observations = []
    for code, values in {
        "egfr": (65, 39 if name in {"declining", "review", "ckd"} else 65),
        "creatinine": (1.1, 1.7 if name == "declining" else 1.1),
        **({"uacr": (40, 80)} if name == "albuminuria" else {}),
        "alt": (28, 86 if name in {"liver", "liver_change"} else 28), "ast": (23, 26),
        "systolic": (124, 128), "diastolic": (80, 82), "potassium": (4.1, 4.3),
    }.items():
        if name == "missing" and code in {"egfr", "creatinine"}:
            continue
        for day, value in zip(("2026-01-01", "2026-05-01"), values):
            observations.append(dict(code=code, value=value, unit=UNITS[code],
                                     measured=day, quality="verified"))
    symptoms = [dict(symptom="headache", onset_day="2026-04-20")] if name == "unknown_start" else []
    if name in {"declining", "symptom", "urgent"}:
        symptoms.append(dict(symptom="respiratory distress" if name == "urgent" else "diarrhea",
                             onset_day="2026-04-20"))
    symptom = {"ambiguous": "dizziness", "postcourse": "cough", "hepatic": "jaundice"}.get(name)
    if symptom:
        symptoms.append(dict(symptom=symptom, onset_day="2026-04-20"))
    condition = {"stenosis": "severe aortic stenosis", "anuria": "anuria", "albuminuria": "ckd",
                 "liver": "hepatic impairment", "angioedema": "hereditary angioedema",
                 "cardiac": "acute congestive heart failure", "ckd": "chronic kidney disease"}.get(name)
    return Chart(synthetic=True, as_of="2026-10-01" if name == "stale" else "2026-05-02",
                 conditions=["type 2 diabetes"] + ([condition] if condition else []),
                 allergies=["metformin"] if name == "allergy" else [], medications=courses,
                 symptoms=symptoms, observations=observations)
