"""Public-only V3.1 evidence consistency check."""
import json
import math
import re
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree
from scripts.v3_audit import audit, require

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "ai/evaluation/v31"


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def check():
    audit()
    originals = read(A.parent / "v3/registry.json")
    probes = read(A / "probes.json")
    ui = read(ROOT / "frontend/app/probe-summary.json")
    reports = read(A / "audit.json")
    require(len(reports) == len(probes) == len(ui) == 28, "inventory size")
    for i, row in enumerate(reports, 1):
        k = str(i)
        r = originals[k]
        require(row["id"] == i and all(row[j] == v for j,v in r.items()), "audit drift")
        require(not row["accepted_replacement"] and probes[k]["synthetic_only"], "gate")
        require(ui[k] == dict(source=r["training_source"],next=r["next_evidence"],
                               unit=probes[k]["unit"],
                               width=len(probes[k]["max_absolute_output_change"])), "UI drift")
    shap = read(A / "synthetic_shapley.json")
    require(len(shap)==19 and all(0 <= x["reconstruction_error"] < 1e-12
                                  for x in shap.values()), "reconstruction")
    cycle = read(A / "survey.json")
    require(cycle["independent"] is False and cycle["person_linkage"] is None
            and cycle["key_overlap"]==0 and set(cycle["panels"])=={"21","28"}, "replication")
    for key, panels in cycle["panels"].items():
        all_rows = panels["all"]
        require(all_rows["n"]==cycle["eligible"] and
                all_rows["threshold"]==originals[key]["threshold"], "survey lock")
        for a,b in [("under60","older"),("sex1","sex2")]:
            for column in range(4):
                counts = [panels[m]["confusion_tn_fp_fn_tp"][column] for m in (a,b,"all")]
                require(sum(counts[:2])==counts[2], "subgroups")
        for m in panels.values():
            tn,fp,fn,tp = m["confusion_tn_fp_fn_tp"]
            require(tn+fp+fn+tp==m["n"] and math.isclose(m["accuracy"],(tn+tp)/m["n"]), "counts")
    edition = ROOT / "docs/v31"
    with ZipFile(edition/"defense.pptx") as deck:
        for i in range(1,21):
            node=ElementTree.fromstring(deck.read(f"ppt/notesSlides/notesSlide{i}.xml"))
            require(len("".join(node.itertext()).strip()) > 100, "speaker notes")
    require(len(list(edition.glob("*.png")))==27,"browser screenshots")
    require(len(re.findall(r"^\d+\. \*\*", (edition/"VIVA.md").read_text(encoding="utf8"),re.M))>=110,"answers")
    tasks=read(A/"execution_state.json")
    require([x["id"] for x in tasks]==[f"W{i}" for i in range(1,21)], "workstreams")
    require({x["phase"] for x in tasks}=={3,8,9,10,11,12,16,17,19,22,32},"phase mapping")
    print("V3.1 public inventory, outputs, cohorts and deliverables consistent")


if __name__=="__main__":
    check()
