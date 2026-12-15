"""Read-only research reference contracts. No patient records or treatment orders."""

from datetime import date
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field

router = APIRouter(prefix="/medications", tags=["medication references"])


from .medication_expansion import expanded


class ReviewScope(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    version: Literal["1.0"] = "1.0"
    population: Literal["synthetic only"] = "synthetic only"
    clinician_review_required: Literal[True] = True
    clinically_validated: Literal[False] = False
    prescribing_enabled: Literal[False] = False
    limitations: tuple[str, ...] = (
        "Research use only. No diagnosis, medication selection or dose changes.",
        "Incomplete evidence cannot establish safety.",
        "Symptoms and laboratory trends do not establish medication causality.",
        "Status classifications do not predict future events.",
    )


@router.get("/scope")
def review_scope() -> ReviewScope:
    """Describe the research reference workflow only."""
    return ReviewScope()


class LabelSummary(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    drug_id: UUID = Field(description="DailyMed SPL set ID, not an ingredient identifier")
    product: str
    jurisdiction: Literal["US"]
    version: int = Field(gt=0)
    published: date
    retrieved: date
    source: str


class LabelReference(LabelSummary):
    generic_name: str
    brand_name: str | None = None
    active_ingredients: tuple[str, ...]
    strength: tuple[str, ...]
    formulation: str
    route: str
    contraindications: tuple[str, ...]
    serious_warnings: tuple[str, ...]
    hepatic_precautions: str
    interaction_references: tuple[str, ...]
    dose_reference: str
    source_name: Literal["DailyMed"] = "DailyMed"
    review_status: Literal["pending independent review"] = "pending independent review"
    reviewed_at: None = None
    indication: str
    renal_section_2_4: str | None = None
    renal_precautions: str
    monitoring: str
    selected_adverse_effects_section_6_1: tuple[str, ...]
    limitations: str
    scope: ReviewScope


_SET_ID = UUID("ed6e6f87-ddd7-4c9d-a263-47154d3a9478")
_LABEL = LabelReference(
    generic_name="metformin hydrochloride",
    active_ingredients=("metformin hydrochloride",),
    strength=("500 mg", "850 mg", "1000 mg"),
    formulation="immediate-release tablet",
    route="oral",
    contraindications=("eGFR below 30 mL/min/1.73 m²", "metformin hypersensitivity",
                       "acute or chronic metabolic acidosis including diabetic ketoacidosis"),
    serious_warnings=("Lactic acidosis (boxed warning and section 5.1)",),
    hepatic_precautions="Section 8.7 advises against use with hepatic impairment.",
    interaction_references=("Section 7 lists topiramate among carbonic anhydrase inhibitors "
                            "that can increase lactic acidosis risk with metformin.",),
    dose_reference="See section 2.1 for adult immediate-release dosing, 2.4 for renal "
                   "restrictions and 2.5 for contrast procedures. Verify formulation first.",
    drug_id=_SET_ID,
    product="Metformin hydrochloride tablets, film coated",
    jurisdiction="US",
    version=103,
    published=date(2026, 12, 3),
    retrieved=date(2026, 12, 14),
    source=f"https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid={_SET_ID}",
    indication="Type 2 diabetes mellitus",
    renal_precautions="Review eGFR before and during treatment under sections 2.4 and 5.1.",
    monitoring="Review renal function, contrast exposure and vitamin B12 monitoring (5.1, 5.2).",
    renal_section_2_4=(
        "The label calls for renal assessment before initiation. For ongoing treatment, "
        "a fall in eGFR below 45 mL/min/1.73 m² warrants benefit-risk review. "
        "An eGFR below 30 mL/min/1.73 m² is a contraindication."
    ),
    selected_adverse_effects_section_6_1=("diarrhea", "nausea", "flatulence"),
    limitations=(
        "Partial US label summary pending independent review. Verify product, formulation, "
        "current label version and local applicability. No interaction or dosing assessment."
    ),
    scope=ReviewScope(),
)


UNAVAILABLE = "Medication evidence unavailable or insufficient for automated safety assessment."


def _ras_label(name, brand, set_id, version, published, **details):
    return LabelReference(
        drug_id=UUID(set_id), product=f"{brand} ({name}) tablets", generic_name=name,
        brand_name=brand, active_ingredients=(name,), route="oral", jurisdiction="US",
        version=version, published=published, retrieved=date(2026, 12, 14),
        source=f"https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid={set_id}",
        serious_warnings=("Fetal toxicity (boxed warning)", "Hyperkalemia"),
        monitoring="Review blood pressure, kidney function and potassium (5 and 7.4).",
        renal_precautions="Renal function can deteriorate in susceptible patients (5.3).",
        interaction_references=("Dual renin-angiotensin system blockade can increase hypotension, "
                                "hyperkalemia and kidney injury risk (7.4).",),
        limitations="Selected US label information only. Verify indication and exact product.",
        scope=ReviewScope(), **details,
    )


CATALOG = {
    "metformin": _LABEL,
    "lisinopril": _ras_label(
        "lisinopril", "Zestril", "838c2d78-d2d8-4981-9ec9-e50ef9e1a5d8", 2, date(2025, 5, 5),
        formulation="tablet", strength=("2.5 mg", "5 mg", "10 mg", "20 mg", "30 mg", "40 mg"),
        indication="Hypertension, heart failure and selected acute myocardial infarction settings (1).",
        contraindications=("Prior ACE inhibitor angioedema", "Hereditary or idiopathic angioedema",
                           "Aliskiren with diabetes", "Concomitant neprilysin inhibition"),
        hepatic_precautions="Jaundice or marked enzyme elevations warrant assessment (5.6).",
        selected_adverse_effects_section_6_1=("cough", "dizziness", "headache"),
        dose_reference="See 2.1 for hypertension, 2.2 for heart failure and 2.4 for renal impairment.",
    ),
    "losartan": _ras_label(
        "losartan potassium", "Cozaar", "9949448f-c3b9-44ee-94ed-c1aca8c90f39", 9, date(2026, 1, 21),
        formulation="film-coated tablet", strength=("25 mg", "50 mg", "100 mg"),
        indication="Hypertension and selected patients with diabetic nephropathy (1.1 and 1.3).",
        contraindications=("Component hypersensitivity", "Aliskiren with diabetes"),
        hepatic_precautions="Hepatic impairment requires label review. Severe impairment was not studied (8.8).",
        selected_adverse_effects_section_6_1=("dizziness", "nasal congestion", "back pain"),
        dose_reference="See 2.1 for hypertension, 2.3 for diabetic nephropathy and 2.4 for hepatic impairment.",
    ),
}


CATALOG.update(expanded(LabelReference, ReviewScope()))


def identify(name: str) -> str | None:
    term = " ".join(name.casefold().split())
    for key, item in CATALOG.items():
        if term and term in {key, item.generic_name, (item.brand_name or "").casefold(), item.product.casefold()}:
            return key
    return None


@router.get("/search", response_model=list[LabelSummary])
def search_references(q: str = Query(min_length=1, max_length=100)) -> list[LabelSummary]:
    """Exact normalized aliases only. Empty results indicate unsupported coverage."""
    name = " ".join(q.casefold().split())
    if not name:
        raise HTTPException(422, "Provide a medication name.")
    key = identify(name)
    return [CATALOG[key]] if key else []


@router.get("/{drug_id}/references")
def label_reference(drug_id: UUID) -> LabelReference:
    """Look up a curated US label by SPL set ID without sending data externally."""
    for item in CATALOG.values():
        if item.drug_id == drug_id:
            return item
    raise HTTPException(404, UNAVAILABLE)
