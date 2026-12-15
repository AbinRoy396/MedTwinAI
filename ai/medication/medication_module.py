"""Medication outcome, risk, and interaction analysis for MedTwinAI.

This module provides an interpretable baseline for medication decision support
using the existing drug knowledge base and digital-twin longitudinal signals.
It is deliberately deterministic and explainable so it can be audited and
extended once a validated outcome dataset is available.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Sequence

from ai.digital_twin.models import DigitalTwinTimeline, VitalSign, VitalType
from ai.drugs.drug_database import (
    ContraindicationType,
    DRUG_DATABASE,
    DRUG_DISEASE_CONTRAINDICATIONS,
    DRUG_INTERACTIONS,
    Drug,
    InteractionSeverity,
)
from ai.drugs.knowledge_graph import explain_graph_context


@dataclass
class MedicationAssessmentInput:
    medication_name: str
    patient_id: Optional[str] = None
    current_medications: List[str] = field(default_factory=list)
    conditions: List[str] = field(default_factory=list)
    labs: Dict[str, float] = field(default_factory=dict)
    vitals: Dict[str, float] = field(default_factory=dict)
    previous_response: Optional[str] = None
    age: Optional[int] = None
    egfr: Optional[float] = None
    hepatic_impairment: Optional[str] = None
    weight_kg: Optional[float] = None


@dataclass
class InteractionFinding:
    drug_a: str
    drug_b: str
    severity: str
    mechanism: str
    clinical_effect: str
    management: str
    evidence_level: str


@dataclass
class ContraindicationFinding:
    drug: str
    condition: str
    type: str
    reason: str
    severity: str


@dataclass
class MedicationAssessmentResult:
    medication_name: str
    resolved_drug_name: Optional[str]
    expected_outcome: str
    expected_outcome_score: int
    medication_risk_score: int
    medication_risk_level: str
    interaction_count: int
    interactions: List[InteractionFinding]
    contraindications: List[ContraindicationFinding]
    longitudinal_signals: Dict[str, Any]
    important_factors: List[str]
    monitoring_recommendations: List[str]
    recommendation: str
    graph_explanation: Dict[str, Any] = field(default_factory=dict)
    disclaimer: str = (
        "Prototype clinical decision support only; this output is not a diagnosis and requires clinician review."
    )


_OUTCOME_THRESHOLDS = {
    "respond_well": 75,
    "limited_or_no_response": 50,
    "worsening_or_intolerance": 25,
}

_RISK_THRESHOLDS = {
    "low": 25,
    "moderate": 50,
    "high": 75,
}

_TARGET_MARKERS = {
    "metformin": {"conditions": {"diabetes"}, "direction": {"glucose": -1, "hba1c": -1}},
    "insulin_glargine": {"conditions": {"diabetes"}, "direction": {"glucose": -1, "hba1c": -1}},
    "lisinopril": {"conditions": {"heart-disease", "chronic-kidney-disease", "stroke-risk"}, "direction": {"systolic_bp": -1, "diastolic_bp": -1, "egfr": 1}},
    "atorvastatin": {"conditions": {"heart-disease", "stroke-risk", "diabetes", "chronic-kidney-disease"}, "direction": {"cholesterol": -1, "ldl_cholesterol": -1}},
    "warfarin": {"conditions": {"heart-disease", "stroke-risk"}, "direction": {"inr": 0}},
    "furosemide": {"conditions": {"heart-disease", "chronic-kidney-disease"}, "direction": {"weight": -1, "systolic_bp": -1, "oxygen_saturation": 1}},
    "metoprolol": {"conditions": {"heart-disease", "stroke-risk"}, "direction": {"heart_rate": -1, "systolic_bp": -1}},
    "omeprazole": {"conditions": {"pneumonia"}, "direction": {}},
    "sertraline": {"conditions": set(), "direction": {}},
    "gabapentin": {"conditions": set(), "direction": {}},
    "levothyroxine": {"conditions": set(), "direction": {}},
    "prednisone": {"conditions": set(), "direction": {"glucose": -1}},
}


def _normalize(name: str) -> str:
    return name.lower().strip()


def _find_drug(drug_name: str) -> Optional[Drug]:
    needle = _normalize(drug_name)
    for key, drug in DRUG_DATABASE.items():
        if key.lower() == needle or drug.generic_name.lower() == needle:
            return drug
        if any(brand.lower() == needle for brand in drug.brand_names):
            return drug
    return None


def recorded_allergy_matches(medication_name: str, allergies: Sequence[str]) -> list[str]:
    """Existing exact label or catalog-alias allergy match."""
    proposed = _find_drug(medication_name)
    return list(dict.fromkeys(
        label for label in allergies
        if label.casefold() == medication_name.strip().casefold()
        or (proposed is not None and _find_drug(label) is proposed)
    ))


def _catalog_key(drug: Drug) -> str:
    return next((name for name, entry in DRUG_DATABASE.items() if entry is drug), drug.generic_name.casefold())


def _severity_rank(severity: str) -> int:
    return {"contraindicated": 0, "major": 1, "moderate": 2, "minor": 3, "unknown": 4}.get(severity, 5)


def _risk_level(score: int) -> str:
    if score >= _RISK_THRESHOLDS["high"]:
        return "high"
    if score >= _RISK_THRESHOLDS["moderate"]:
        return "moderate"
    if score >= _RISK_THRESHOLDS["low"]:
        return "elevated"
    return "low"


def _outcome_label(score: int) -> str:
    if score >= _OUTCOME_THRESHOLDS["respond_well"]:
        return "respond_well"
    if score >= _OUTCOME_THRESHOLDS["limited_or_no_response"]:
        return "limited_or_no_response"
    return "worsening_or_intolerance"


def _collect_longitudinal_signal(timeline: Optional[DigitalTwinTimeline]) -> Dict[str, Dict[str, Any]]:
    if timeline is None:
        return {}

    signals: Dict[str, List[VitalSign]] = {}
    for vital in timeline.vital_signs:
        marker = vital.vital_type.value.lower()
        signals.setdefault(marker, []).append(vital)

    longitudinal: Dict[str, Dict[str, Any]] = {}
    for marker, observations in signals.items():
        observations.sort(key=lambda item: (item.measured_at, item.recorded_at), reverse=True)
        latest = observations[0]
        previous = next((item for item in observations if item.measured_at < latest.measured_at), None)
        latest_value = float(latest.value)
        previous_value = float(previous.value) if previous and latest.unit and latest.unit == previous.unit else None
        change = latest_value - previous_value if previous_value is not None else None
        longitudinal[marker] = {
            "latest": latest_value,
            "previous": previous_value,
            "change": change,
            "measured_at": latest.measured_at.isoformat(),
        }
    return longitudinal


def _directional_trend_bonus(marker: str, change: Optional[float], direction: int) -> int:
    if change is None:
        return 0
    if direction < 0 and change < 0:
        return 10
    if direction > 0 and change > 0:
        return 10
    if direction == 0:
        return 0
    return -8


def _marker_value(snapshot: Dict[str, Any], marker: str) -> Optional[float]:
    if marker in snapshot:
        return snapshot[marker]
    alternate = {
        "blood_pressure_systolic": "systolic_bp",
        "blood_pressure_diastolic": "diastolic_bp",
        "total_cholesterol": "cholesterol",
        "ldl_cholesterol": "ldl",
        "oxygen_saturation": "spo2",
    }.get(marker)
    if alternate and alternate in snapshot:
        return snapshot[alternate]
    return None


def _outcome_from_context(
    drug: Drug,
    conditions: Sequence[str],
    longitudinal: Dict[str, Dict[str, Any]],
    labs: Dict[str, float],
    vitals: Dict[str, float],
    age: Optional[int],
    previous_response: Optional[str],
) -> tuple[int, List[str], List[str]]:
    score = 50
    factors: List[str] = []
    recommendations: List[str] = []
    condition_set = {_normalize(condition) for condition in conditions}
    target = _TARGET_MARKERS.get(drug.generic_name, {"conditions": set(), "direction": {}})

    if target["conditions"]:
        overlap = condition_set.intersection(target["conditions"])
        if overlap:
            score += 18
            factors.append(f"Medication matches the active condition context: {', '.join(sorted(overlap))}.")
        else:
            score -= 12
            factors.append("No clear target condition match for this medication.")

    combined_snapshot = {**vitals, **labs}
    for marker, direction in target["direction"].items():
        signal = longitudinal.get(marker)
        if signal is None:
            value = _marker_value(combined_snapshot, marker)
            if value is not None:
                # Use a simple target-direction heuristic when only a snapshot is available.
                if direction < 0 and value > 0:
                    score += 3
                elif direction > 0 and value > 0:
                    score += 3
            continue
        delta = signal.get("change")
        bonus = _directional_trend_bonus(marker, delta, direction)
        score += bonus
        if bonus > 0:
            factors.append(f"{marker.replace('_', ' ').title()} is trending in the desired direction.")
        elif bonus < 0:
            factors.append(f"{marker.replace('_', ' ').title()} is trending away from the expected response.")

    if previous_response:
        response = previous_response.lower()
        if any(word in response for word in ["good", "improved", "responded", "stable"]):
            score += 8
            factors.append("Prior medication response suggests benefit.")
        elif any(word in response for word in ["worse", "worsened", "adverse", "intolerant", "failed"]):
            score -= 12
            factors.append("Prior medication response suggests limited tolerance or poor efficacy.")

    if age is not None:
        if age >= 75:
            score -= 6
            factors.append("Advanced age increases the chance of sensitivity or adverse effects.")
            recommendations.append("Use conservative dosing and close follow-up in older adults.")
        elif age <= 25 and drug.generic_name == "sertraline":
            score -= 4
            factors.append("Younger age group can have a higher early-treatment adverse-effect burden with SSRIs.")

    if len({_normalize(c) for c in conditions}) >= 4:
        score -= 4
        factors.append("Multiple chronic conditions increase treatment complexity.")

    score = max(0, min(100, score))
    return score, factors, recommendations


def _contraindications_for_context(drug: Drug, conditions: Sequence[str], egfr: Optional[float], hepatic_impairment: Optional[str]) -> List[ContraindicationFinding]:
    conditions_lower = {_normalize(condition) for condition in conditions}
    findings: List[ContraindicationFinding] = []

    for contraindication in drug.contraindications:
        condition_text = _normalize(contraindication.condition)
        if condition_text in conditions_lower:
            findings.append(
                ContraindicationFinding(
                    drug=contraindication.drug,
                    condition=contraindication.condition,
                    type=contraindication.type.value,
                    reason=contraindication.reason,
                    severity=contraindication.severity,
                )
            )

    for contraindication in DRUG_DISEASE_CONTRAINDICATIONS:
        if _normalize(contraindication.drug) == _catalog_key(drug) and _normalize(contraindication.condition) in conditions_lower:
            exists = any(_normalize(item.condition) == _normalize(contraindication.condition) for item in findings)
            if not exists:
                findings.append(
                    ContraindicationFinding(
                        drug=contraindication.drug,
                        condition=contraindication.condition,
                        type=contraindication.type.value,
                        reason=contraindication.reason,
                        severity=contraindication.severity,
                    )
                )

    if egfr is not None and drug is DRUG_DATABASE["metformin"] and egfr < 30:
        findings.append(
            ContraindicationFinding(
                drug="metformin",
                condition="eGFR <30",
                type=ContraindicationType.ABSOLUTE.value,
                reason="Lactic acidosis risk",
                severity="high",
            )
        )

    if hepatic_impairment and _catalog_key(drug) in {"atorvastatin", "warfarin", "prednisone", "omeprazole"}:
        if hepatic_impairment.lower() in {"severe", "child-pugh c", "child-pugh_c"}:
            findings.append(
                ContraindicationFinding(
                    drug=drug.generic_name,
                    condition=f"hepatic impairment ({hepatic_impairment})",
                    type=ContraindicationType.RELATIVE.value,
                    reason="Medication exposure or tolerance may be altered in advanced liver disease.",
                    severity="moderate",
                )
            )

    return findings


def _interaction_findings(drugs: Sequence[str]) -> List[InteractionFinding]:
    normalized = {_normalize(drug) for drug in drugs}
    findings: List[InteractionFinding] = []
    seen: set[tuple[str, str]] = set()

    for interaction in DRUG_INTERACTIONS:
        drug_a = _normalize(interaction.drug_a)
        drug_b = _normalize(interaction.drug_b)
        if drug_a in normalized and drug_b in normalized:
            key = tuple(sorted((drug_a, drug_b)))
            if key not in seen:
                seen.add(key)
                findings.append(
                    InteractionFinding(
                        drug_a=interaction.drug_a,
                        drug_b=interaction.drug_b,
                        severity=interaction.severity.value,
                        mechanism=interaction.mechanism,
                        clinical_effect=interaction.clinical_effect,
                        management="Verify the combination against a current source with a clinician.",
                        evidence_level=interaction.evidence_level,
                    )
                )

    findings.sort(key=lambda finding: _severity_rank(finding.severity))
    return findings


def _monitoring_recommendations(drug: Drug, conditions: Sequence[str], egfr: Optional[float], hepatic_impairment: Optional[str]) -> List[str]:
    recommendations = []
    generic = _catalog_key(drug)

    if generic == "warfarin":
        recommendations.append("Monitor INR regularly and assess for bleeding signs.")
    elif generic == "metformin":
        recommendations.append("Monitor renal function and vitamin B12 levels.")
    elif generic == "lisinopril":
        recommendations.append("Monitor renal function, potassium, and blood pressure.")
    elif generic == "atorvastatin":
        recommendations.append("Monitor liver enzymes and muscle symptoms if clinically indicated.")
    elif generic == "furosemide":
        recommendations.append("Monitor electrolytes, renal function, and volume status.")
    elif generic == "insulin_glargine":
        recommendations.append("Monitor glucose closely and watch for hypoglycemia.")

    if egfr is not None and egfr < 60 and generic in {"metformin", "gabapentin", "furosemide"}:
        recommendations.append("Renal dose review recommended.")

    if hepatic_impairment and generic in {"atorvastatin", "warfarin", "prednisone", "omeprazole"}:
        recommendations.append("Review hepatic dosing and liver safety monitoring.")

    if len(conditions) >= 3:
        recommendations.append("Review for polypharmacy and cumulative adverse-effect burden.")

    return list(dict.fromkeys(recommendations))


def _risk_from_findings(
    drug: Drug,
    interactions: Sequence[InteractionFinding],
    contraindications: Sequence[ContraindicationFinding],
    conditions: Sequence[str],
    egfr: Optional[float],
    hepatic_impairment: Optional[str],
    age: Optional[int],
    vitals: Dict[str, float],
    labs: Dict[str, float],
) -> tuple[int, List[str]]:
    score = 10
    factors: List[str] = []

    for item in contraindications:
        if item.type == ContraindicationType.ABSOLUTE.value:
            score += 28
            factors.append(f"Absolute contraindication present: {item.condition}.")
        elif item.type == ContraindicationType.RELATIVE.value:
            score += 14
            factors.append(f"Relative contraindication present: {item.condition}.")
        else:
            score += 8
            factors.append(f"Precaution noted: {item.condition}.")

    for interaction in interactions:
        if interaction.severity == InteractionSeverity.CONTRAINDICATED.value:
            score += 30
            factors.append(f"Contraindicated interaction with {interaction.drug_a} and {interaction.drug_b}.")
        elif interaction.severity == InteractionSeverity.MAJOR.value:
            score += 20
            factors.append(f"Major interaction with {interaction.drug_a} and {interaction.drug_b}.")
        elif interaction.severity == InteractionSeverity.MODERATE.value:
            score += 10
            factors.append(f"Moderate interaction with {interaction.drug_a} and {interaction.drug_b}.")
        elif interaction.severity == InteractionSeverity.MINOR.value:
            score += 5
            factors.append(f"Minor interaction with {interaction.drug_a} and {interaction.drug_b}.")

    if age is not None and age >= 75:
        score += 8
        factors.append("Age-related susceptibility increases medication risk.")

    if len({_normalize(c) for c in conditions}) >= 4:
        score += 5
        factors.append("Multiple chronic conditions increase risk of adverse drug outcomes.")

    if egfr is not None:
        if egfr < 30 and drug.generic_name in {"metformin", "gabapentin"}:
            score += 20
            factors.append("Severe renal impairment materially increases exposure risk.")
        elif egfr < 60 and drug.generic_name in {"metformin", "gabapentin", "lisinopril", "furosemide"}:
            score += 10
            factors.append("Renal impairment increases dosing and safety complexity.")

    if hepatic_impairment:
        if hepatic_impairment.lower() in {"severe", "child-pugh c", "child-pugh_c"}:
            score += 15
            factors.append("Advanced hepatic impairment increases exposure/toxicity risk.")

    if drug.generic_name == "metformin" and _marker_value({**labs, **vitals}, "glucose") is not None:
        glucose = _marker_value({**labs, **vitals}, "glucose") or 0
        if glucose < 70:
            score += 12
            factors.append("Low glucose raises concern for treatment-related hypoglycemia or overtreatment.")

    if drug.generic_name == "lisinopril":
        potassium = _marker_value({**labs, **vitals}, "potassium")
        if potassium is not None and potassium >= 5.3:
            score += 12
            factors.append("Elevated potassium increases ACE-inhibitor safety risk.")

    if drug.generic_name == "atorvastatin":
        alt = _marker_value({**labs, **vitals}, "alt")
        ast = _marker_value({**labs, **vitals}, "ast")
        if (alt is not None and alt > 3 * 40) or (ast is not None and ast > 3 * 40):
            score += 12
            factors.append("Transaminase elevation increases statin monitoring needs.")

    if drug.generic_name == "furosemide":
        potassium = _marker_value({**labs, **vitals}, "potassium")
        sodium = _marker_value({**labs, **vitals}, "sodium")
        if potassium is not None and potassium < 3.5:
            score += 10
            factors.append("Hypokalemia increases loop-diuretic risk.")
        if sodium is not None and sodium < 135:
            score += 6
            factors.append("Hyponatremia increases risk of diuretic-related complications.")

    if drug.generic_name == "warfarin":
        inr = _marker_value({**labs, **vitals}, "inr")
        if inr is not None and inr > 3.0:
            score += 12
            factors.append("Elevated INR suggests increased bleeding risk.")

    score = max(0, min(100, score))
    return score, factors


def analyze_medication_assessment(
    payload: MedicationAssessmentInput,
    timeline: Optional[DigitalTwinTimeline] = None,
) -> MedicationAssessmentResult:
    drug = _find_drug(payload.medication_name)
    resolved_name = drug.generic_name if drug is not None else None

    conditions = list(payload.conditions)
    if timeline is not None:
        if not conditions:
            conditions = list(timeline.patient.primary_conditions)

    longitudinal = _collect_longitudinal_signal(timeline)
    interactions = _interaction_findings([payload.medication_name, *payload.current_medications]) if payload.current_medications else []

    contraindications: List[ContraindicationFinding] = []
    if drug is not None:
        contraindications = _contraindications_for_context(drug, conditions, payload.egfr, payload.hepatic_impairment)

    if drug is None:
        outcome_score = 40
        risk_score = 35
        outcome_factors = ["Medication is not present in the local drug knowledge base."]
        risk_factors = ["Unable to resolve drug-specific contraindications or monitoring guidance."]
        monitoring = ["Use clinician review and confirm the medication in a validated drug reference."]
        graph_context = explain_graph_context(payload.medication_name, payload.current_medications)
    else:
        outcome_score, outcome_factors, outcome_monitoring = _outcome_from_context(
            drug=drug,
            conditions=conditions,
            longitudinal=longitudinal,
            labs=payload.labs,
            vitals=payload.vitals,
            age=payload.age,
            previous_response=payload.previous_response,
        )
        risk_score, risk_factors = _risk_from_findings(
            drug=drug,
            interactions=interactions,
            contraindications=contraindications,
            conditions=conditions,
            egfr=payload.egfr,
            hepatic_impairment=payload.hepatic_impairment,
            age=payload.age,
            vitals=payload.vitals,
            labs=payload.labs,
        )
        monitoring = _monitoring_recommendations(drug, conditions, payload.egfr, payload.hepatic_impairment)
        monitoring.extend(outcome_monitoring)
        graph_context = explain_graph_context(drug.generic_name, payload.current_medications)

    expected_outcome = _outcome_label(outcome_score)
    medication_risk_level = _risk_level(risk_score)

    if medication_risk_level == "high" and interactions:
        recommendation = "High-risk medication profile. Clinical review recommended before initiation or continuation."
    elif medication_risk_level in {"high", "moderate"}:
        recommendation = "Medication can be considered only with close clinical review and monitoring." 
    elif expected_outcome == "respond_well":
        recommendation = "Medication appears suitable for clinical review with routine monitoring."
    else:
        recommendation = "Expected benefit is uncertain. Consider alternatives, trend review, and closer monitoring."

    important_factors = outcome_factors + risk_factors
    if interactions:
        important_factors.append(f"{len(interactions)} drug-drug interaction(s) identified.")
    if contraindications:
        important_factors.append(f"{len(contraindications)} drug-disease or organ-specific contraindication(s) identified.")
    if graph_context.get("graph_explanation"):
        important_factors.append(str(graph_context["graph_explanation"]))

    return MedicationAssessmentResult(
        medication_name=payload.medication_name,
        resolved_drug_name=resolved_name,
        expected_outcome=expected_outcome,
        expected_outcome_score=outcome_score,
        medication_risk_score=risk_score,
        medication_risk_level=medication_risk_level,
        interaction_count=len(interactions),
        interactions=interactions,
        contraindications=contraindications,
        longitudinal_signals=longitudinal,
        important_factors=important_factors,
        monitoring_recommendations=monitoring,
        recommendation=recommendation,
        graph_explanation=graph_context,
    )
