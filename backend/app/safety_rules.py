"""Deterministic, deliberately narrow synthetic evidence checks."""
from collections import defaultdict
from itertools import combinations
from typing import Literal

from pydantic import BaseModel, Field

from .medication_reference import CATALOG, UNAVAILABLE, _LABEL, identify
from .safety_chart import Chart, Course
from .medication_expansion import CONDITIONS, EFFECT_SECTIONS, MONITOR, PAIRS, PARTNER_ONLY

KDIGO = "https://kdigo.org/wp-content/uploads/2024/03/KDIGO-2024-CKD-Guideline.pdf#page=40"


def quality(points, day):
    if not points:
        return "missing"
    if any(p.quality != "verified" for p in points) or len({p.measured for p in points}) != len(points):
        return "conflicting or unverified"
    # Academic data-quality convention only.
    if (day - max(p.measured for p in points)).days > 90:
        return "stale"
    return "single" if len(points) == 1 else "serial"


def clean(value):
    return " ".join((value or "").casefold().split())


def ingredient(name):
    alias = clean(name)
    return alias if alias in PARTNER_ONLY else identify(alias)


def resolve(course: Course):
    key = ingredient(course.recorded_name)
    label = CATALOG.get(key)
    if label and clean(course.strength) in label.strength and (
        clean(course.formulation), clean(course.route)
    ) == (label.formulation, label.route):
        return str(label.drug_id)
    return None


class Finding(BaseModel):
    alert_type: str
    medications: list[str]
    patient_factors: list[str]
    explanation: str
    evidence: str
    missing_information: list[str] = Field(default_factory=list)
    review_action: str
    clinician_review_required: Literal[True] = True

