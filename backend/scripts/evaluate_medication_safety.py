"""Reference concordance. No fitting, network, patient data or outcome inference."""
import argparse
from datetime import date
from collections import Counter, defaultdict
import json
from math import sqrt
from pathlib import Path

from app.safety_chart import Chart
from app.safety_rules import evaluate, ingredient

ROOT = Path(__file__).resolve().parents[1]
BENCHMARK = ROOT / "benchmarks/medication_v14.json"


def cases():
    data = json.loads(BENCHMARK.read_text())
    seen, ids, splits = set(), set(), {}
    for row in data["cases"]:
        meds = row["medications"]
        key = (row["task"], tuple(sorted(m["identifier"] for m in meds)),
               row.get("condition"), row.get("term"))
        if row["case_id"] in ids or key in seen:
            raise ValueError("Duplicate or contradictory case")
        seen.add(key)
        ids.add(row["case_id"])
        if row["evidence_source"] == "DailyMed":
            source = data["sources"][meds[0]["ingredient"]]
            if (row["evidence_reference"], row["evidence_version"]) != (source["set_id"], source["version"]):
                raise ValueError("Evidence mismatch")
            if splits.setdefault(source["set_id"], row["split"]) != row["split"]:
                raise ValueError("Source crosses partitions")
    return data["cases"]


def score(rows):
    counts = Counter((y, p) for y, p in rows)
    tp, fn, ap, fp, tn, an = [counts[y, p] for y in ("positive", "negative")
                              for p in ("positive", "negative", "abstain")]
    n = len(rows)
    def ratio(x, total):
        return x/total if total else None
    def wilson(x, total):
        if not total:
            return None
        z = 1.96
        mid = (x + z*z/2)/(total+z*z)
        radius = z*sqrt(x*(1-x/total)+z*z/4)/(total+z*z)
        return [mid-radius, mid+radius]
    pos, neg = tp+fn+ap, tn+fp+an
    return dict(n=n, matrix=[[tp, fn, ap], [fp, tn, an]], missed=fn+ap,
                accuracy=ratio(tp+tn, n), conditional_accuracy=ratio(tp+tn, n-ap-an),
                precision=ratio(tp, tp+fp), sensitivity=ratio(tp, pos), specificity=ratio(tn, neg),
                f1=ratio(2*tp, 2*tp+fp+fn+ap), false_negative_rate=ratio(fn+ap, pos),
                false_positive_rate=ratio(fp, neg), coverage=ratio(n-ap-an, n),
                abstention=ratio(ap+an, n), accuracy_ci=wilson(tp+tn, n),
                sensitivity_ci=wilson(tp, pos), specificity_ci=wilson(tn, neg))


def predict(row, engine):
    names = [m["ingredient"] for m in row["medications"]]
    task = row["task"]
    if task == "normalize":
        names = [row["term"]]
    if task == "duplicate":
        names[-1] = row["term"]
    chart = Chart(synthetic=True, as_of="2026-12-15", observations=[], allergies=[], symptoms=[],
                  conditions=[row["condition"]] if "condition" in row else [],
                  medications=[dict(recorded_name=name) for name in names])
    if engine == "baseline":
        if task == "normalize":
            return ingredient(names[0]) or "unrecognized"
        flags = {item.alert_type for item in evaluate(chart)}
        if task == "ddi":
            return "positive" if flags & {"interaction", "contraindication"} else "abstain"
        if task == "duplicate":
            return "duplicate_ingredient" if "duplicate_ingredient" in flags else "abstain"
        return ("contraindication" if "contraindication" in flags else
                "precaution" if "cardiovascular_precaution" in flags else "abstain")
    from app.medication_screen import screen
    result = screen(chart, [], today=date(2026,12,15))
    if task == "normalize":
        med = result["medications"][0]
        return med["ingredient"] or med["status"]
    if task == "context":
        return next((f["kind"] for f in result["context"] if f["kind"] in
                     ("precaution", "contraindication")), "abstain")
    pair = result["pairs"][0]
    if task == "duplicate":
        return pair["duplication"]
    return {"documented_interaction":"positive", "no_interaction_identified":"negative"}.get(
        pair["status"], "abstain")


def run(engine):
    rows = cases()
    dev = {m["identifier"] for r in rows if r["split"] == "development" and r["task"] == "ddi"
           for m in r["medications"]}
    results = {}
    for split in ("development", "held_out"):
        groups = defaultdict(list)
        other, outputs, missed = defaultdict(list), {}, []
        for row in rows:
            if row["split"] != split:
                continue
            y = row["reference_label"]
            p = predict(row, engine)
            outputs[row["case_id"]] = p
            if row["task"] != "ddi":
                other[row["task"]].append(y == p)
                continue
            if y == "positive" and p != y:
                missed.append(row["case_id"])
            meds = row["medications"]
            anchor = meds[0]["ingredient"]
            family = {"amlodipine":"CCB", "metformin":"biguanide", "atorvastatin":"statin",
                      "losartan":"ARB", "spironolactone":"MRA", "clarithromycin":"macrolide"}[anchor]
            novelty = "seen" if all(m["identifier"] in dev for m in meds) else "new ingredient"
            for group in ("all", "source/"+anchor, "class/"+family, "category/"+row["category"], novelty):
                groups[group].append((y, p))
        results[split] = dict(ddi={k:score(v) for k,v in groups.items()},
                              secondary={k:[sum(v),len(v)] for k,v in other.items()},
                              missed=missed, predictions=outputs)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("engine", choices=["baseline", "v14"])
    print(json.dumps(run(parser.parse_args().engine), indent=2, sort_keys=True))
