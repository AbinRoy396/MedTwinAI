"""Bounded synthetic chart screen. No prescriptions, external queries or risk scores."""
from datetime import date
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import re

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .safety_rules import quality

FILE = Path(__file__).with_name("medication_snapshot.json")
LIMIT = 12
NOTICE = ("Research only. Limited ingredient and study coverage. No result proves safety. "
          "Confirm products, dates and patient factors with a qualified professional. No orders are changed.")


class EvidenceUnavailable(ValueError):
    pass


def digest(data):
    return sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def validate(data, today):
    age = (today-date.fromisoformat(data["checked"])).days
    if not 0 <= age <= 365:
        raise EvidenceUnavailable("Reference outside review window")
    seen = set()
    for row in data["pairs"]:
        pair = frozenset([row["anchor"], row["partner"]])
        if (len(pair) != 2 or pair in seen or not pair <= data["terms"].keys()
                or row["anchor"] not in data["sources"] or not row["section"]):
            raise EvidenceUnavailable("Conflicting or incomplete reference")
        seen.add(pair)
    if digest(data) != "a41833f5323f7cc30fc7f6061806b555676b28225a6cd588451e8e76952d6434":
        raise EvidenceUnavailable("Unverified reference")
    return data


def reference(today=None):
    try:
        return validate(json.loads(FILE.read_text(encoding="utf8")), today or date.today())
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise EvidenceUnavailable("Reference unavailable. Screening withheld.") from error


class Candidate(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=60, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9 .()-]*$")
    strength: str | None = Field(None, max_length=18, pattern=r"^[0-9]{1,5}(\.[0-9]{1,4})? (mg|mcg|g)$")
    route: str | None = Field(None, max_length=24, pattern="^[a-zA-Z -]+$")
    form: str | None = Field(None, max_length=40, pattern="^[a-zA-Z -]+$")

    @model_validator(mode="after")
    def valid(self):
        if self.name[0].isdigit() and not re.fullmatch("[1-9][0-9]{0,8}", self.name):
            raise ValueError("Invalid RxCUI")
        if self.strength and float(self.strength.split()[0]) <= 0:
            raise ValueError("Invalid strength")
        return self


def normalize(name, data, strength=None, route=None, form=None, origin="hypothetical"):
    token = " ".join(name.casefold().split())
    matches = [k for k,v in data["terms"].items() if token in
               (k, v["rxcui"], (v.get("brand") or "").casefold()) and token]
    group = [k for k,v in data["terms"].items() if v["drug_class"] and
             v["drug_class"].casefold() == token]
    key = matches[0] if len(matches) == 1 else None
    record = data["terms"].get(key, {})
    status = "resolved" if key else ("ambiguous" if group or matches else "unrecognized")
    details = (strength, route, form)
    product = "incomplete"
    if key and any(details):
        if ((strength and strength.casefold() not in record.get("strengths", []))
                or (route and route.casefold() != record.get("route"))
                or (form and form.casefold() != record.get("form"))):
            product = "unsupported attributes"
        elif all(details):
            product = "matches selected attributes"
    return dict(name=name, ingredient=key, rxcui=record.get("rxcui"), drug_class=record.get("drug_class"),
                status=status, product=product, strength=strength, route=route, form=form, origin=origin)


def evidence(data, key, section):
    src = data["sources"][key]
    return dict(product=key, section=section, version=src["version"], set_id=src["set_id"],
                url="https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid="+src["set_id"])


def compare(a, b, data):
    x, y = a["ingredient"], b["ingredient"]
    result = dict(status="insufficient_information", severity=None, evidence=None, duplication=None,
                  category=None, explanation="No verified pair entry. Check other references.")
    if not x or not y:
        result.update(status="unrecognized_medication" if "unrecognized" in (a["status"], b["status"])
                      else "insufficient_information", explanation="Identity unresolved. Verify both ingredients.")
    elif x == y:
        result.update(duplication="duplicate_ingredient",
                      explanation="Same RxNorm ingredient. Reconcile overlapping entries and actual use.")
    else:
        if a["drug_class"] and a["drug_class"] == b["drug_class"]:
            result["duplication"] = "same_class"
        for row in data["pairs"]:
            if {x,y} == {row["anchor"],row["partner"]}:
                negative = row["category"] == "negative"
                if negative and any(m["product"] == "unsupported attributes" for m in (a,b)):
                    result["explanation"] = "Product mismatch. Study result withheld."
                    break
                prefix = "No documented interaction was identified in the checked references. " if negative else ""
                result.update(status="no_interaction_identified" if negative else "documented_interaction",
                              category=row["category"], explanation=prefix+row["explanation"],
                              evidence=evidence(data, row["anchor"], row["section"]))
                break
        if result["duplication"]:
            result["explanation"] += " Same class. Verify intent. Class overlap alone does not imply harm."
    return result


