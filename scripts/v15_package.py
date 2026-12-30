"""Publish only audited numeric parameters and aggregates, never input or prediction rows."""
import json
from hashlib import sha256
from pathlib import Path
import sys
from scripts.v15_fetch import outside

ROOT=Path(__file__).resolve().parents[1]
TASKS={
    "stroke":("CDC NHANES 2015–16 · internal holdout",
              "Survey-time classification of ever reporting stroke (MCQ160F). No future horizon.",
              "Only 46 test positives. Self-report, unweighted, no external validation. 407 false positives."),
    "sepsis":("PhysioNet Challenge 2019 v1.0.0 · hospital B",
              "First shifted challenge flag in the next 12 hours after six unflagged ICU hours.",
              "Only seven test events. Four missed, 237 false alerts. Requires retrospective follow-up. No bedside use.")
}


def package(root):
    path=ROOT/"ai/models/registry.json"
    registry=json.loads(path.read_text(encoding="utf8"))
    entries={}
    for key,(dataset,target,limitations) in TASKS.items():
        data=(root/key/"model.json").read_bytes()
        model=json.loads(data)
        report=(root/key/"report.json").read_bytes()
        artifact=sha256(data).hexdigest()
        if json.loads(report)["model_sha256"]!=artifact:
            raise ValueError("Unverified model")
        dest=ROOT/"ai/v15"
        dest.mkdir(exist_ok=True)
        for name,raw in [(key,data),(key+"_report",report)]:
            file=dest/(name+".json")
            if file.exists() and file.read_bytes().replace(b"\r\n",b"\n")!=raw:
                raise ValueError("Do not overwrite a released artifact")
            if not file.exists():
                file.write_bytes(raw)
        entries[key]=dict(dataset=dataset,target=target,limitations=limitations,status="research_evaluated",
            deployment="assigned synthetic reviewers only",training_date=model["trained"],
            version=model["version"],threshold=model["threshold"],features=model["features"],
            config="training medians, missing flags, scaling, L2 logistic regression C="+str(model["C"]),
            unsupported="real patient use, other units, future prognosis, clinical alarms",
            sha256=artifact,report_sha256=sha256(report).hexdigest(),test=json.loads(report)["test"],
            report="docs/V15_"+key.upper()+"_EVALUATION.md")
    if "research_v15" in registry and registry["research_v15"]!=entries:
        raise ValueError("Registry drift")
    if "research_v15" not in registry:
        original=path.read_text(encoding="utf8").rstrip()
        assert original.endswith("}")
        path.write_text(original[:-1].rstrip()+',\n  "research_v15": '+
                        json.dumps(entries,indent=2,ensure_ascii=True).replace("\n","\n  ")+'\n}\n',encoding="utf8")


if __name__=="__main__":
    package(outside(sys.argv[1]))
