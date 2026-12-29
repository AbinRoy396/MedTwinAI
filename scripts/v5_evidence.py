"""Compile V5 aggregates from local receipts. Default mode checks tracked evidence only."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path, PureWindowsPath
import re
from scripts.v39_evidence import audit, require
from scripts.v167_policy import assess

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"ai/evaluation/v5"


def read(key):
    return json.loads((OUT/(key+".json")).read_text(encoding="utf8"))


def test_receipts(path):
    def summary(name):
        raw=(path/(name+".log")).read_bytes()
        data=raw.decode("utf16" if raw.startswith(b"\xff\xfe") else "utf8")
        match=re.search(r"(\d+) passed(?:, (\d+) skipped)?(?:, (\d+) warnings)? in ([\d.]+)s",data)
        require(match is not None and "FAILED " not in data,name)
        reasons=Counter()
        for n,why in re.findall(r"SKIPPED \[(\d+)\] .*?:\d+: (.*)",data):
            reasons[why.strip()]+=int(n)
        if name=="tests-final":
            require(sum(reasons.values())==int(match[2]),"skip count")
        return dict(passed=int(match[1]),skipped=int(match[2] or 0),warnings=int(match[3] or 0),
                    seconds=float(match[4]),skip_reasons=reasons)
    coverage=json.loads((path/"coverage.json").read_text())
    totals=coverage["totals"]
    return dict(local=summary("tests-final"),optional=summary("optional"),clean=summary("clean"),
                coverage=totals,modules={Path(k).name:v["summary"] for k,v in coverage["files"].items()
                if "research_" in k or "safety_rules" in k or "twin_simulation" in k})


def registry():
    result=read("../v4/registry")
    replay=read("original_replay")
    prior_probes=read("../v31/probes")
    require(set(replay)==set(prior_probes)==set(map(str,range(1,29))),"replay coverage")
    pins=json.loads((ROOT/"scripts/v163_pins.json").read_text())["models"]
    require(len(pins)==len(result)==28,"original inventory")
    medication={x["id"]: x for x in read("medication_replay")["checks"]}
    require(set(medication)=={12,13,14},"medication replay")
    for old,r,pin in zip(read("../v31/audit"),result,pins,strict=True):
        require(old["sha256"]==r["sha256"],"identity")
        require(pin["model_id"]==r["name"],"artifact identity")
        require(pin["expected"]==r["sha256"],"original pinned digest")
        location=PureWindowsPath(pin["artifact"])
        if location.is_absolute():
            r["artifact"]=location.name
            r["artifact_location"]="operator research artifact root"
        else:
            require(".." not in location.parts,"artifact path")
            r["artifact"]=location.as_posix()
            r["artifact_location"]="repository"
        r["dataset_sha256"]=pin["dataset_sha256"]
        r["contract_evidence"]="ai/evaluation/v31/audit.json"
        r["fitted_class_order_recorded"]=bool(old["fitted_labels"])
        r["replacement_decision"]="retain historical restrictions"
        fresh=replay[str(r["id"])]
        require(fresh["synthetic_only"] is True and fresh["repeated"] is True and
                len(fresh["max_absolute_output_change"])==len(prior_probes[str(r["id"])]["max_absolute_output_change"]),
                "synthetic replay")
        r["current_synthetic_replay"]="passed"
        r["synthetic_replay_evidence"]="ai/evaluation/v5/original_replay.json"
        r["replay_agrees_with_historical_probe"]=fresh==prior_probes[str(r["id"])]
        for field in ("preprocessing","horizon","modality","fitted_labels","operating_point_verified",
                      "training_exclusion_proven","historical_metrics"):
            r[field]=old[field]
        r["availability"]="withheld" if r["technical"]!="PASS" else "historical research replay only"
        served={2:"chronic-kidney-disease",5:"diabetes",8:"heart-disease",11:"liver-disease",
                16:"pneumonia",17:"sepsis",18:"stroke-risk"}
        i=r["id"]
        if i in served:
            r["operational_classification"]="application-supported"
            r["served_endpoint"]="/predict/"+served[i]
            r["application_explanation"]="/explain"
            r["bounded_batch_supported"]=True
        elif r["technical"]=="BLOCKED":
            r["operational_classification"]="technically blocked"
        elif i in (3,6,7):
            r["operational_classification"]="withheld"
        elif i>=20:
            r["operational_classification"]="offline research-only"
        else:
            r["operational_classification"]="archived"
        r["new_explanation_evidence"]={
            4:"ai/evaluation/v5/refit_explanation.json (separate development candidate)",
            16:"ai/evaluation/v5/pixel_explanation.json",
            25:"ai/evaluation/v5/attribution.json (exposed original checkpoint)",
        }.get(r["id"])
        if r["id"] in medication:
            check=medication[r["id"]]
            require(check["sha256"]==r["sha256"] and check["synthetic_rows"]==3 and
                    check["adapter"]==("withheld" if r["id"]==13 else "mapped"),"adapter")
            r["offline_adapter"]=check["adapter"]
    return result


def compile_results():
    results={}
    for key,item in {**{k:read(k) for k in ("ckd","liver","stroke","diabetes")},**read("sites")}.items():
        d=item["decisions"]
        p=item["probability_at_half"]
        model={"ckd":1,"diabetes":4,"stroke":21,"liver":10}.get(key,9)
        tn,fp,fn,tp=d["confusion_tn_fp_fn_tp"]
        require(sum([tn,fp,fn,tp])==d["n"]==p["n"] and d["fn"]==fn and d["fp"]==fp,key)
        require(d["sensitivity"]==tp/(tp+fn) and d["specificity"]==tn/(tn+fp),key)
        values={**{k:d[k] for k in ("n","accuracy","balanced_accuracy","sensitivity","specificity",
                                   "precision","f1","fp","fn")},
                **{k:p[k] for k in ("auroc","auprc","brier","ece_10_bins","prevalence")}}
        require(item["failures"]==assess(model,values),key)
        results[key]=dict(**values,screen_failures=item["failures"],independent=False)
    refit=read("refit_explanation")
    require(refit["sha256"]==read("candidate")["sha256"] and refit["repeat_equal"] is True
            and refit["max_error"]<1e-9 and refit["n"]==576,"refit replay")
    return dict(tabular=results,candidate=read("candidate"),forecast=read("forecast"),
                completion={k:read(k) for k in ("forecast_stress","refit_explanation","attribution","medication_replay")},
                five_batches={k:read(k) for k in ("forecast_adaptive","site_transfer","grouped_stack")},
                engineering_followup={k:read(k) for k in ("forecast_cqr","pixel_explanation","lazy_benchmark")},
                local_engineering={k:read(k) for k in ("diabetes_missingness","forecast_shift_mix","release_batch_benchmark","release_batch_memory","ecg_gain")},
                completion_recovery={k:read(k) for k in ("state_space","prior_stroke_cost","image_resolution","cxr_spatial_candidate","queue_benchmark","remaining_research")},
                alert_policy={k:v for k,v in read("sepsis").items() if k!="hourly"},
                stress={k:read("stress")[k]["flips"] for k in ("cxr_gamma2","ecg_channel_swap")})


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--receipts",type=Path)
    parser.add_argument("--candidate",type=Path)
    args=parser.parse_args()
    audit()
    artifacts=dict(model_registry=registry(),experiment_results=compile_results())
    if args.receipts:
        artifacts["test_summary"]=test_receipts(args.receipts)
        for name,result in artifacts.items():
            with (OUT/(name+".json")).open("x") as out:
                json.dump(result,out,indent=2,allow_nan=False)
    for name,result in artifacts.items():
        require(read(name)==result,name)
    if args.candidate:
        require(hashlib.sha256(args.candidate.read_bytes()).hexdigest()==read("candidate")["sha256"],"refit")
    phases=read("execution_state")
    require([r["id"] for r in phases]==list(range(1,61)),"phase count")
    for r in phases:
        require("\\" not in r["evidence"] and (ROOT/r["evidence"]).resolve().is_relative_to(ROOT),
                f"non-portable evidence path in phase {r['id']}")
        require(r["status"] in {"COMPLETED","PARTIAL","BLOCKED"} and r["criteria"].strip()
                and r["observed"].strip() and (ROOT/r["evidence"]).is_file(),"phase evidence")
        require(bool(r["remaining"])==(r["status"]!="COMPLETED"),"open work")
    blockers=read("blockers")
    require(blockers["current"]==[r for r in phases if r["remaining"]],"remaining phases")
    previous=read("../v4/execution_state")
    require(len(previous)==len(blockers["historical"])==90,"historical coverage")
    for old,new in zip(previous,blockers["historical"]):
        require(all(new[k]==v for k,v in old.items()),"historical record changed")
    local=read("test_summary")["local"]
    require(sum(local["skip_reasons"].values())==local["skipped"],"skips")
    print("V5 registry, experiment summaries and development gates match")


if __name__=="__main__":
    main()
