"""Derive decisions only from versioned public evidence. No production registry writes."""
import json
from pathlib import Path
from scripts.v167_policy import assess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "ai/evaluation/v167"


def read(name):
    return json.loads((OUT / (name + ".json")).read_text(encoding="utf8"))


def decisions():
    rows = read("fresh_evaluation_results")
    old = read("../v166/fresh_model_results")
    sites = read("external_validation")
    surveys = read("prior_stroke")["panels"]
    if set(rows) != {str(i) for i in range(1,29)} or set(sites) != {"switzerland","va"}:
        raise ValueError("Incomplete registry")
    result = {}
    for key, row in rows.items():
        i = int(key)
        if (not row["loaded"] or row["sha256"] != row["expected"]
                or row["sha256"] != old[key]["sha256"] or row["model_id"] != old[key]["model_id"]):
            raise ValueError("Unverified original")
        panels = {}
        if i in (9,19):
            for name, site in sites.items():
                if site["feature_overlap"] != 0:
                    raise ValueError("Contaminated heart panel")
                panels["UCI45 " + name] = site[key]
        elif i != 6 and "metrics" in row:
            if row["checks"].get("train_matches") or row["checks"].get("full_medians_match"):
                raise ValueError("Contamination")
            panels[row["dataset"]] = row["metrics"]
        if i in (21,28):
            panels["NHANES 2009-10"] = surveys[key]["all"]
        failures = {name:assess(i,m) for name,m in panels.items()}
        checks = row.get("checks",{})
        separated = checks.get("subject_overlap") == 0 and row.get("subjects") and len(panels)==1
        if i in (9,19):
            separated = False
        if not panels:
            reason = row["reason"]
            status = "BLOCKED" if reason else "NOT EVALUATED"
        elif any(failures.values()):
            status = "FAIL"
            reason = ", ".join(sorted({f.split("/")[-1] for fs in failures.values() for f in fs}))
        elif not separated or checks.get("test_duplicates"):
            status, reason = "BLOCKED", "Verify patient IDs and deduplicate"
        else:
            status, reason = "PASS", "Subject-separated research screen only"
        result[key] = dict(model=row["model_id"], sha256=row["sha256"],
            historical=old[key]["status"], status=status, reason=reason, failures=failures,
            subject_split_replay=bool(checks.get("subject_overlap")==0 and panels and i!=6),
            panels={k:{"n":m["sample_count"],"accuracy":m["accuracy"]} for k,m in panels.items()})
    return result


def run():
    result = decisions()
    (OUT/"decisions.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    lines = ["# v1.6.7 original model reassessment", "",
        "Old is the archived v1.6.6 decision. Every listed score is newly computed. See [criteria and commands](V167_AUDIT.md), [full metrics](../ai/evaluation/v167/fresh_evaluation_results.json), [heart sites](../ai/evaluation/v167/external_validation.json) and [survey](../ai/evaluation/v167/prior_stroke.json). Excludes leaked Cleveland tests and the five-output ECG probe. Counts are observations. CXR accuracy is macro label accuracy.", "",
        "|#|Original|SHA-256|Dataset / n / accuracy|Old|Decision|Reason|",
        "|---|---|---|---|---|---|---|"]
    for k,r in result.items():
        entries = "<br>".join(f"{name} / {m['n']} / {m['accuracy']:.2%}"
            for name,m in r["panels"].items()) or "Unavailable"
        lines.append(f"|{k}|{r['model']}|{r['sha256']}|{entries}|{r['historical']}|{r['status']}|{r['reason']}|")
    (ROOT/"docs/V167_ALL_28_MODELS.md").write_text("\n".join(lines)+"\n", encoding="utf8")


if __name__ == "__main__":
    run()
