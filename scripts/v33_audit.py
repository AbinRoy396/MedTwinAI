"""Fail CI on inconsistent published denominators, status or operating points."""
import json
from pathlib import Path
from scripts.v32_audit import check, reconcile, require

ROOT=Path(__file__).resolve().parents[1]/"ai/evaluation/v33"


def read(key):
    return json.loads((ROOT/(key+".json")).read_text(encoding="utf8"))


def run():
    check()
    state=read("execution_state")
    require([r["phase"] for r in state]==list(range(1,24)), "checkpoint")
    for row in state:
        path=row["evidence"]
        require("\\" not in path and (ROOT.parents[2]/path).is_file(),f"missing or nonportable evidence {path}")
    original=read("../v31/audit")
    decisions=read("decisions")
    require(len(decisions)==len(original)==28,"coverage")
    for r,d in zip(original,decisions):
        require(all(d[k]==r[k] for k in ("id","sha256","technical","performance","independent"))
                and d["accepted"] is False, "decision drift")
    for name in ("diabetes","liver","stroke","ckd"):
        data=read(name)
        m=data["metrics"]
        reconcile(m)
        ref=read("../v32/"+name)["results"]["calibrated"]
        passed=data["paired"]["paired_ci"][0]>0 and m["brier"]<=ref["brier"] and m["fn"]<=ref["fn"]
        require(passed==data["follow_up"] and m["n"]==ref["n"],name)
    for site in read("heart")["sites"].values():
        reconcile(site)
    renal=read("eligible_rows")["857"]
    require(renal["rows"]==renal["duplicate_target"]==200 and not renal["eligible"],"renal leak")
    for key in ("background","panel"):
        reconcile(read("renal857")[key]["metrics"])
    ecg=read("ecg")
    for key in ("reference","selected"):
        reconcile(ecg[key])
    require(ecg["selected"]["n"]+ecg["withheld"]==ecg["reference"]["n"],"coverage")
    for key in ("clean","contrast"):
        for mode in ("before","after"):
            reconcile(read("image")[key][mode])
    print("V3.3 development decisions and aggregate denominators verified")


if __name__=="__main__":
    run()
