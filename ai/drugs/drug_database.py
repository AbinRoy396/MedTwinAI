"""
MedTwinAI Drug Database
Comprehensive drug information including interactions, contraindications, side effects, and dosing.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set
from enum import Enum
import json
from pathlib import Path


DRUG_CATALOG_VERSION = "1.2.0"

DISABLED_CONTRAINDICATION_NOTICES = {
    "atorvastatin": (
        "Automated atorvastatin screening for active liver disease, pregnancy, and breastfeeding is unavailable. "
        "The legacy rules are disabled pending product-specific review."
    ),
    "warfarin": (
        "Automated warfarin pregnancy screening is unavailable. The legacy rule is disabled "
        "because it did not account for the label's high-risk mechanical heart valve exception."
    ),
}

# DailyMed AUGMENTIN prescribing information, active ingredients.
AUGMENTIN_LABEL = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=04a31a42-d79e-bbb4-e063-6394a90a63ee"
AUGMENTIN_INGREDIENTS = ("amoxicillin", "clavulanate potassium")
COMBINATION_PRODUCTS = {
    "augmentin": (AUGMENTIN_INGREDIENTS, AUGMENTIN_LABEL),
    "amoxicillin and clavulanate potassium": (AUGMENTIN_INGREDIENTS, AUGMENTIN_LABEL),
    "amoxicillin/clavulanate potassium": (AUGMENTIN_INGREDIENTS, AUGMENTIN_LABEL),
}


class InteractionSeverity(Enum):
    CONTRAINDICATED = "contraindicated"
    MAJOR = "major"
    MODERATE = "moderate"
    MINOR = "minor"
    UNKNOWN = "unknown"


class ContraindicationType(Enum):
    ABSOLUTE = "absolute"
    RELATIVE = "relative"
    PRECAUTION = "precaution"


@dataclass
class DrugInteraction:
    drug_a: str
    drug_b: str
    severity: InteractionSeverity
    mechanism: str
    clinical_effect: str
    management: str
    evidence_level: str = "C"  # A, B, C, D


@dataclass
class DrugContraindication:
    drug: str
    condition: str
    type: ContraindicationType
    reason: str
    severity: str = "high"


@dataclass
class AdverseDrugReaction:
    drug: str
    reaction: str
    frequency: str  # very_common, common, uncommon, rare, very_rare
    severity: str  # mild, moderate, severe, life_threatening
    system_organ_class: str
    onset_time: Optional[str] = None


@dataclass
class DrugDosing:
    drug: str
    indication: str
    adult_dose: str
    pediatric_dose: Optional[str] = None
    renal_adjustment: Optional[str] = None
    hepatic_adjustment: Optional[str] = None
    elderly_adjustment: Optional[str] = None
    max_daily_dose: Optional[str] = None
    route: str = "oral"
    frequency: str = "daily"


@dataclass
class Drug:
    name: str
    generic_name: str
    brand_names: List[str]
    drug_class: str
    mechanism_of_action: str
    indications: List[str]
    contraindications: List[DrugContraindication] = field(default_factory=list)
    interactions: List[DrugInteraction] = field(default_factory=list)
    adverse_reactions: List[AdverseDrugReaction] = field(default_factory=list)
    dosing: List[DrugDosing] = field(default_factory=list)
    pregnancy_category: str = "C"
    breastfeeding_safety: str = "unknown"
    controlled_substance: bool = False
    half_life: Optional[str] = None
    metabolism: Optional[str] = None
    excretion: Optional[str] = None


# Core drug database - essential medications
DRUG_DATABASE: Dict[str, Drug] = {
    "metformin": Drug(
        name="Metformin",
        generic_name="metformin hydrochloride",
        brand_names=["Glucophage", "Glucophage XR", "Fortamet", "Riomet"],
        drug_class="Biguanide antidiabetic",
        mechanism_of_action="Decreases hepatic glucose production, decreases intestinal absorption of glucose, improves insulin sensitivity",
        indications=["Type 2 diabetes mellitus", "PCOS (off-label)"],
        contraindications=[
            DrugContraindication("metformin", "severe renal impairment (eGFR <30)", ContraindicationType.ABSOLUTE, "Risk of lactic acidosis"),
            DrugContraindication("metformin", "acute or chronic metabolic acidosis", ContraindicationType.ABSOLUTE, "Including diabetic ketoacidosis"),
            DrugContraindication("metformin", "hypersensitivity to metformin", ContraindicationType.ABSOLUTE, "Hypersensitivity reactions"),
        ],
        adverse_reactions=[
            AdverseDrugReaction("metformin", "diarrhea", "very_common", "mild", "Gastrointestinal disorders", "Days to weeks"),
            AdverseDrugReaction("metformin", "nausea", "very_common", "mild", "Gastrointestinal disorders", "Days to weeks"),
            AdverseDrugReaction("metformin", "abdominal discomfort", "common", "mild", "Gastrointestinal disorders", "Days to weeks"),
            AdverseDrugReaction("metformin", "vitamin B12 deficiency", "common", "moderate", "Metabolism and nutrition disorders", "Months to years"),
            AdverseDrugReaction("metformin", "lactic acidosis", "very_rare", "life_threatening", "Metabolism and nutrition disorders", "Acute"),
            AdverseDrugReaction("metformin", "hypoglycemia", "uncommon", "moderate", "Metabolism and nutrition disorders", "With other antidiabetics"),
        ],
        dosing=[
            DrugDosing("metformin", "Type 2 diabetes", "500mg twice daily or 850mg once daily", 
                      renal_adjustment="eGFR 45-59: max 1000mg twice daily; eGFR 30-44: max 500mg twice daily; eGFR <30: contraindicated",
                      hepatic_adjustment="Use with caution in hepatic impairment",
                      elderly_adjustment="Start with lower dose, monitor renal function",
                      max_daily_dose="2550mg"),
        ],
        pregnancy_category="B",
        breastfeeding_safety="compatible",
        half_life="4-8 hours",
        metabolism="Not metabolized (excreted unchanged)",
        excretion="Renal (90% unchanged)",
    ),

    "lisinopril": Drug(
        name="Lisinopril",
        generic_name="lisinopril",
        brand_names=["Prinivil", "Zestril", "Qbrelis"],
        drug_class="ACE inhibitor",
        mechanism_of_action="Inhibits angiotensin-converting enzyme, reducing angiotensin II formation and aldosterone secretion",
        indications=["Hypertension", "Heart failure", "Post-MI", "Diabetic nephropathy"],
        contraindications=[
            DrugContraindication("lisinopril", "angioedema (hereditary/idiopathic or ACE inhibitor-related)", ContraindicationType.ABSOLUTE, "Risk of recurrent angioedema"),
            DrugContraindication("lisinopril", "pregnancy", ContraindicationType.ABSOLUTE, "Fetal toxicity (Category D)"),
            DrugContraindication("lisinopril", "bilateral renal artery stenosis", ContraindicationType.ABSOLUTE, "Risk of renal failure"),
        ],
        adverse_reactions=[
            AdverseDrugReaction("lisinopril", "dry cough", "common", "moderate", "Respiratory disorders", "Weeks to months"),
            AdverseDrugReaction("lisinopril", "hyperkalemia", "common", "moderate", "Metabolism and nutrition disorders", "Days to weeks"),
            AdverseDrugReaction("lisinopril", "hypotension", "common", "moderate", "Vascular disorders", "First dose effect"),
            AdverseDrugReaction("lisinopril", "renal impairment", "common", "moderate", "Renal and urinary disorders", "Days to weeks"),
            AdverseDrugReaction("lisinopril", "angioedema", "rare", "life_threatening", "Skin and subcutaneous tissue disorders", "Hours to days"),
            AdverseDrugReaction("lisinopril", "taste disturbance", "uncommon", "mild", "Nervous system disorders", "Weeks"),
        ],
        dosing=[
            DrugDosing("lisinopril", "Hypertension", "10mg once daily",
                      renal_adjustment="CrCl 10-30: 5mg daily; CrCl <10: 2.5mg daily; Dialysis: 2.5mg daily",
                      hepatic_adjustment="No adjustment needed",
                      elderly_adjustment="Start at 5mg daily",
                      max_daily_dose="40mg"),
            DrugDosing("lisinopril", "Heart failure", "5mg once daily",
                      renal_adjustment="CrCl 10-30: 2.5mg daily; CrCl <10: avoid",
                      max_daily_dose="40mg"),
        ],
        pregnancy_category="D",
        breastfeeding_safety="caution",
        half_life="12 hours",
        metabolism="Minimal hepatic metabolism",
        excretion="Renal (100% unchanged)",
    ),

    "atorvastatin": Drug(
        name="Atorvastatin",
        generic_name="atorvastatin calcium",
        brand_names=["Lipitor", "Atorvaliq"],
        drug_class="HMG-CoA reductase inhibitor (statin)",
        mechanism_of_action="Inhibits HMG-CoA reductase, reducing cholesterol synthesis and upregulating LDL receptors",
        indications=["Hyperlipidemia", "Cardiovascular risk reduction", "Familial hypercholesterolemia"],
        adverse_reactions=[
            AdverseDrugReaction("atorvastatin", "myalgia", "common", "moderate", "Musculoskeletal disorders", "Weeks to months"),
            AdverseDrugReaction("atorvastatin", "elevated liver enzymes", "common", "moderate", "Hepatobiliary disorders", "Weeks to months"),
            AdverseDrugReaction("atorvastatin", "diabetes mellitus (new onset)", "uncommon", "moderate", "Metabolism and nutrition disorders", "Months to years"),
            AdverseDrugReaction("atorvastatin", "rhabdomyolysis", "very_rare", "life_threatening", "Musculoskeletal disorders", "Acute to subacute"),
            AdverseDrugReaction("atorvastatin", "cognitive impairment", "rare", "mild", "Nervous system disorders", "Variable"),
        ],
        dosing=[
            DrugDosing("atorvastatin", "Hyperlipidemia", "10-20mg once daily",
                      renal_adjustment="No adjustment needed",
                      hepatic_adjustment="Child-Pugh A: no adjustment; B/C: avoid or use with caution",
                      elderly_adjustment="No adjustment needed",
                      max_daily_dose="80mg"),
        ],
        pregnancy_category="Unavailable pending product-specific review",
        breastfeeding_safety="Unavailable pending product-specific review",
        half_life="14 hours",
        metabolism="CYP3A4",
        excretion="Biliary (80%), renal (2%)",
    ),

    "warfarin": Drug(
        name="Warfarin",
        generic_name="warfarin sodium",
        brand_names=["Coumadin", "Jantoven"],
        drug_class="Vitamin K antagonist anticoagulant",
        mechanism_of_action="Inhibits vitamin K epoxide reductase, reducing synthesis of clotting factors II, VII, IX, X",
        indications=["Atrial fibrillation", "Venous thromboembolism", "Mechanical heart valves", "Post-MI"],
        contraindications=[
            DrugContraindication("warfarin", "active major bleeding", ContraindicationType.ABSOLUTE, "Risk of fatal hemorrhage"),
            DrugContraindication("warfarin", "uncontrolled hypertension", ContraindicationType.RELATIVE, "Increased bleeding risk"),
            DrugContraindication("warfarin", "recent CNS surgery/trauma", ContraindicationType.ABSOLUTE, "Intracranial hemorrhage risk"),
        ],
        adverse_reactions=[
            AdverseDrugReaction("warfarin", "bleeding (major)", "common", "life_threatening", "Vascular disorders", "Any time"),
            AdverseDrugReaction("warfarin", "bruising", "very_common", "mild", "Skin and subcutaneous tissue disorders", "Ongoing"),
            AdverseDrugReaction("warfarin", "skin necrosis", "rare", "severe", "Skin and subcutaneous tissue disorders", "Days 2-5"),
            AdverseDrugReaction("warfarin", "purple toe syndrome", "rare", "moderate", "Vascular disorders", "Weeks to months"),
            AdverseDrugReaction("warfarin", "hepatotoxicity", "rare", "moderate", "Hepatobiliary disorders", "Variable"),
        ],
        dosing=[
            DrugDosing("warfarin", "Anticoagulation", "INR-guided dosing (typically 2-5mg daily)",
                      renal_adjustment="No adjustment needed, but monitor INR closely in renal impairment",
                      hepatic_adjustment="Significant dose reduction needed, monitor INR closely",
                      elderly_adjustment="Lower initial doses (2-3mg), frequent INR monitoring",
                      max_daily_dose="Variable (INR-guided)"),
        ],
        pregnancy_category="Unavailable pending product-specific review",
        breastfeeding_safety="compatible (low transfer)",
        half_life="36-42 hours",
        metabolism="CYP2C9, CYP3A4, CYP1A2",
        excretion="Renal (metabolites)",
    ),

    "insulin_glargine": Drug(
        name="Insulin Glargine",
        generic_name="insulin glargine",
        brand_names=["Lantus", "Basaglar", "Toujeo", "Semglee"],
        drug_class="Long-acting insulin analog",
        mechanism_of_action="Forms microprecipitates at injection site, providing slow, steady absorption over 24 hours",
        indications=["Type 1 diabetes", "Type 2 diabetes"],
        contraindications=[
            DrugContraindication("insulin_glargine", "hypoglycemia", ContraindicationType.ABSOLUTE, "Risk of severe hypoglycemia"),
            DrugContraindication("insulin_glargine", "hypersensitivity to insulin glargine", ContraindicationType.ABSOLUTE, "Allergic reactions"),
        ],
        adverse_reactions=[
            AdverseDrugReaction("insulin_glargine", "hypoglycemia", "very_common", "severe", "Metabolism and nutrition disorders", "Any time"),
            AdverseDrugReaction("insulin_glargine", "injection site reaction", "common", "mild", "General disorders", "Hours to days"),
            AdverseDrugReaction("insulin_glargine", "weight gain", "common", "moderate", "Metabolism and nutrition disorders", "Months"),
            AdverseDrugReaction("insulin_glargine", "lipodystrophy", "uncommon", "mild", "Skin and subcutaneous tissue disorders", "Months to years"),
            AdverseDrugReaction("insulin_glargine", "allergic reaction", "rare", "severe", "Immune system disorders", "Acute"),
        ],
        dosing=[
            DrugDosing("insulin_glargine", "Type 1 diabetes", "Individualized, typically 0.2-0.4 units/kg daily",
                      renal_adjustment="Reduce dose in renal impairment (increased hypoglycemia risk)",
                      hepatic_adjustment="Reduce dose in hepatic impairment",
                      elderly_adjustment="Conservative dosing, frequent monitoring",
                      max_daily_dose="Individualized"),
            DrugDosing("insulin_glargine", "Type 2 diabetes", "10 units once daily or 0.1-0.2 units/kg",
                      renal_adjustment="Reduce dose in renal impairment",
                      max_daily_dose="Individualized"),
        ],
        pregnancy_category="B",
        breastfeeding_safety="compatible",
        half_life="12-24 hours (duration of action)",
        metabolism="Proteolytic degradation",
        excretion="Renal and hepatic",
    ),

    "metoprolol": Drug(
        name="Metoprolol",
        generic_name="metoprolol tartrate/succinate",
        brand_names=["Lopressor", "Toprol-XL", "Kapspargo"],
        drug_class="Beta-1 selective blocker",
        mechanism_of_action="Selectively blocks beta-1 adrenergic receptors, reducing heart rate, contractility, and renin release",
        indications=["Hypertension", "Angina", "Heart failure", "Post-MI", "Arrhythmias"],
        contraindications=[
            DrugContraindication("metoprolol", "severe bradycardia (<50 bpm)", ContraindicationType.ABSOLUTE, "Risk of asystole"),
            DrugContraindication("metoprolol", "heart block (2nd/3rd degree)", ContraindicationType.ABSOLUTE, "Risk of complete heart block"),
            DrugContraindication("metoprolol", "cardiogenic shock", ContraindicationType.ABSOLUTE, "Risk of hemodynamic collapse"),
            DrugContraindication("metoprolol", "decompensated heart failure", ContraindicationType.RELATIVE, "May worsen acutely"),
        ],
        adverse_reactions=[
            AdverseDrugReaction("metoprolol", "bradycardia", "common", "moderate", "Cardiac disorders", "Hours to days"),
            AdverseDrugReaction("metoprolol", "fatigue", "common", "mild", "General disorders", "Days to weeks"),
            AdverseDrugReaction("metoprolol", "dizziness", "common", "mild", "Nervous system disorders", "First dose"),
            AdverseDrugReaction("metoprolol", "depression", "uncommon", "moderate", "Psychiatric disorders", "Weeks to months"),
            AdverseDrugReaction("metoprolol", "erectile dysfunction", "uncommon", "moderate", "Reproductive system disorders", "Months"),
            AdverseDrugReaction("metoprolol", "bronchospasm", "rare", "severe", "Respiratory disorders", "In susceptible individuals"),
        ],
        dosing=[
            DrugDosing("metoprolol", "Hypertension", "50-100mg once daily (XL) or 50mg twice daily (tartrate)",
                      renal_adjustment="No adjustment needed",
                      hepatic_adjustment="Reduce dose in hepatic impairment",
                      elderly_adjustment="Start at 25mg daily (XL)",
                      max_daily_dose="400mg (tartrate) / 200mg (XL)"),
            DrugDosing("metoprolol", "Heart failure", "12.5-25mg once daily (XL), titrate up",
                      renal_adjustment="No adjustment needed",
                      max_daily_dose="200mg (XL)"),
        ],
        pregnancy_category="C",
        breastfeeding_safety="caution",
        half_life="3-7 hours (tartrate) / 20 hours (XL)",
        metabolism="CYP2D6",
        excretion="Renal (5-10% unchanged)",
    ),

    "furosemide": Drug(
        name="Furosemide",
        generic_name="furosemide",
        brand_names=["Lasix", "Furosemide"],
        drug_class="Loop diuretic",
        mechanism_of_action="Inhibits Na-K-2Cl cotransporter in thick ascending loop of Henle, causing potent diuresis",
        indications=["Edema (heart failure, liver, renal)", "Hypertension", "Hypercalcemia"],
        contraindications=[
            DrugContraindication("furosemide", "anuria", ContraindicationType.ABSOLUTE, "No urine output - drug ineffective"),
            DrugContraindication("furosemide", "severe electrolyte depletion", ContraindicationType.ABSOLUTE, "Risk of life-threatening arrhythmias"),
            DrugContraindication("furosemide", "sulfonamide allergy", ContraindicationType.RELATIVE, "Cross-reactivity possible"),
        ],
        adverse_reactions=[
            AdverseDrugReaction("furosemide", "hypokalemia", "very_common", "moderate", "Metabolism and nutrition disorders", "Days"),
            AdverseDrugReaction("furosemide", "hyponatremia", "common", "moderate", "Metabolism and nutrition disorders", "Days"),
            AdverseDrugReaction("furosemide", "dehydration", "common", "moderate", "General disorders", "Hours to days"),
            AdverseDrugReaction("furosemide", "ototoxicity", "uncommon", "severe", "Ear and labyrinth disorders", "With rapid IV/high doses"),
            AdverseDrugReaction("furosemide", "hyperuricemia/gout", "common", "moderate", "Metabolism and nutrition disorders", "Weeks"),
            AdverseDrugReaction("furosemide", "hypotension", "common", "moderate", "Vascular disorders", "Hours"),
        ],
        dosing=[
            DrugDosing("furosemide", "Edema", "20-80mg once or twice daily",
                      renal_adjustment="Higher doses needed in renal impairment; max 600mg/day",
                      hepatic_adjustment="Use with caution, monitor electrolytes",
                      elderly_adjustment="Start at 20mg daily",
                      max_daily_dose="600mg"),
            DrugDosing("furosemide", "Hypertension", "40mg twice daily",
                      max_daily_dose="80mg"),
        ],
        pregnancy_category="C",
        breastfeeding_safety="caution (may reduce milk supply)",
        half_life="1.5-2 hours",
        metabolism="Minimal hepatic",
        excretion="Renal (60-90% unchanged)",
    ),

    "omeprazole": Drug(
        name="Omeprazole",
        generic_name="omeprazole",
        brand_names=["Prilosec", "Losec", "Zegerid"],
        drug_class="Proton pump inhibitor",
        mechanism_of_action="Irreversibly inhibits H+/K+ ATPase pump in parietal cells, suppressing gastric acid secretion",
        indications=["GERD", "Peptic ulcer disease", "H. pylori eradication", "Zollinger-Ellison syndrome", "NSAID ulcer prophylaxis"],
        contraindications=[
            DrugContraindication("omeprazole", "hypersensitivity to PPIs", ContraindicationType.ABSOLUTE, "Allergic reactions"),
            DrugContraindication("omeprazole", "concomitant use with rilpivirine", ContraindicationType.ABSOLUTE, "Significantly reduces rilpivirine levels"),
        ],
        adverse_reactions=[
            AdverseDrugReaction("omeprazole", "headache", "common", "mild", "Nervous system disorders", "Days"),
            AdverseDrugReaction("omeprazole", "diarrhea", "common", "mild", "Gastrointestinal disorders", "Days"),
            AdverseDrugReaction("omeprazole", "nausea", "common", "mild", "Gastrointestinal disorders", "Days"),
            AdverseDrugReaction("omeprazole", "vitamin B12 deficiency", "uncommon", "moderate", "Metabolism and nutrition disorders", "Long-term (>3 years)"),
            AdverseDrugReaction("omeprazole", "hypomagnesemia", "rare", "moderate", "Metabolism and nutrition disorders", "Long-term"),
            AdverseDrugReaction("omeprazole", "C. difficile infection", "rare", "severe", "Infections", "During/after treatment"),
            AdverseDrugReaction("omeprazole", "bone fracture", "rare", "moderate", "Musculoskeletal disorders", "Long-term high dose"),
        ],
        dosing=[
            DrugDosing("omeprazole", "GERD", "20mg once daily before breakfast",
                      renal_adjustment="No adjustment needed",
                      hepatic_adjustment="Child-Pugh A/B: 20mg daily; C: avoid or use with caution",
                      elderly_adjustment="No adjustment needed",
                      max_daily_dose="40mg"),
            DrugDosing("omeprazole", "H. pylori eradication", "20mg twice daily with antibiotics",
                      max_daily_dose="40mg"),
        ],
        pregnancy_category="C",
        breastfeeding_safety="caution",
        half_life="0.5-1 hour (but effect lasts 24+ hours)",
        metabolism="CYP2C19, CYP3A4",
        excretion="Renal (80% as metabolites)",
    ),

    "levothyroxine": Drug(
        name="Levothyroxine",
        generic_name="levothyroxine sodium",
        brand_names=["Synthroid", "Levoxyl", "Tirosint", "Unithroid"],
        drug_class="Thyroid hormone replacement",
        mechanism_of_action="Synthetic T4, converted to T3 in tissues, replaces deficient thyroid hormone",
        indications=["Hypothyroidism", "TSH suppression (thyroid cancer)", "Goiter"],
        contraindications=[
            DrugContraindication("levothyroxine", "untreated adrenal insufficiency", ContraindicationType.ABSOLUTE, "Risk of acute adrenal crisis"),
            DrugContraindication("levothyroxine", "thyrotoxicosis", ContraindicationType.ABSOLUTE, "Exacerbates condition"),
            DrugContraindication("levothyroxine", "acute MI", ContraindicationType.RELATIVE, "Increased oxygen demand"),
        ],
        adverse_reactions=[
            AdverseDrugReaction("levothyroxine", "tachycardia", "common", "moderate", "Cardiac disorders", "Overdose"),
            AdverseDrugReaction("levothyroxine", "palpitations", "common", "mild", "Cardiac disorders", "Overdose"),
            AdverseDrugReaction("levothyroxine", "weight loss", "common", "mild", "Metabolism and nutrition disorders", "Overdose"),
            AdverseDrugReaction("levothyroxine", "insomnia", "common", "mild", "Psychiatric disorders", "Overdose"),
            AdverseDrugReaction("levothyroxine", "bone loss (osteoporosis)", "uncommon", "moderate", "Musculoskeletal disorders", "Long-term over-replacement"),
            AdverseDrugReaction("levothyroxine", "atrial fibrillation", "rare", "severe", "Cardiac disorders", "Overdose in elderly"),
        ],
        dosing=[
            DrugDosing("levothyroxine", "Hypothyroidism", "1.6 mcg/kg daily (typical 75-125mcg)",
                      renal_adjustment="No adjustment needed",
                      hepatic_adjustment="May need lower dose in severe hepatic impairment",
                      elderly_adjustment="Start at 25-50mcg daily, titrate slowly",
                      max_daily_dose="Variable (TSH-guided)"),
        ],
        pregnancy_category="A",
        breastfeeding_safety="compatible",
        half_life="6-7 days",
        metabolism="Deiodination (peripheral)",
        excretion="Renal and fecal",
    ),

    "gabapentin": Drug(
        name="Gabapentin",
        generic_name="gabapentin",
        brand_names=["Neurontin", "Gralise", "Horizant"],
        drug_class="Anticonvulsant / Neuropathic pain agent",
        mechanism_of_action="Binds to alpha-2-delta subunit of voltage-gated calcium channels, reducing excitatory neurotransmitter release",
        indications=["Partial seizures", "Postherpetic neuralgia", "Diabetic neuropathy", "Restless leg syndrome (Horizant)"],
        contraindications=[
            DrugContraindication("gabapentin", "hypersensitivity to gabapentin", ContraindicationType.ABSOLUTE, "Allergic reactions"),
        ],
        adverse_reactions=[
            AdverseDrugReaction("gabapentin", "dizziness", "very_common", "moderate", "Nervous system disorders", "Days to weeks"),
            AdverseDrugReaction("gabapentin", "somnolence", "very_common", "moderate", "Nervous system disorders", "Days to weeks"),
            AdverseDrugReaction("gabapentin", "peripheral edema", "common", "moderate", "General disorders", "Weeks"),
            AdverseDrugReaction("gabapentin", "ataxia", "common", "moderate", "Nervous system disorders", "Dose-related"),
            AdverseDrugReaction("gabapentin", "suicidal ideation", "rare", "severe", "Psychiatric disorders", "Any time"),
            AdverseDrugReaction("gabapentin", "respiratory depression", "rare", "life_threatening", "Respiratory disorders", "With opioids/CNS depressants"),
        ],
        dosing=[
            DrugDosing("gabapentin", "Neuropathic pain", "300mg day 1, 300mg BID day 2, 300mg TID day 3, then titrate",
                      renal_adjustment="CrCl 30-59: 200-700mg/day in divided doses; CrCl 15-29: 200-300mg/day; CrCl <15: 100-300mg/day; HD: 200-300mg post-dialysis",
                      hepatic_adjustment="No adjustment needed",
                      elderly_adjustment="Start lower, titrate slowly",
                      max_daily_dose="3600mg"),
        ],
        pregnancy_category="C",
        breastfeeding_safety="caution",
        half_life="5-7 hours",
        metabolism="Not metabolized",
        excretion="Renal (100% unchanged)",
    ),

    "sertraline": Drug(
        name="Sertraline",
        generic_name="sertraline hydrochloride",
        brand_names=["Zoloft"],
        drug_class="Selective serotonin reuptake inhibitor (SSRI)",
        mechanism_of_action="Inhibits serotonin reuptake transporter, increasing synaptic serotonin",
        indications=["Major depressive disorder", "OCD", "Panic disorder", "PTSD", "Social anxiety disorder", "PMDD"],
        contraindications=[
            DrugContraindication("sertraline", "concomitant MAOI use", ContraindicationType.ABSOLUTE, "Risk of serotonin syndrome"),
            DrugContraindication("sertraline", "pimozide", ContraindicationType.ABSOLUTE, "QT prolongation risk"),
            DrugContraindication("sertraline", "hypersensitivity", ContraindicationType.ABSOLUTE, "Allergic reactions"),
        ],
        adverse_reactions=[
            AdverseDrugReaction("sertraline", "nausea", "very_common", "mild", "Gastrointestinal disorders", "First 1-2 weeks"),
            AdverseDrugReaction("sertraline", "diarrhea", "common", "mild", "Gastrointestinal disorders", "First weeks"),
            AdverseDrugReaction("sertraline", "insomnia", "common", "mild", "Psychiatric disorders", "Variable"),
            AdverseDrugReaction("sertraline", "sexual dysfunction", "very_common", "moderate", "Reproductive system disorders", "Ongoing"),
            AdverseDrugReaction("sertraline", "weight gain", "common", "moderate", "Metabolism and nutrition disorders", "Long-term"),
            AdverseDrugReaction("sertraline", "serotonin syndrome", "rare", "life_threatening", "Nervous system disorders", "With serotonergic drugs"),
            AdverseDrugReaction("sertraline", "suicidal thoughts (age <25)", "uncommon", "severe", "Psychiatric disorders", "Early treatment"),
        ],
        dosing=[
            DrugDosing("sertraline", "Depression/OCD", "50mg once daily",
                      renal_adjustment="No adjustment needed",
                      hepatic_adjustment="Mild: no adjustment; Moderate/severe: reduce dose by 50%",
                      elderly_adjustment="Start at 25mg daily",
                      max_daily_dose="200mg"),
        ],
        pregnancy_category="C",
        breastfeeding_safety="compatible (low transfer)",
        half_life="26 hours",
        metabolism="CYP2C19, CYP2B6, CYP3A4",
        excretion="Renal (40-45% as metabolites)",
    ),

    "amoxicillin": Drug(
        name="Amoxicillin",
        generic_name="amoxicillin",
        brand_names=["Amoxil", "Moxatag", "Larotid"],
        drug_class="Penicillin-class antibiotic (beta-lactam)",
        mechanism_of_action="Inhibits bacterial cell wall synthesis by binding to penicillin-binding proteins",
        indications=["Respiratory infections", "Otitis media", "Sinusitis", "Skin infections", "UTI", "H. pylori eradication"],
        contraindications=[
            DrugContraindication("amoxicillin", "penicillin allergy", ContraindicationType.ABSOLUTE, "Risk of anaphylaxis"),
            DrugContraindication("amoxicillin", "mononucleosis", ContraindicationType.RELATIVE, "High rash incidence"),
        ],
        adverse_reactions=[
            AdverseDrugReaction("amoxicillin", "diarrhea", "very_common", "mild", "Gastrointestinal disorders", "During treatment"),
            AdverseDrugReaction("amoxicillin", "rash", "common", "mild", "Skin and subcutaneous tissue disorders", "Days 5-10"),
            AdverseDrugReaction("amoxicillin", "nausea", "common", "mild", "Gastrointestinal disorders", "During treatment"),
            AdverseDrugReaction("amoxicillin", "C. difficile colitis", "uncommon", "severe", "Infections", "During/after treatment"),
            AdverseDrugReaction("amoxicillin", "anaphylaxis", "rare", "life_threatening", "Immune system disorders", "Minutes to hours"),
            AdverseDrugReaction("amoxicillin", "hepatotoxicity", "rare", "moderate", "Hepatobiliary disorders", "Variable"),
        ],
        dosing=[
            DrugDosing("amoxicillin", "Adult infections", "500mg every 8 hours or 875mg every 12 hours",
                      renal_adjustment="CrCl 10-30: 250-500mg every 12h; CrCl <10: 250-500mg every 24h; HD: 250-500mg every 24h + post-dialysis",
                      hepatic_adjustment="No adjustment needed",
                      elderly_adjustment="Adjust for renal function",
                      max_daily_dose="3000mg"),
        ],
        pregnancy_category="B",
        breastfeeding_safety="compatible",
        half_life="1-1.5 hours",
        metabolism="Minimal hepatic",
        excretion="Renal (60-70% unchanged)",
    ),

    "prednisone": Drug(
        name="Prednisone",
        generic_name="prednisone",
        brand_names=["Deltasone", "Rayos", "Prednisone Intensol"],
        drug_class="Corticosteroid (glucocorticoid)",
        mechanism_of_action="Binds glucocorticoid receptors, modulating gene transcription for anti-inflammatory and immunosuppressive effects",
        indications=["Inflammatory conditions", "Autoimmune disorders", "Allergic reactions", "Asthma exacerbation", "COPD exacerbation", "Organ transplant rejection prophylaxis"],
        contraindications=[
            DrugContraindication("prednisone", "systemic fungal infections", ContraindicationType.ABSOLUTE, "Risk of dissemination"),
            DrugContraindication("prednisone", "live vaccines", ContraindicationType.ABSOLUTE, "Impaired immune response"),
            DrugContraindication("prednisone", "hypersensitivity", ContraindicationType.ABSOLUTE, "Allergic reactions"),
        ],
        adverse_reactions=[
            AdverseDrugReaction("prednisone", "hyperglycemia", "very_common", "moderate", "Metabolism and nutrition disorders", "Days"),
            AdverseDrugReaction("prednisone", "fluid retention/edema", "common", "moderate", "General disorders", "Days to weeks"),
            AdverseDrugReaction("prednisone", "insomnia", "common", "mild", "Psychiatric disorders", "Days"),
            AdverseDrugReaction("prednisone", "mood changes", "common", "moderate", "Psychiatric disorders", "Variable"),
            AdverseDrugReaction("prednisone", "osteoporosis", "common", "moderate", "Musculoskeletal disorders", "Long-term"),
            AdverseDrugReaction("prednisone", "adrenal suppression", "very_common", "severe", "Endocrine disorders", "Long-term (>2 weeks)"),
            AdverseDrugReaction("prednisone", "increased infection risk", "common", "severe", "Infections", "Ongoing"),
            AdverseDrugReaction("prednisone", "cataracts/glaucoma", "uncommon", "moderate", "Eye disorders", "Long-term"),
        ],
        dosing=[
            DrugDosing("prednisone", "Anti-inflammatory", "5-60mg daily in divided doses",
                      renal_adjustment="No adjustment needed",
                      hepatic_adjustment="Use prednisolone instead in severe hepatic impairment (prednisone requires hepatic conversion)",
                      elderly_adjustment="Use lowest effective dose, monitor for osteoporosis",
                      max_daily_dose="Variable (condition-dependent)"),
        ],
        pregnancy_category="C",
        breastfeeding_safety="compatible (low transfer)",
        half_life="2-3 hours (prednisone) / 18-36 hours (prednisolone active metabolite)",
        metabolism="Hepatic (converted to prednisolone)",
        excretion="Renal (as metabolites)",
    ),
}


# Drug-drug interactions database
DRUG_INTERACTIONS: List[DrugInteraction] = [
    # Warfarin interactions
    DrugInteraction("warfarin", "amoxicillin", InteractionSeverity.MAJOR, 
                   "Antibiotic reduction of vitamin K-producing gut flora", 
                   "Increased INR and bleeding risk", 
                   "Monitor INR closely during and after antibiotic course",
                   "B"),
    DrugInteraction("warfarin", "omeprazole", InteractionSeverity.MODERATE,
                   "CYP2C19 inhibition",
                   "Modest increase in warfarin levels/INR",
                   "Monitor INR when starting/stopping PPI",
                   "B"),
    DrugInteraction("warfarin", "prednisone", InteractionSeverity.MAJOR,
                   "Increased catabolism of clotting factors, GI mucosal damage",
                   "Significantly increased bleeding risk",
                   "Monitor INR frequently, consider GI prophylaxis",
                   "B"),
    
    # ACE inhibitor + potassium interactions
    DrugInteraction("lisinopril", "furosemide", InteractionSeverity.MODERATE,
                   "Additive hypotensive effect, ACEi reduces aldosterone while loop diuretic causes volume depletion",
                   "Symptomatic hypotension, renal impairment, hyperkalemia",
                   "Monitor BP, renal function, electrolytes; reduce diuretic dose if needed",
                   "A"),
    DrugInteraction("lisinopril", "spironolactone", InteractionSeverity.MAJOR,
                   "Dual RAAS blockade + potassium-sparing diuretic",
                   "Severe hyperkalemia, renal failure",
                   "Avoid combination or monitor K+ and renal function weekly",
                   "A"),
    
    # Statin interactions
    DrugInteraction("atorvastatin", "clarithromycin", InteractionSeverity.MAJOR,
                   "Strong CYP3A4 inhibition",
                   "Markedly increased statin levels, rhabdomyolysis risk",
                   "Avoid combination; use alternative antibiotic or statin",
                   "A"),
    DrugInteraction("atorvastatin", "gemfibrozil", InteractionSeverity.MAJOR,
                   "Inhibition of statin glucuronidation and OATP1B1 transport",
                   "Increased statin exposure, rhabdomyolysis",
                   "Avoid combination; consider fenofibrate instead",
                   "A"),
    
    # Metformin interactions
    DrugInteraction("metformin", "furosemide", InteractionSeverity.MODERATE,
                   "Loop diuretic may reduce renal function, metformin accumulation",
                   "Increased lactic acidosis risk",
                   "Monitor renal function, adjust metformin dose if needed",
                   "B"),
    DrugInteraction("metformin", "contrast_media", InteractionSeverity.MAJOR,
                   "Contrast-induced nephropathy impairs metformin excretion",
                   "Lactic acidosis",
                   "Hold metformin 48h after IV contrast if eGFR <60",
                   "A"),
    
    # Beta-blocker interactions
    DrugInteraction("metoprolol", "verapamil", InteractionSeverity.MAJOR,
                   "Additive negative chronotropic/dromotropic effects",
                   "Severe bradycardia, heart block, hypotension",
                   "Avoid or monitor ECG/HR continuously",
                   "A"),
    DrugInteraction("metoprolol", "insulin_glargine", InteractionSeverity.MODERATE,
                   "Beta-blockade masks hypoglycemia symptoms (tachycardia, tremor)",
                   "Delayed recognition of hypoglycemia",
                   "Educate patient on neuroglycopenic symptoms; monitor glucose",
                   "B"),
    
    # SSRI interactions
    DrugInteraction("sertraline", "warfarin", InteractionSeverity.MODERATE,
                   "SSRI inhibits platelet serotonin uptake + warfarin anticoagulation",
                   "Increased bleeding risk",
                   "Monitor INR and for bleeding signs",
                   "B"),
    DrugInteraction("sertraline", "tramadol", InteractionSeverity.MAJOR,
                   "Serotonergic combination",
                   "Serotonin syndrome risk",
                   "Avoid or monitor closely for hyperreflexia, clonus, hyperthermia",
                   "B"),
    
    # Gabapentin + opioids
    DrugInteraction("gabapentin", "morphine", InteractionSeverity.MAJOR,
                   "Additive CNS depression",
                   "Respiratory depression, sedation",
                   "Start low, titrate slowly, monitor respiratory status",
                   "A"),
    
    # Levothyroxine interactions
    DrugInteraction("levothyroxine", "omeprazole", InteractionSeverity.MODERATE,
                   "Reduced gastric acid impairs levothyroxine absorption",
                   "Decreased T4 levels, increased TSH",
                   "Separate administration by 4 hours; monitor TSH",
                   "B"),
    DrugInteraction("levothyroxine", "calcium_carbonate", InteractionSeverity.MODERATE,
                   "Chelation in GI tract",
                   "Reduced levothyroxine absorption",
                   "Separate administration by 4 hours",
                   "B"),
]


# Drug-disease contraindications
DRUG_DISEASE_CONTRAINDICATIONS: List[DrugContraindication] = [
    # Cardiovascular
    DrugContraindication("metoprolol", "asthma", ContraindicationType.ABSOLUTE, "Non-selective beta-blockade can cause bronchospasm"),
    DrugContraindication("metoprolol", "COPD", ContraindicationType.RELATIVE, "May worsen bronchospasm; use cardioselective with caution"),
    DrugContraindication("furosemide", "gout", ContraindicationType.RELATIVE, "Increases uric acid, may precipitate gout flare"),
    DrugContraindication("furosemide", "hepatic cirrhosis", ContraindicationType.RELATIVE, "Risk of hepatic encephalopathy from electrolyte shifts"),
    DrugContraindication("lisinopril", "bilateral renal artery stenosis", ContraindicationType.ABSOLUTE, "Can precipitate acute renal failure"),
    DrugContraindication("warfarin", "recent stroke (hemorrhagic)", ContraindicationType.ABSOLUTE, "Risk of re-bleeding"),
    DrugContraindication("warfarin", "active GI bleeding", ContraindicationType.ABSOLUTE, "Risk of fatal hemorrhage"),
    
    # Metabolic
    DrugContraindication("metformin", "eGFR <30", ContraindicationType.ABSOLUTE, "Lactic acidosis risk"),
    DrugContraindication("metformin", "acute heart failure", ContraindicationType.RELATIVE, "Tissue hypoperfusion increases lactic acidosis risk"),
    DrugContraindication("prednisone", "diabetes mellitus", ContraindicationType.RELATIVE, "Significant hyperglycemia"),
    DrugContraindication("prednisone", "osteoporosis", ContraindicationType.RELATIVE, "Accelerates bone loss"),
    DrugContraindication("prednisone", "peptic ulcer disease", ContraindicationType.RELATIVE, "Increased GI bleeding risk"),
    DrugContraindication("gabapentin", "renal impairment", ContraindicationType.RELATIVE, "Accumulation, CNS toxicity; dose adjustment required"),
    
    # Psychiatric
    DrugContraindication("sertraline", "bipolar disorder", ContraindicationType.RELATIVE, "Risk of manic switch without mood stabilizer"),
    DrugContraindication("sertraline", "seizure disorder", ContraindicationType.RELATIVE, "May lower seizure threshold"),
    
    # Other
    DrugContraindication("omeprazole", "C. difficile infection", ContraindicationType.RELATIVE, "PPIs increase recurrence risk"),
    DrugContraindication("amoxicillin", "infectious mononucleosis", ContraindicationType.RELATIVE, "High incidence of maculopapular rash"),
    DrugContraindication("levothyroxine", "adrenal insufficiency", ContraindicationType.ABSOLUTE, "Precipitates adrenal crisis"),
    DrugContraindication("insulin_glargine", "hypoglycemia unawareness", ContraindicationType.RELATIVE, "Increased severe hypoglycemia risk"),
]


# Renal dosing adjustments (supplement to individual drug dosing)
RENAL_DOSING_GUIDELINES = {
    "metformin": {"eGFR_45_59": "Max 1000mg BID", "eGFR_30_44": "Max 500mg BID", "eGFR_15_29": "Contraindicated", "eGFR_<15": "Contraindicated"},
    "lisinopril": {"CrCl_10_30": "5mg daily", "CrCl_<10": "2.5mg daily", "dialysis": "2.5mg daily"},
    "gabapentin": {"CrCl_30_59": "200-700mg/day divided", "CrCl_15_29": "200-300mg/day", "CrCl_<15": "100-300mg/day", "HD": "200-300mg post-HD"},
    "furosemide": {"CrCl_<30": "Higher doses needed (up to 600mg/day)"},
    "amoxicillin": {"CrCl_10_30": "250-500mg q12h", "CrCl_<10": "250-500mg q24h", "HD": "250-500mg q24h + post-HD"},
    "insulin_glargine": {"renal_impairment": "Reduce dose 25-50%, increased hypoglycemia risk"},
    "levothyroxine": {"renal_impairment": "No adjustment needed"},
    "sertraline": {"renal_impairment": "No adjustment needed"},
    "omeprazole": {"renal_impairment": "No adjustment needed"},
    "atorvastatin": {"renal_impairment": "No adjustment needed"},
    "warfarin": {"renal_impairment": "No dose adjustment, monitor INR closely"},
    "metoprolol": {"renal_impairment": "No adjustment needed"},
    "prednisone": {"renal_impairment": "No adjustment needed"},
}


# Hepatic dosing adjustments
HEPATIC_DOSING_GUIDELINES = {
    "metformin": {"mild": "Use with caution", "moderate": "Avoid", "severe": "Avoid"},
    "lisinopril": {"mild": "No adjustment", "moderate": "No adjustment", "severe": "No adjustment"},
    "atorvastatin": {"Child-Pugh_A": "No adjustment", "Child-Pugh_B": "Use with caution, max 20mg", "Child-Pugh_C": "Avoid"},
    "warfarin": {"mild": "Reduce dose 25-50%", "moderate": "Reduce dose 50-75%", "severe": "Avoid or extreme caution"},
    "metoprolol": {"mild": "Reduce dose", "moderate": "Reduce dose significantly", "severe": "Avoid"},
    "gabapentin": {"mild": "No adjustment", "moderate": "No adjustment", "severe": "No adjustment"},
    "furosemide": {"mild": "Monitor electrolytes", "moderate": "Monitor closely", "severe": "Monitor closely"},
    "amoxicillin": {"mild": "No adjustment", "moderate": "No adjustment", "severe": "No adjustment"},
    "insulin_glargine": {"hepatic_impairment": "Reduce dose, increased hypoglycemia risk"},
    "levothyroxine": {"hepatic_impairment": "May need lower dose"},
    "sertraline": {"mild": "No adjustment", "moderate": "Reduce dose 50%", "severe": "Reduce dose 50%"},
    "omeprazole": {"Child-Pugh_A": "No adjustment", "Child-Pugh_B": "20mg daily", "Child-Pugh_C": "Avoid"},
    "prednisone": {"hepatic_impairment": "Use prednisolone instead (prednisone requires hepatic conversion)"},
}
