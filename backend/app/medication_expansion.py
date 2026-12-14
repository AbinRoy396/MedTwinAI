"""Selected US SPL summaries. Keys identify ingredients, never dose equivalents."""
from datetime import date

EFFECT_SECTIONS = {"spironolactone": "6", "furosemide": "Adverse Reactions"}
# Source product -> partner ingredient -> (section, review rationale).
RAS = dict.fromkeys(("lisinopril", "losartan"), ("7.1", "Concurrent use can increase hyperkalemia risk."))
LOOP = dict.fromkeys(("lisinopril", "losartan"), ("Precautions / Drug Interactions",
    "Concurrent use can cause marked hypotension and worsening kidney function."))
SGLT2 = {
    "furosemide": ("5.2", "Loop diuretic exposure can increase volume depletion risk."),
    "glimepiride": ("5", "An insulin secretagogue can increase hypoglycemia risk."),
}
PAIRS = {
    "amlodipine": {"simvastatin": ("7.2", "Amlodipine increases simvastatin exposure.")},
    "atorvastatin": {"clarithromycin": ("2.5", "Clarithromycin requires review of atorvastatin exposure limits.")},
    "spironolactone": {**RAS, "eplerenone": ("4", "Concurrent eplerenone is contraindicated.")},
    "empagliflozin": SGLT2, "dapagliflozin": SGLT2,
    "furosemide": LOOP,
    "glimepiride": {"fluconazole": ("7", "Fluconazole can increase hypoglycemia risk.")},
}
PARTNER_ONLY = {"topiramate", "aliskiren", "simvastatin", "clarithromycin", "eplerenone", "fluconazole"}
CONDITIONS = {
    "atorvastatin": ("acute liver failure", "decompensated cirrhosis"),
    "spironolactone": ("hyperkalemia", "addison's disease"),
    "furosemide": ("anuria",),
}
MONITOR = {
    "amlodipine": ("5.1", ("systolic", "diastolic")),
    "atorvastatin": ("5.3", ("alt", "ast", "bilirubin")),
    "spironolactone": ("5.1–5.2", ("potassium", "egfr", "creatinine")),
    "empagliflozin": ("5.2", ("egfr", "systolic", "diastolic")),
    "dapagliflozin": ("5.2", ("egfr", "systolic", "diastolic")),
    "furosemide": ("Precautions", ("potassium", "sodium", "creatinine")),
    "glimepiride": ("5.1", ("glucose",)),
}


def expanded(reference, scope):
    items = {}

    def add(key, name, brand, set_id, version, published, strengths, form, indication,
            contraindications, effects, warnings, renal, hepatic, monitoring):
        items[key] = reference(
            drug_id=set_id, generic_name=name, brand_name=brand, product=f"{brand or name} ({name}) {form}",
            active_ingredients=(name,), strength=tuple(f"{s} mg" for s in strengths),
            formulation=form, route="oral", jurisdiction="US", version=version, published=published,
            retrieved=date(2026, 12, 14), source=f"https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid={set_id}",
            indication=indication, contraindications=contraindications, serious_warnings=(warnings,),
            selected_adverse_effects_section_6_1=effects, renal_precautions=renal, hepatic_precautions=hepatic,
            monitoring=monitoring, scope=scope,
            interaction_references=tuple(f"{other} ({section}) — {reason}"
                                         for other, (section, reason) in PAIRS[key].items()),
            dose_reference="See Dosage and Administration in the linked US label. Verify product and indication.",
            limitations=f"Selected US labeling only. Adverse effects from {EFFECT_SECTIONS.get(key, '6.1')}.")
    film = "film-coated tablet"
    add("amlodipine", "amlodipine besylate", "Norvasc", "abd6a2ca-40c2-485c-bc53-db1c652505ed",
        29, "2025-06-09", (2.5, 5, 10), "tablet", "Hypertension and coronary artery disease",
        ("Amlodipine sensitivity",), ("edema", "dizziness"), "Symptomatic hypotension, especially with severe aortic stenosis (5.1).",
        "Renal impairment has limited pharmacokinetic impact (12.3).", "Review severe hepatic impairment (5.3).",
        "Review blood pressure and hypotension symptoms (5.1).")
    add("atorvastatin", "atorvastatin calcium", "Lipitor", "a60cc18b-0631-4cf0-b021-9f52224ece65",
        8, "2026-07-15", (10, 20, 40, 80), film, "Hyperlipidemia and cardiovascular prevention",
        ("Acute liver failure", "decompensated cirrhosis", "product hypersensitivity"),
        ("diarrhea", "arthralgia"), "Myopathy and rhabdomyolysis (5.1).",
        "Renal impairment increases myopathy risk (5.1).", "Hepatic dysfunction requires assessment (5.3).",
        "Review liver testing before initiation and when clinically indicated (5.3).")
    add("spironolactone", "spironolactone", "Aldactone", "0fed2822-3a03-4b64-9857-c682fcd462bc",
        26, "2026-11-23", (25, 50, 100), film, "Heart failure, hypertension and edema",
        ("Hyperkalemia", "Addison's disease", "concurrent eplerenone"), ("gynecomastia", "dizziness"),
        "Hyperkalemia (5.1).", "Renal impairment increases hyperkalemia risk (5.1).",
        "Review fluid and electrolyte shifts in cirrhosis (8.7).",
        "Review potassium within a week of initiation or titration and regularly thereafter, plus kidney function (5.1–5.2).")
    for key, brand, uid, version, published, strengths, allergy, hepatic in (
        ("empagliflozin", "Jardiance", "faf3dd6a-9cd0-39c2-0d2e-232cb3f67565", 32, "2026-11-13",
         (10, 25), "Product hypersensitivity", "Review exposure with hepatic impairment (12.3)."),
        ("dapagliflozin", "Farxiga", "72ad22ae-efe6-4cd6-a302-98aaee423d69", 49, "2026-09-11",
         (5, 10), "Serious product hypersensitivity", "Individual benefit-risk review in severe hepatic impairment (8.7)."),
    ):
        add(key, key, brand, uid, version, published, strengths, film,
            "SGLT2 inhibitor for selected type 2 diabetes, heart failure and chronic kidney disease indications",
            (allergy,), ("urinary tract infection",), "Ketoacidosis and volume depletion (5.1–5.2).",
            "Review renal function and indication-specific restrictions (2, 5.2).", hepatic,
            "Assess renal function and volume status, including hypotension symptoms (5.2).")
    add("furosemide", "furosemide", "Lasix", "2c9b4d8f-0770-482d-a9e6-9c616a440b1a",
        7, "2025-10-02", (20, 40, 80), "tablet", "Edema and hypertension",
        ("Anuria", "furosemide hypersensitivity"), ("dizziness",), "Fluid and electrolyte loss (boxed warning).",
        "Review azotemia and oliguria (Warnings).", "Review fluid changes in hepatic cirrhosis (Warnings).",
        "Review electrolytes and creatinine (Precautions / Laboratory Tests).")
    add("glimepiride", "glimepiride", None, "657f1b51-2f82-44f6-a23d-97f4b34b3c45",
        22, "2026-11-09", (1, 2, 4), "tablet", "Type 2 diabetes",
        ("Glimepiride hypersensitivity", "sulfonamide derivative hypersensitivity"),
        ("hypoglycemia", "headache", "nausea", "dizziness"), "Severe hypoglycemia (5.1).",
        "Renal impairment increases hypoglycemia risk (5.1).", "Hepatic impairment can predispose to hypoglycemia (5.1).",
        "Review glucose and hypoglycemia symptoms (5.1).")
    return items