def evaluate(chart: Chart) -> list[Finding]:
    alerts = []
    active = [m for m in chart.medications if m.stopped is None or m.stopped >= chart.as_of]
    names = [m.recorded_name for m in active]
    conditions = {clean(c) for c in chart.conditions}
    met = [m for m in active if ingredient(m.recorded_name) == "metformin"]
    drugs = {ingredient(m.recorded_name) for m in active}

    def flag(kind, section, explanation, factors, action, missing=(), affected=None, label=_LABEL):
        alerts.append(Finding(alert_type=kind, evidence=(
            "Synthetic record quality check" if not section else
            f"DailyMed US v{label.version}, section {section} / {label.source}"
        ), explanation=explanation, patient_factors=factors,
            medications=names if affected is None else affected,
            review_action=action, missing_information=list(missing)))

    if not active or any(not resolve(m) for m in active):
        flag("coverage_gap", None, UNAVAILABLE, names,
             "Reconcile the product, route and strength.", ["verified product reference"])
    if any(m.started is None for m in active):
        flag("unknown_exposure", None, "Exposure chronology is incomplete.", names,
             "Verify start dates.", ["start date"])
    for a, b in combinations(active, 2):
        if ingredient(a.recorded_name) and ingredient(a.recorded_name) == ingredient(b.recorded_name):
            conflict = (a.strength, a.schedule, a.route, a.formulation) != (
                b.strength, b.schedule, b.route, b.formulation)
            flag("conflicting_courses" if conflict else "duplicate_ingredient", None,
                 "Overlapping records share an ingredient. Actual use is uncertain.",
                 [str(a.strength), str(b.strength)], "Reconcile both records before assessment.",
                 ["confirmed regimen"], [a.recorded_name, b.recorded_name])
        elif any(y in PAIRS.get(x, {}) for x, y in (
            (ingredient(a.recorded_name), ingredient(b.recorded_name)),
            (ingredient(b.recorded_name), ingredient(a.recorded_name)),
        )):
            continue
        elif frozenset((ingredient(a.recorded_name), ingredient(b.recorded_name))) not in {
            frozenset(("metformin", "topiramate")), frozenset(("lisinopril", "losartan")),
        }:
            pair = [a.recorded_name, b.recorded_name]
            flag("interaction_unknown", None, UNAVAILABLE, pair,
                 "Verify this pair against a maintained interaction source.", ["pair evidence"], pair)
    for key in sorted(drugs.intersection(PAIRS)):
        label = CATALOG[key]
        for partner in sorted(drugs.intersection(PAIRS[key])):
            section, reason = PAIRS[key][partner]
            flag("contraindication" if partner == "eplerenone" else "interaction",
                 section, reason, [key, partner], "Confirm concurrent exposure and review the label.",
                 affected=[key, partner], label=label)
        if any(ingredient(a) == key or (key == "glimepiride" and clean(a) == "sulfonamide derivatives")
               for a in chart.allergies):
            flag("allergy", "Warnings" if key == "spironolactone" else
                 "Contraindications" if key == "furosemide" else "4",
                 "Recorded allergen match. Confirm the substance and reaction.",
                 chart.allergies, "Verify allergy history.", affected=[key], label=label)
        for condition in sorted(conditions.intersection(CONDITIONS.get(key, ()))):
            flag("contraindication", "Contraindications", "Recorded condition matches product labeling.",
                 [condition], "Confirm the diagnosis and review current therapy.", affected=[key], label=label)
        if key == "amlodipine" and "severe aortic stenosis" in conditions:
            flag("cardiovascular_precaution", "5.1", label.serious_warnings[0], ["severe aortic stenosis"],
                 "Review blood pressure and symptoms.", affected=[key], label=label)
        if "hepatic impairment" in conditions and key in {"atorvastatin", "glimepiride", "spironolactone"}:
            flag("hepatic_precaution", {"atorvastatin": "5.3", "glimepiride": "5.1", "spironolactone": "8.7"}[key],
                 label.hepatic_precautions, ["hepatic impairment"], "Review liver status.", affected=[key], label=label)
    group = ["dapagliflozin", "empagliflozin"]
    if set(group) <= drugs:
        alerts.append(Finding(alert_type="therapeutic_duplication", medications=group, patient_factors=group,
            explanation="Both records identify SGLT2 inhibitors. Possible class duplication.",
            evidence=" / ".join(f"DailyMed US v{CATALOG[k].version} section 12.1 {CATALOG[k].source}" for k in group),
            review_action="Reconcile current use and indications. Pair interaction remains unassessed."))
    ras = sorted(drugs.intersection({"lisinopril", "losartan"}))
    if len(ras) == 2:
        flag("interaction", "7.4", CATALOG["losartan"].interaction_references[0],
             ["ACE inhibitor and angiotensin receptor blocker", *ras],
             "Review therapeutic duplication, blood pressure, renal function and potassium.",
             affected=ras, label=CATALOG["losartan"])
    for key in ras:
        label = CATALOG[key]
        if any(ingredient(a) == key for a in chart.allergies):
            flag("allergy", "4" if key == "losartan" else "5.2",
                 "The recorded allergen matches this ingredient. Reaction type requires verification.",
                 chart.allergies, "Review the allergy record.", affected=[key], label=label)
        if "aliskiren" in drugs and conditions.intersection({"diabetes", "type 2 diabetes", "type 1 diabetes"}):
            flag("contraindication", "4", "Label contraindication with aliskiren in diabetes.",
                 chart.conditions, "Verify diabetes history and concurrent exposure.",
                 affected=[key, "aliskiren"], label=label)
        if key == "lisinopril" and conditions.intersection({"hereditary angioedema", "idiopathic angioedema",
                                                           "prior ace inhibitor angioedema"}):
            flag("contraindication", "4", "Angioedema history matches the label.",
                 chart.conditions, "Confirm the history urgently.", affected=[key], label=label)
        if "pregnancy" in conditions:
            flag("boxed_warning", "5.1", "Pregnancy recorded alongside a fetal toxicity warning.",
                 ["pregnancy"], "Seek prompt clinician assessment.", affected=[key], label=label)
        if key == "losartan" and "hepatic impairment" in conditions:
            flag("hepatic_precaution", "8.8", label.hepatic_precautions, ["hepatic impairment"],
                 "Review liver function and product restrictions.", affected=[key], label=label)
    series = defaultdict(list)
    for point in chart.observations:
        series[point.code].append(point)
    for points in series.values():
        points.sort(key=lambda p: p.measured)
    for key in sorted(drugs.intersection(MONITOR)):
        section, codes = MONITOR[key]
        missing = [c for c in codes if quality(series[c], chart.as_of) not in {"single", "serial"}]
        if missing:
            flag("monitoring_gap", section, CATALOG[key].monitoring, [key, *missing],
                 "Check whether monitoring is indicated and verify available results.", missing, [key], CATALOG[key])
    gaps = [code for code in ("egfr", "uacr", "creatinine", "potassium", "systolic", "diastolic")
            if quality(series[code], chart.as_of) not in {"single", "serial"}]
    for key in ras:
        relevant = [code for code in gaps if code != "uacr"]
        if relevant:
            flag("monitoring_gap", "5.3, 7.4", CATALOG[key].monitoring, [key, *relevant],
                 "Obtain current verified monitoring data.", relevant, [key], CATALOG[key])
    if met:
        if "topiramate" in drugs:
            flag("interaction", "7", _LABEL.interaction_references[0], names,
                 "Verify concurrent exposure and monitoring needs.", affected=["metformin", "topiramate"])
        if any(ingredient(a) == "metformin" for a in chart.allergies):
            flag("allergy", "4", "Recorded allergy matches the active ingredient.",
                 chart.allergies, "Verify hypersensitivity history.", affected=["metformin"])
        acidosis = conditions.intersection({"metabolic acidosis", "acute metabolic acidosis",
                                            "chronic metabolic acidosis", "diabetic ketoacidosis"})
        if acidosis:
            flag("contraindication", "4", "Recorded condition matches a label contraindication.",
                 sorted(acidosis), "Confirm the current condition and review urgently.", affected=["metformin"])
        if "hepatic impairment" in conditions:
            flag("hepatic_precaution", "8.7", _LABEL.hepatic_precautions,
                 ["hepatic impairment"], "Review hepatic status and current therapy.", affected=["metformin"])
        hypoxic_context = conditions.intersection({"acute congestive heart failure", "acute myocardial infarction"})
        if hypoxic_context:
            flag("cardiovascular_precaution", "5.1",
                 "The label identifies acute cardiovascular illness with hypoxia as a lactic acidosis risk context.",
                 sorted(hypoxic_context), "Promptly assess current illness, oxygenation and perfusion.",
                 ["current clinical status"], ["metformin"])
    for event in chart.symptoms:
        symptom = clean(event.symptom)
        facts = [event.symptom, f"onset {event.onset_day or 'unknown'}"]
        if symptom == "jaundice" and "lisinopril" in ras:
            flag("hepatic_warning", "5.6", "Jaundice is a label warning. Its cause is undetermined.",
                 facts, "Promptly evaluate the symptom and liver measurements.",
                 [code for code in ("alt", "ast", "bilirubin")
                  if quality(series.get(code, []), chart.as_of) not in {"single", "serial"}],
                 ["lisinopril"], CATALOG["lisinopril"])
            continue
        if symptom in {"tongue swelling", "lip swelling"} and "lisinopril" in ras:
            flag("urgent_assessment", "5.2", "Reported swelling may involve the airway. Cause unknown.",
                 facts, "Seek urgent clinical assessment.", affected=["lisinopril"], label=CATALOG["lisinopril"])
            continue
        if symptom == "respiratory distress":
            flag("urgent_assessment", "5.1" if met else None,
                 "Reported respiratory distress requires urgent assessment. Cause unknown.",
                 facts, "Seek urgent clinical assessment.")
            continue
        matches = [key for key, label in CATALOG.items()
                   if symptom in label.selected_adverse_effects_section_6_1 and
                   any(ingredient(m.recorded_name) == key for m in chart.medications)]
        if not matches:
            flag("insufficient_evidence", None, "The limited catalog cannot assess this report.",
                 facts, "Assess the symptom independently.", ["applicable reference and exposure"])
            continue
        for key in matches:
            courses = [m for m in chart.medications if ingredient(m.recorded_name) == key]
            onset = event.onset_day
            if onset and all(c.started and onset not in (c.started, c.stopped) for c in courses):
                covering = [c for c in courses if c.started < onset and (not c.stopped or onset < c.stopped)]
                if len(covering) == 1:
                    courses = covering
            m = courses[0]
            context = facts + chart.conditions + [f"{key} start {m.started}, stop {m.stopped or 'not recorded'}"]
            for code in ("egfr", "alt", "potassium"):
                if quality(series.get(code, []), chart.as_of) in {"single", "serial"}:
                    p = series[code][-1]
                    context.append(f"Context only: {p.measured} {code} {p.value:g} {p.unit}")
            context.extend(f"Other documented match: {other}" for other in matches if other != key)
            missing = []
            if len(courses) != 1 or not onset or not m.started or not resolve(m) or onset in (m.started, m.stopped):
                kind, missing = "insufficient_evidence", ["confirmed course, product and onset sequence"]
            elif onset < m.started or (m.stopped and onset > m.stopped):
                kind = "alternative_explanation"
            else:
                kind = "possible_event"
            flag(kind, EFFECT_SECTIONS.get(key, "6.1"), "Documented adverse effect. " + {
                "possible_event": "Onset during recorded exposure. Association does not establish causation.",
                "alternative_explanation": "Onset outside the course. Assess alternative explanations.",
                "insufficient_evidence": "Exposure sequence or product is uncertain.",
            }[kind], context, "Review other illnesses, medicines and laboratory changes.", missing, [key], CATALOG[key])
    for code in sorted(set(series) | {"egfr", "uacr", "creatinine", "potassium", "alt",
                                      "ast", "systolic", "diastolic"}):
        points = series[code]
        state = quality(points, chart.as_of)
        if state in {"missing", "stale"}:
            flag("data_gap", None, f"{code} is missing or outside the demo freshness window.",
                 [code], "Obtain current verified results.", [code])
            continue
        if state == "conflicting or unverified":
            flag("conflicting_data", None, f"{code} has ambiguous or unverified observations.",
                 [code], "Reconcile observations before interpretation.", [code])
            continue
        latest = points[-1]
        facts = [f"{p.measured} {code} {p.value:g} {p.unit} ({p.source})" for p in points[-2:]]
        if len(points) == 1:
            flag("limited_history", None, "Trend unavailable.", facts, "Check earlier results.", [code])
        elif code == "egfr" and latest.value < points[-2].value:
            flag("egfr_decline", None, "Observed decrease only. Cause and clinical significance unknown.",
                 facts, "Review repeat measurements and clinical context.")
            for key in ras:
                flag("renal_precaution", "5.3", CATALOG[key].renal_precautions, facts,
                     "Review renal changes, treatment timing and other causes.", gaps, [key], CATALOG[key])
        if (code == "egfr" and len(points) > 1 and points[-2].value > 0
                and conditions.intersection({"ckd", "chronic kidney disease"})
                and abs(latest.value - points[-2].value) * 5 > points[-2].value):
            alerts.append(Finding(alert_type="ckd_change", medications=names,
                patient_factors=["Recorded CKD", *facts], missing_information=gaps,
                explanation="Change exceeds 20% in recorded CKD. Measurement and clinical context require review.",
                evidence=f"KDIGO 2024, practice point 2.1.3 / {KDIGO}",
                review_action="Evaluate repeat testing, therapy timing and competing explanations. Cause unknown."))
        if (code == "uacr" and len(points) > 1 and points[-2].value > 0
                and conditions.intersection({"ckd", "chronic kidney disease"})
                and latest.value >= 2 * points[-2].value):
            alerts.append(Finding(alert_type="albuminuria_change", medications=names,
                patient_factors=["Recorded CKD", *facts], explanation="UACR at least doubled in recorded CKD.",
                evidence=f"KDIGO 2024, practice point 2.1.5 / {KDIGO}",
                review_action="Evaluate the change and verify testing context. Cause unknown."))
        if (len(points) > 1 and latest.value != points[-2].value
                and any(code in MONITOR[k][1] for k in drugs.intersection(MONITOR))):
            flag("observed_change", None, "Recorded values differ. Clinical significance is undetermined.",
                 facts, "Compare with the laboratory range or blood pressure measurement context.")
            if code in {"alt", "ast", "bilirubin"} and "atorvastatin" in drugs and latest.value > points[-2].value:
                flag("hepatic_warning", "5.3", CATALOG["atorvastatin"].hepatic_precautions, facts,
                     "Review liver results and competing causes. No injury threshold inferred.",
                     affected=["atorvastatin"], label=CATALOG["atorvastatin"])
        if code == "egfr" and met and latest.value < 45:
            if len(met) != 1 or not resolve(met[0]) or not met[0].started or met[0].started >= latest.measured:
                flag("renal_context_unknown", "2.4", "Renal precaution requires exposure reconciliation.",
                     facts, "Review label restrictions and verify regimen.", ["confirmed exposure"])
            else:
                flag("renal_contraindication" if latest.value < 30 else "renal_review",
                     "2.4", _LABEL.renal_section_2_4, facts + [f"course start {met[0].started}"],
                     "Clinician assessment required. Decline does not establish medication harm.",
                     missing=gaps, affected=["metformin"])
    # Display order only. Never assign a severity inferred from the sort position.
    first = {"urgent_assessment", "cardiovascular_precaution", "hepatic_warning", "boxed_warning"}
    label_checks = {"renal_review", "renal_contraindication", "contraindication", "interaction",
                    "allergy", "hepatic_precaution", "renal_context_unknown"}
    return sorted(alerts, key=lambda a: (a.alert_type not in first, a.alert_type not in label_checks))

