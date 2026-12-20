"""Read-only edition checks. Use --originals only on the artifact host."""
import argparse
import csv
import hashlib
import json
import math
import re
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree

from scripts.v3_registry import BASE, OUT, build


def require(ok, label):
    if not ok:
        raise ValueError(label)


def audit(originals=False):
    rows = build()
    require(rows == json.loads((OUT / "registry.json").read_text()), "registry")
    ui = json.loads((BASE / "frontend/app/research-inventory.json").read_text())
    with (OUT / "registry.csv").open(newline="", encoding="utf8") as f:
        exported = list(csv.DictReader(f))
    pins = json.loads((BASE / "scripts/v163_pins.json").read_text())["models"]
    require(len(rows) == len(ui) == len(exported) == len(pins) == 28, "count")
    for i, (item, record, pin) in enumerate(zip(ui, exported, pins), 1):
        r = rows[str(i)]
        require(item["id"] == record["id"] == str(i), "identity")
        require(pin["model_id"] == r["name"], "model")
        require(all(str(r[k]) == v for k, v in record.items() if k != "id"), "csv")
        require(item["status"] == [r[k] for k in
                ("technical", "performance", "independent")], "dashboard")
        require(r["clinical_authorization"] is False, "release")
        if originals:
            with (BASE / pin["artifact"]).open("rb") as stream:
                actual = hashlib.file_digest(stream, "sha256").hexdigest()
            require(actual == r["sha256"], f"artifact {i}")
    result = json.loads((OUT / "ecg_pair.json").read_text())
    tn, fp, fn, tp = result["confusion_tn_fp_fn_tp"]
    n = tn + fp + fn + tp
    require(n == result["n"] == 1447, "ECG count")
    for key, value in dict(accuracy=(tp + tn) / n, sensitivity=tp / (tp + fn),
                           specificity=tn / (tn + fp), precision=tp / (tp + fp),
                           f1=2 * tp / (2 * tp + fp + fn)).items():
        require(math.isclose(value, result[key]), key)
    require(result["independent"] is False and result["promoted"] is False, "ECG gate")
    defense = BASE / "docs/v3/defense"
    viva = (defense / "VIVA.md").read_text(encoding="utf8")
    require(re.findall(r"^(\d+)\. \*\*.+\?\*\* .+", viva, re.M)
            == list(map(str, range(1, 101))), "viva")
    with ZipFile(defense / "defense.pptx") as deck:
        require(deck.testzip() is None, "deck")
        require(len([k for k in deck.namelist()
                     if re.fullmatch(r"ppt/slides/slide\d+.xml", k)]) == 20, "slides")
        for i in range(1, 21):
            notes = ElementTree.fromstring(deck.read(f"ppt/notesSlides/notesSlide{i}.xml"))
            require(len("".join(notes.itertext()).strip()) > 200, "notes")
    with ZipFile(defense / "report.docx") as report:
        require(report.testzip() is None and "word/document.xml" in report.namelist(), "docx")
    phases = json.loads((OUT / "execution_state.json").read_text())["phases"]
    tracker = (BASE / "docs/V3_MASTER_EXECUTION_TRACKER.md").read_text(encoding="utf8")
    require([p["phase"] for p in phases] == list(range(1, 33)), "phases")
    for p in phases:
        require(" | ".join(str(p[k]) for k in ("phase", "version", "objective", "status"))
                in tracker, "tracker")
        for path in p["evidence"]:
            require((BASE / path).exists(), path)
    print("Edition checks passed. Original binary hashes verified:", 28 if originals else 0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--originals", action="store_true")
    audit(parser.parse_args().originals)

