"""Conservative reassessment. Previously failed or blocked originals cannot inherit a pass."""
from pathlib import Path
import json
from scripts.v167_policy import assess
from scripts.v168_report import build as baseline

BASE=Path(__file__).resolve().parents[1]
OUT=BASE/"ai/evaluation/v169"


def load(key):
    return json.loads((OUT/(key+".json")).read_text(encoding="utf8"))


def build():
    rows=baseline()
    if rows!=load("../v168/decisions"):
        raise ValueError("baseline changed")
    fresh=load("fresh_evaluation_results")
    tests=load("prior_stroke")["panels"]
    for key,row in rows.items():
        f=fresh[key]
        if not f["loaded"] or f["sha256"]!=row["sha256"] or f["expected"]!=f["sha256"]:
            raise ValueError("identity")
        row["horizon"]={"20":"next 12h after 6h observation","27":"current hour, first 48h",
            "21":"historical","28":"historical","17":"undefined","18":"undefined"}.get(key,"static or unspecified")
        row["threshold"]=f.get("metrics",{}).get("threshold")
        row["site_holdout"]=key=="20"
        for panel in row["panels"]:
            panel["source_cycle"]="v168" if key in ("9","19") or panel["dataset"]!=f.get("dataset") else "v169 replay"
            if panel["source_cycle"]=="v169 replay":
                m=f["metrics"]
                if any(panel[k]!=m[k] for k in ("sample_count","accuracy","sensitivity","specificity","fp","fn")):
                    raise ValueError("operating point changed")
                row["failures"][panel["dataset"]]=assess(int(key),m)
        if key in tests:
            m=tests[key]["all"]
            row["panels"].append(dict(dataset="NHANES 2005-06",subjects=m["sample_count"],
                source_cycle="v169 new",verified=False,
                **{k:m[k] for k in ("sample_count","accuracy","sensitivity","specificity","auroc","auprc","fp","fn")}))
            row["failures"]["NHANES 2005-06"]=assess(int(key),m)
        if any(row["failures"].values()):
            row["status"]="FAIL"
        elif not row["verified"]:
            row["status"]="BLOCKED"
        else:
            raise ValueError("requires separate adjudication")
        row["replacement"]={
            "1":"HGB development only","3":"crop rejected","4":"HGB development only",
            "9":"site failure","10":"development failure","11":"development failure",
            "19":"site failure","20":"HGB rejected","21":"survey failure","23":"profile trial blocked",
            "25":"forest rejected","26":"binary PASS within PTB-XL","27":"HGB rejected",
            "28":"survey failure"}.get(key,"None accepted")
    return rows


def run():
    rows=build()
    (OUT/"decisions.json").write_text(json.dumps(rows,indent=2,allow_nan=False)+"\n")
    lines=["# v1.6.9 original model evidence","",
        "Panel order applies across columns. N counts observations, P counts keyed subjects or survey respondents. Verified indicates at least one subject-separated benchmark. CXR scores are macro means. See [audit](V169_VALIDATION_AUDIT.md) for previous panels, limitations and threshold policy.","",
        "|#|Original|SHA-256|Task|Source and cycle|N|P|Accuracy|Sensitivity|Specificity|AUROC|AUPRC|Verified|Decision|Replacement|Next action|",
        "|"+"---|"*16]
    for k,r in rows.items():
        def cell(key):
            vals=[p[key] for p in r["panels"]]
            return "<br>".join("-" if x is None else f"{x:.4f}" if isinstance(x,float) else str(x) for x in vals) or "-"
        source="<br>".join(p["dataset"]+" ("+p["source_cycle"]+")" for p in r["panels"]) or "-"
        cells=[k,r["model"],r["sha256"],r["task"],source]+[cell(f) for f in
            ("sample_count","subjects","accuracy","sensitivity","specificity","auroc","auprc")]
        lines.append("|"+"|".join(cells+["Yes" if r["verified"] else "No",r["status"],r["replacement"],r["next"]])+"|")
    (BASE/"docs/V169_ALL_28_MODELS.md").write_text("\n".join(lines)+"\n",encoding="utf8")


if __name__=="__main__":
    run()
