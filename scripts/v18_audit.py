"""New ECG comparison and retrospective sepsis alarm accounting."""

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import torch
from threadpoolctl import threadpool_limits

from ai.ecg_quality import quality_issue
from scripts.v163 import R, measure, network, positive, pt, read, sep, sha
from scripts.v164 import ROWS, original, previous, score, summary
from scripts.v165_fetch import ROOT, cohort

DEST = Path("ai/evaluation/v18")
LOCK = "fb124f0bbaad1380977307110e6e2b8094d929a8a48c3a203269ddeccaa84d53"


def emit(name, obj):
    DEST.mkdir(exist_ok=True)
    (DEST / (name + ".json")).write_text(
        json.dumps(obj, indent=2, allow_nan=False, default=lambda x: x.tolist()) + "\n"
    )


def sepsis():
    model = original(27)
    path = R / "manifests/sepsis-files.json"
    if sha(path) != ROWS["27"]["dataset_sha256"]:
        raise ValueError("Sepsis sources changed")
    split = read(R / "manifests/sepsis-splits.json")
    ids = [patient for partition in split.values() for patient in partition]
    if len(ids) != len(set(ids)):
        raise ValueError("Stay overlap")
    by = {r.patient: r for r in sep.load_records(R)[0]}
    rows = [by[k] for k in split["test"]]
    x, y = sep.combine(rows)
    replay = np.load(Path(ROWS["27"]["artifact"]).with_name("replay.npz"))
    np.testing.assert_allclose(x, replay["inputs"], equal_nan=True)
    p = positive(model, x)
    np.testing.assert_allclose(p, replay["expected"], rtol=0, atol=1e-12)
    t = model["threshold"]
    groups = np.repeat(np.arange(len(rows)), [len(r.target) for r in rows])
    results = {
        "dataset": sha(path),
        "split": sha(R / "manifests/sepsis-splits.json"),
        "sites": {},
    }
    for site in sorted({r.site for r in rows}):
        mask = np.array([r.site == site for r in rows])[groups]
        events = hits = false = alarms = 0
        offsets = []
        for i in np.unique(groups[mask]):
            idx = groups == i
            positives = np.flatnonzero(y[idx])
            events += int(bool(positives.size))
            next_hour = 0
            detected = False
            for h in np.flatnonzero(p[idx] >= t):
                if h < next_hour:
                    continue
                alarms += 1
                next_hour = h + 6
                if not y[idx][h]:
                    false += 1
                elif not detected:
                    detected = True
                    hits += 1
                    offsets.append(int(h - positives[0]))
        results["sites"][site] = {
            "hourly": measure(y[mask], p[mask], t, groups[mask]),
            "positive_stays": events,
            "detected_stays": hits,
            "alert_count": alarms,
            "false_alerts": false,
            "false_per_patient_day": false * 24 / int(mask.sum()),
            "alert_precision": (alarms - false) / alarms if alarms else None,
            "event_sensitivity": hits / events if events else None,
            "median_hours_after_first_positive_label": np.median(offsets)
            if offsets
            else None,
            "clinical_lead_time": None,
        }
    emit("sepsis", results)


def stress(x):
    yield "clean", x
    yield (
        "noise",
        x + np.random.default_rng(165).normal(0, 0.03, x.shape).astype("float32"),
    )
    yield "gain", x * 1.2
    z = x.copy()
    z[:, 1] = 0
    yield "lead_loss", z
    yield (
        "wander",
        x + np.sin(2 * np.pi * 0.2 * np.arange(1000) / 100).astype("float32"),
    )
    z = x.copy()
    z[:, :, 400:500] *= 10
    yield "motion_proxy", z
    yield "clipping", x.clip(-0.15, 0.15)


def ecg():
    picked, manifest = cohort()
    hashes = []
    signals = []
    for r, _ in picked:
        k = r["filename_lr"]
        raw = [(ROOT / (k + e)).read_bytes() for e in [".hea", ".dat"]]
        hs = [hashlib.sha256(v).hexdigest() for v in raw]
        if hs != [manifest[k + e] for e in [".hea", ".dat"]]:
            raise ValueError("Invalid waveform")
        hashes.extend(hs)
        signals.append(pt.decode(*raw))
    if hashlib.sha256("".join(hashes).encode()).hexdigest() != LOCK:
        raise ValueError("Cohort changed")
    x = np.stack(signals)
    y = np.array([int("NORM" not in labs) for _, labs in picked])
    r = ROWS["26"]
    if sha(r["artifact"]) != r["sha256"]:
        raise ValueError("Model mismatch")
    model = network("ecg")
    model.load_state_dict(
        torch.load(r["artifact"], map_location="cpu", weights_only=True)
    )
    model.eval()
    cand = previous("ecg")
    result = {
        "digest": LOCK,
        "subjects": len(picked),
        "prior_subject_overlap": 0,
        "prior_signal_overlap": 0,
        "metadata": {
            k: manifest[k] for k in ["ptbxl_database.csv", "scp_statements.csv"]
        },
        "stress": {},
    }
    for name, z in stress(x):
        reasons = [quality_issue(a, 100, 12) for a in z]
        keep = np.array([reason is None for reason in reasons])
        group = {
            "retained": int(keep.sum()),
            "rejections": dict(Counter(reason for reason in reasons if reason)),
        }
        for key, p, t in [
            ("original", model(torch.tensor(z)).sigmoid().numpy().ravel(), 0.5),
            ("candidate", positive(cand, summary(z)), cand["threshold"]),
        ]:
            group[key] = {
                "raw": score(y, p, t),
                "accepted": score(y[keep], p[keep], t)
                if len(np.unique(y[keep])) == 2
                else None,
            }
            if name == "clean":
                masks = {}
                for field in ["site", "device", "sex"]:
                    vals = np.array([r[field] for r, _ in picked])
                    for j, v in enumerate(sorted(set(vals))):
                        if v and (vals == v).sum() >= 20:
                            masks[field + "_" + (v if field == "sex" else str(j))] = (
                                vals == v
                            )
                ages = np.array([float(r["age"] or "nan") for r, _ in picked])
                masks.update(under60=ages < 60, over_or_equal60=ages >= 60)
                for lab in ["MI", "CD", "STTC", "HYP"]:
                    masks[lab + "_vs_normal"] = np.array(
                        [lab in labs or "NORM" in labs for _, labs in picked]
                    )
                group[key]["strata"] = {
                    k: score(y[m], p[m], t)
                    for k, m in masks.items()
                    if min(np.bincount(y[m], minlength=2)) >= 5
                }
        result["stress"][name] = group
    emit("ecg", result)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with threadpool_limits(1), torch.inference_mode():
        for part in sys.argv[1:]:
            {"ecg": ecg, "sepsis": sepsis}[part]()