def context(chart, meds, data):
    keys = {m["ingredient"] for m in meds} - {None}
    conditions = {s.strip().casefold() for s in chart.conditions} if chart else set()
    warnings = ["Ingredient screening only. Product, dose, exposure and adherence require separate verification.",
                "Only selected conditions and exact ingredient allergies are checked. Cross-reactivity is unassessed."]
    findings = []
    def flag(kind, name, section, explanation):
        findings.append(dict(kind=kind, ingredient=name, explanation=explanation,
                             evidence=evidence(data,name,section) if section else None))
    if not chart:
        warnings.append("No synthetic safety chart. Current medicines, allergies, diagnoses and labs unknown.")
        return findings, warnings
    if not conditions:
        warnings.append("No documented conditions available.")
    if not chart.allergies:
        warnings.append("Allergy history missing or unconfirmed.")
    for allergy in chart.allergies:
        name = normalize(allergy, data)["ingredient"]
        if name in keys:
            flag("allergy_match",name,None,"Chart allergen matches the RxNorm ingredient. Verify reaction.")
        elif not name:
            warnings.append("An allergy term could not be resolved.")
    for name, condition, kind, section, reason in [
        ("amlodipine","severe aortic stenosis","precaution","5.1","Symptomatic hypotension concern."),
        ("atorvastatin","acute liver failure","contraindication","4","Label contraindication."),
        ("atorvastatin","decompensated cirrhosis","contraindication","4","Label contraindication."),
        ("spironolactone","hyperkalemia","contraindication","4","Label contraindication."),
        ("spironolactone","addison's disease","contraindication","4","Label contraindication.")]:
        if name in keys and condition in conditions:
            flag(kind,name,section,condition.capitalize()+". "+reason)
    if {"losartan","aliskiren"} <= keys and conditions & {"diabetes","type 1 diabetes","type 2 diabetes"}:
        flag("contraindication","losartan","4","Diabetes documented with concurrent aliskiren in this scenario.")
    if "metformin" in keys:
        if conditions & {"ckd","chronic kidney disease"}:
            flag("precaution","metformin","5.1","Recorded kidney disease. Verify renal function and timing.")
        series = sorted((o for o in chart.observations if o.code=="egfr"),key=lambda o:o.measured)
        state = quality(series, chart.as_of)
        if state in ("single","serial"):
            point = series[-1]
            summary = f"Snapshot eGFR {point.value:g} {point.unit} on {point.measured}."
            if len(series)>1:
                summary += f" Prior value {series[-2].value:g} on {series[-2].measured}."
            if point.value < 30:
                flag("contraindication","metformin","4",summary+" Below the label threshold of 30. Verify measurement.")
            else:
                flag("monitoring","metformin","5.1",summary+" Review renal status. Historical values do not establish current function.")
        else:
            warnings.append(f"eGFR {state}. Renal threshold check withheld.")
    if any(m.started is None and (m.stopped is None or m.stopped >= chart.as_of) for m in chart.medications):
        warnings.append("An exposure start date is missing.")
    return findings, list(dict.fromkeys(warnings))


def screen(chart, additions, today=None):
    data = reference(today)
    courses = [m for m in chart.medications if m.stopped is None or m.stopped >= chart.as_of] if chart else []
    if len(courses)+len(additions)>LIMIT:
        raise ValueError("Screen limited to 12 entries including recorded courses.")
    meds = [normalize(m.recorded_name,data,m.strength,m.route,m.formulation,"chart") for m in courses]
    meds.extend(normalize(m.name,data,m.strength,m.route,m.form) for m in additions)
    findings, warnings = context(chart, meds, data)
    if len(meds)<2:
        warnings.append("Two entries required for a pair check.")
    if any(m["status"]!="resolved" for m in meds):
        warnings.append("Unresolved entries limit pair and patient checks.")
    return dict(version=data["version"], rxnorm=data["rxnorm"], as_of=str(chart.as_of) if chart else None,
                medications=meds, context=findings, warnings=warnings, notice=NOTICE,
                pairs=[dict(left=i,right=j,**compare(meds[i],meds[j],data))
                       for i,j in combinations(range(len(meds)),2)])
