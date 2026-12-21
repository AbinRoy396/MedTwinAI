"""Check aggregate evidence without deserializing models."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from scripts.v31_audit import check as previous

ROOT = Path(__file__).resolve().parents[1] / "ai/evaluation/v32"


def read(name):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf8"))


def require(condition, label):
    if not condition:
        raise ValueError(label)


def reconcile(m):
    tn, fp, fn, tp = m["confusion_tn_fp_fn_tp"]
    require(all(type(x) is int and x >= 0 for x in (tn, fp, fn, tp)), "invalid counts")
    require(m["n"] == tn + fp + fn + tp and (fp, fn) == (m["fp"], m["fn"]), "counts")
    for k, v in (("accuracy", (tn + tp) / m["n"]), ("sensitivity", tp / (tp + fn)),
                 ("specificity", tn / (tn + fp))):
        require(math.isclose(m[k], v), k)


def check(artifacts=None):
    previous()
    seen = set()
    for name in ("ckd", "heart", "diabetes", "liver", "stroke", "ecg"):
        ecg = name == "ecg"
        data = read(name)
        folds = read("ecg_training")["folds"] if ecg else data["manifest"]
        if not ecg:
            require(data["clinical"] is False and data["independent"] is False, name)
        require([r["fold"] for r in folds] == list(range(5)), name)
        for r in folds:
            digest = r["sha256"]
            require(len(bytes.fromhex(digest)) == 32 and digest not in seen, name)
            seen.add(digest)
            if artifacts:
                path = artifacts / name / ("fold%d.%s" % (r["fold"], "pt" if ecg else "joblib"))
                require(path.stat().st_size == r["bytes"] and
                        hashlib.sha256(path.read_bytes()).hexdigest() == digest, str(path))
        for m in ([data["clean"]] if ecg else data["results"].values()):
            require(sum(r["n"] for r in folds) == m["n"], name)
            reconcile(m)
    reconcile(read("image")["clean"])
    print("V3.2 metrics consistent, 30 fold digests unique", "and verified" if artifacts else "(manifest only)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifacts", type=Path)
    check(parser.parse_args().artifacts)
