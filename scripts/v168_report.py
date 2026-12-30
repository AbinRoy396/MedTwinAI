"""Build the original table without assigning candidate scores to parents."""
from pathlib import Path
import json
from scripts.v167_policy import assess

BASE = Path(__file__).resolve().parents[1]
OUT = BASE/"ai/evaluation/v168"
MISSING = {6,7,12,13,14,15,17,18}
ACTIONS = [
    "External CKD panel", "Obtain kidney subject keys", "Secure labeled training images",
    "Separate Pima panel", "Obtain Pima subject keys", "Recover five-label training IDs",
    "Link same encounter", "Link Cleveland and Hungary patients", "New keyed cardiac site",
    "Verify ILPD labs and targets", "Improve recall on development data", "Adjudicate exposures and controls",
    "Grade co-exposures", "Link treatment and follow-up", "Collect ten presentation fields",
    "Recover image subject keys", "Adjudicate onset and risk sets", "Follow stroke-free cohort",
    "Refit without full-data imputation", "Reduce missed events and alarms", "Reduce historical false positives",
    "Obtain kidney subject keys", "Verify repeated profiles", "Obtain ILPD keys",
    "Independent radiograph panel", "Validate noise and misses", "Reduce hourly false alarms",
    "Reduce missed historical cases"]


def load(k):
    return json.loads((OUT/(k+".json")).read_text(encoding="utf8"))


def ecg_status(panel):
    lock=load("ecg_lock")
    clean=panel["conditions"]["clean"]
    if (panel["lock"]!=lock or lock["weights"]!=load("../v166/ecg_robustness")["model"]
        or panel["subject_overlap"]!=0 or panel["waveform_overlap"]!=0
        or panel["subjects"]!=lock["requested"] or panel["digest"]!=
        "576b32b14ae3b78a02d1902b09290d02fc799cd58ba22daf582c48f88283f2fb"):
        return "BLOCKED"
    for name,n in (("raw",panel["subjects"]),("screened",clean["retained"])):
        m=clean[name]
        if not m or m["sample_count"]!=n or m["threshold"]!=lock["threshold"]:
            return "BLOCKED"
        if assess(26,m):
            return "FAIL"
    return "PASS"


def build():
    rows=load("fresh_evaluation_results")
    checks=load("artifact_checksums")
    sites=load("exposed_sites")
    survey=load("prior_stroke")["panels"]
    ecg=load("new_ecg")
    confirm=load("confirmation")
    choices=load("replacement_experiments")
    thresholds=load("development_thresholds")
    old=load("../v167/decisions")
    result={}
    for i in range(1,29):
        k=str(i)
        r=rows[k]
        if (checks[r["model_id"]]!=[r["sha256"]]*2 or not r["loaded"]
            or old[k]["sha256"]!=r["sha256"]):
            raise ValueError("Changed original")
        panels=[]
        if i in (9,19):
            panels=[("UCI45 "+name,sites[name][k],None,False) for name in ("switzerland","va")]
        elif i not in MISSING:
            split=r["checks"].get("subject_overlap")==0 and bool(r["subjects"])
            panels.append((r["dataset"],r["metrics"],r["subjects"],split))
        if i in (21,28):
            panels.append(("NHANES 2007-08",survey[k]["all"],5689,False))
        if i==26:
            panels.append(("PTB-XL 1.0.3 new",ecg["conditions"]["clean"]["phase22"],
                           ecg["subjects"],ecg["subject_overlap"]==ecg["waveform_overlap"]==0))
        failures={name:assess(i,m) for name,m,_,_ in panels}
        verified=any(p[3] for p in panels)
        passed=bool(panels) and all(p[3] for p in panels) and not any(failures.values())
        status="PASS" if passed else "FAIL" if any(failures.values()) else "BLOCKED"
        replacement="No"
        if i in (1,4,10):
            trial=choices[{1:"ckd",4:"diabetes",10:"liver"}[i]]
            replacement="Yes, "+("development fail" if assess(i,trial["development"][trial["selected"]]) else "external data required")
        if i in (9,19):
            replacement="Yes, failed site replay"
        if i in (21,28):
            replacement="Yes, failed history screen"
        if k in thresholds:
            replacement="Threshold only, "+("development fail" if assess(i,thresholds[k]["development"]) else "unconfirmed")
        if i==26:
            replacement="Yes, binary research "+ecg_status(confirm)
        result[k]=dict(model=r["model_id"],sha256=r["sha256"],task={19:"Cleveland heart classification",
            26:"binary ECG abnormality",6:"five-output ECG",25:"pneumonia image"}.get(i,r["task"]),
            inference="metrics" in r,verified=verified,accepted=passed,status=status,
            replacement=replacement,next=ACTIONS[i-1],failures=failures,missing=r.get("reason"),
            panels=[dict(dataset=name,subjects=n,verified=split,
                **{field:m[field] for field in ("sample_count","accuracy","sensitivity","specificity",
                "auroc","auprc","fp","fn")}) for name,m,n,split in panels])
    return result


def run():
    result=build()
    (OUT/"decisions.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    panel=load("confirmation")
    record=dict(parent=26,task=panel["lock"]["task"],status=ecg_status(panel),
                scope="PTB-XL subject-separated confirmation only",clinical_approval=False,
                evidence="confirmation.json", freeze="bb5987a", digest=panel["digest"])
    (OUT/"candidate_decision.json").write_text(json.dumps(record,indent=2)+"\n")
    lines=["# v1.6.8 original model decisions","",
        "Metrics are fractions in panel order. N counts observations. Patients are keyed subjects or survey respondents. Verified indicates at least one subject-separated benchmark, never a guarantee of external validity. See [audit](V168_VALIDATION_AUDIT.md) for scope and [panel decisions](../ai/evaluation/v168/decisions.json) for separate flags. A dash means unavailable. CXR macro metrics cover seven labels.","",
        "|#|Original|SHA-256|Task|Source|N|Patients|Accuracy|Sensitivity|Specificity|AUROC|AUPRC|Verified|Accepted|Status|Replacement|Next|",
        "|"+"---|"*17]
    for k,r in result.items():
        def cell(key):
            vals=[p[key] for p in r["panels"]]
            return "<br>".join("-" if x is None else f"{x:.4f}" if isinstance(x,float) else str(x) for x in vals) or "-"
        cells=[k,r["model"],r["sha256"],r["task"]]+[cell(f) for f in
            ("dataset","sample_count","subjects","accuracy","sensitivity","specificity","auroc","auprc")]
        cells+=["Yes" if r[key] else "No" for key in ("verified","accepted")]
        lines.append("|"+"|".join(cells+[r["status"],r["replacement"],r["next"]])+"|")
    (BASE/"docs/V168_ALL_28_MODELS.md").write_text("\n".join(lines)+"\n",encoding="utf8")


if __name__=="__main__":
    run()
