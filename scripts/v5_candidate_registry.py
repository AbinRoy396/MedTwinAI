"""Index historical candidate evidence without turning development results into releases."""
import argparse
from hashlib import file_digest
import json
import re
from pathlib import Path, PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
EVAL=ROOT/"ai/evaluation"


def read(path):
    return json.loads((EVAL/path).read_text(encoding="utf-8"))


def build():
    rows=[]
    def add(name,parents,receipt,*,artifact_sha256=None,artifact=None,threshold=None,training=None,
            algorithm=None,source=None,decision="hold",scope="development"):
        if not parents or any(not 1<=parent<=28 for parent in parents):
            raise ValueError("Invalid candidate lineage")
        rows.append(dict(name=name,parents=parents,receipt="ai/evaluation/"+receipt,
                         artifact=PureWindowsPath(artifact).name if artifact else None,
                         artifact_sha256=artifact_sha256,threshold=threshold,training=training,
                         algorithm=algorithm,
                         source_sha256=source if isinstance(source,str) and re.fullmatch(r"[0-9a-f]{64}",source) else None,
                         decision=decision,scope=scope,
                         clinical=False,served=False,comparability="Only within the source protocol"))
    historical={row["name"]:row["parents"] for row in read("v165/candidates.json")}
    for task,record in read("v164/recovery.json").items():
        variants=[record]+([record["balanced_experiment"]] if "balanced_experiment" in record else [])
        for v in variants:
            name=PureWindowsPath(v["artifact"]).name
            add(name,historical[name],"v164/recovery.json",
                artifact=v["artifact"],artifact_sha256=v["sha256"],threshold=v["development"]["threshold"],
                training="scripts/v164.py",
                algorithm=("HistGradientBoostingClassifier" if task=="hgb" else
                           "LogisticRegression(class_weight=balanced)" if "balanced" in name else
                           "LogisticRegression(C=0.1)"),
                source=v.get("source_sha256",record.get("source_sha256")))
    for task,v in read("v17/experiments.json")["development"].items():
        add(PureWindowsPath(v["artifact"]).name,v["parent"],"v17/experiments.json",artifact=v["artifact"],
            artifact_sha256=v["sha256"],threshold=v["metrics"].get("threshold"),
            training="scripts/v17_recovery.py",algorithm=v["final"],source=v["dataset"])
    for name,v in read("v21/candidates.json").items():
        add("v21:"+name,[v["parent"]],"v21/candidates.json",artifact_sha256=v["weights"],
            threshold=v["threshold"],training="scripts/v170_nested.py" if name in
            ("ckd","diabetes","liver","heart") else None,algorithm=v["estimator"],
            source=v["source"],decision="historical acceptance" if v["acceptance"] else "rejected")
    v=read("v168/candidate_decision.json")
    add("v168:"+v["task"],[v["parent"]],"v168/candidate_decision.json",decision=v["status"],scope=v["scope"])
    parents={"ckd":1,"diabetes":4,"heart":9,"liver":10,"ecg":26,"image":25,"sepsis":27,"stroke":28}
    for task,parent in parents.items():
        receipt=f"v31/candidates/{task}.json"
        read(receipt)
        add("v31:"+task,[parent],receipt,decision="development study only")
    v=read("v5/candidate.json")
    add("v5:diabetes-refit",[4],"v5/candidate.json",artifact="diabetes.joblib",artifact_sha256=v["sha256"],
        threshold=v["cutoff"],training="scripts/v5_candidate.py",source=v["source"])
    v=read("v5/cxr_spatial_candidate.json")
    add("v5:cxr-spatial",[25],"v5/cxr_spatial_candidate.json",artifact="cxr_spatial_candidate.pt",
        artifact_sha256=v["candidate_sha256"],threshold=.5,training="scripts/v5_cxr_spatial_candidate.py",source=v["source"],decision="rejected")
    if len({row["name"] for row in rows})!=len(rows):
        raise ValueError("Duplicate candidate name")
    return rows


def verify_candidates(rows, roots):
    results=[]
    for row in rows:
        state="no binary locator recorded"
        if row["artifact"] and row["artifact_sha256"]:
            locations=[root/row["artifact"] for root in roots]
            matches=[p for p in locations if p.is_file() and not p.is_symlink() and p.resolve().parent in roots]
            if len(matches)>1:
                raise ValueError("Ambiguous candidate artifact")
            state="not present in supplied roots"
            if matches:
                with matches[0].open("rb") as handle:
                    state="verified" if file_digest(handle,"sha256").hexdigest()==row["artifact_sha256"] else "mismatch"
        results.append(dict(name=row["name"],status=state))
    return results


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true")
    parser.add_argument("--artifact-root",type=Path,action="append",default=[])
    parser.add_argument("--receipt",type=Path)
    args=parser.parse_args()
    rows=build()
    output=EVAL/"v5/candidate_registry.json"
    if args.write:
        output.write_text(json.dumps(rows,indent=2)+"\n",encoding="utf8")
    elif read("v5/candidate_registry.json")!=rows:
        raise ValueError("Candidate registry drift")
    if args.receipt:
        results=verify_candidates(rows,[p.resolve(strict=True) for p in args.artifact_root])
        with args.receipt.open("x",encoding="utf8") as out:
            json.dump(results,out,indent=2)
    print(f"{len(rows)} candidate evidence entries; none served")
