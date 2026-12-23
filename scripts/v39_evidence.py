"""Record only aggregate outputs, code and environment versions. No model deserialization."""
import hashlib
import json
from pathlib import Path
import platform
import sys
from importlib.metadata import version
from scripts.v33_audit import run, require, reconcile

ROOT=Path(__file__).resolve().parents[1]
A=ROOT/"ai/evaluation"
LEDGER=A/"v39"/"development.json"


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def hashes():
    files=[A/"v35/horizon.json",A/"v36/mortality.json",A/"v37/forecast.json",
           A/"v38/reliability.json",A/"v38/stability.json",A/"v33/decisions.json",
           A/"v24/transfer_lock.json",ROOT/"backend/app/research_state.py"]
    files+=list((ROOT/"scripts").glob("v3[4-8]_*.py"))
    files+=[ROOT/"scripts"/(n+".py") for n in ("v24_vindr","v25_transfer","v167_policy",
           "v170_stats","v32_stats","v31_gradient","evaluate_twin","phase19_imaging")]
    return {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
            for p in sorted(files)}


def audit():
    run()
    from scripts.v41_registry import check
    check()
    phases=read(A/"v4/execution_state.json")
    require([r["phase"] for r in phases]==list(range(1,91)),"phase coverage")
    for r in phases:
        require(r["evidence"] and all((ROOT/path).is_file() for path in r["evidence"]),"phase evidence")
    registry=read(A/"v4/registry.json")
    for old,new in zip(read(A/"v33/decisions.json"),registry,strict=True):
        require(all(old[k]==new[k] for k in old) and new["clinical"] is False,"registry drift")
    ledger=read(LEDGER)
    require(ledger["hashes"]==hashes() and ledger["authorized"] is False,"experiment drift")
    m=read(A/"v36/mortality.json")
    cohort=read(A/"v35/horizon.json")
    u=read(A/"v38/reliability.json")
    require(cohort==m["cohort"] and cohort["known"]+cohort["early_censored"]==cohort["n"],"censoring")
    require(sum(r["test"] for r in m["folds"])==cohort["known"],"fold sizes")
    for k in ["baseline","expanded"]:
        reconcile(m[k])
        require(m[k]["n"]==cohort["known"],"sample count")
    gate=m["paired"]["paired_ci"][0]>0 and m["expanded"]["brier"]<m["baseline"]["brier"] and u["coverage"]>=.9
    require(gate==m["follow_up"] and not gate,"decision")
    for pair in [("older","younger"),("sex0","sex1")]:
        require(sum(u["subgroups"][k]["n"] for k in pair)==cohort["known"],"subgroup")
    forecasts=read(A/"v37/forecast.json")
    require(set(forecasts)=={"30","60","90","180"} and all(
        r["n"]<=r["possible"] and r["mae"][2]>r["mae"][0] for r in forecasts.values()),"forecast evidence")
    print("V4 development hashes, cohort counts and decisions consistent")


if __name__=="__main__":
    if sys.argv[1:]==["--record"]:
        LEDGER.parent.mkdir(exist_ok=True)
        with LEDGER.open("x") as out:
            json.dump(dict(hashes=hashes(),authorized=False,python=platform.python_version(),
                      tabular={k:version(k) for k in ("numpy","scipy","pandas","scikit-learn")},
                      seeds=[360,361,362,370,380]),out,indent=2)
    audit()
