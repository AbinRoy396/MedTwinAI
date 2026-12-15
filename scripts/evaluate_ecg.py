"""Offline-only MIT-BIH rhythm experiment. No saved or patient-facing classifier."""
from collections import Counter
import json

import numpy as np
import wfdb
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC

from app.ecg_signal import analyze
from scripts.fetch_ecg_research import ROOT

VALIDATION = {101, 106, 113, 118, 203, 217, 228, 231}
TEST = {100, 103, 109, 116, 121, 200, 210, 219, 221, 232, 234}
BEATS = set("NLRBAaJSVFrejnE/fQ")


def split(record: int) -> str:
    subject = 201 if record == 202 else record
    return "test" if subject in TEST else "validation" if subject in VALIDATION else "train"


def match(reference, predicted, tolerance: int) -> int:
    j = hits = 0
    for t in reference:
        while j < len(predicted) and predicted[j] < t-tolerance:
            j += 1
        if j < len(predicted) and predicted[j] <= t+tolerance:
            j += 1
            hits += 1
    return hits


def scores(y, pred) -> dict:
    cm = confusion_matrix(y, pred, labels=[0, 1])
    report = classification_report(y, pred, labels=[0, 1], target_names=["N", "AFIB"],
                                   zero_division=0, output_dict=True)
    result = {"accuracy": accuracy_score(y, pred), "matrix": cm.tolist()}
    for i, label in enumerate(["N", "AFIB"]):
        d = report[label]
        result[label] = dict(precision=d["precision"], sensitivity=d["recall"],
                             specificity=report[["AFIB","N"][i]]["recall"], f1=d["f1-score"])
    return result


def evaluate():
    files = sorted(ROOT.glob("*.atr"))
    if len(files) != 48:
        raise RuntimeError("Run scripts/fetch_ecg_research.py first")
    rows, counts, peak_stats = [], Counter(), Counter()
    for file in files:
        record = int(file.stem)
        group = split(record)
        path = str(file.with_suffix(""))
        signal = wfdb.rdrecord(path)
        ann = wfdb.rdann(path, "atr")
        assert signal.fs == 360
        beats = np.array([s for s, code in zip(ann.sample, ann.symbol) if code in BEATS])
        changes = [(int(t), note.rstrip("\x00").strip()) for t, code, note in
                   zip(ann.sample, ann.symbol, ann.aux_note) if code == "+"]
        size = 360*30
        for start in range(0, len(signal.p_signal)-size+1, size):
            end = start+size
            data = analyze(signal.p_signal[start:end, 0], 360)
            counts["windows"] += 1
            ok = data["quality"] == "usable"
            counts["usable"] += int(ok)
            if group == "test":
                ref = beats[(beats >= start) & (beats < end)]-start
                peak_stats["windows"] += 1
                peak_stats["all_reference"] += len(ref)
                if ok:
                    peak_stats["usable"] += 1
                    peak_stats["accepted_reference"] += len(ref)
                    peak_stats["predicted"] += len(data["peaks"])
                    peak_stats["hits"] += match(ref, data["peaks"], 54)
            label = next((name for t, name in reversed(changes) if t <= start), None)
            if label not in {"(AFIB", "(N"} or any(start < t < end for t, _ in changes):
                continue
            counts["eligible_"+label[1:]] += 1
            if not ok:
                counts[group+"_rejected_"+label[1:]] += 1
                continue
            rr = np.asarray(data["measurements"]["rr_ms"])
            diff = np.diff(rr)
            features = [np.std(rr)/np.mean(rr), np.median(abs(diff))/np.median(rr),
                        np.sqrt(np.mean(diff**2))/np.mean(rr), np.mean(abs(diff)>50)]
            rows.append((group, record, features, int(label == "(AFIB")))
    print("Windows", dict(counts))
    print("Held-out peaks", dict(peak_stats))
    samples = {}
    for group in ("train", "validation", "test"):
        current = [(r, x, y) for g, r, x, y in rows if g == group]
        samples[group] = np.array([x for _, x, _ in current]), np.array([y for _, _, y in current])
        print(group, "N/AFIB", np.bincount(samples[group][1]).tolist(), "AFIB records",
              sorted({r for r, _, y in current if y}))
        assert len(np.unique(samples[group][1])) == 2
    model = make_pipeline(StandardScaler(), LinearSVC(C=1, class_weight="balanced", dual=False, random_state=13))
    model.fit(*samples["train"])
    majority = np.bincount(samples["train"][1]).argmax()
    for group in ("validation", "test"):
        x, y = samples[group]
        for name, pred in (("majority", np.full(len(y), majority)), ("rr-svc-v1", model.predict(x))):
            print(group, name, json.dumps(scores(y, pred)))
            if group == "test" and name == "rr-svc-v1":
                ids = np.array([r for g, r, _, _ in rows if g == group])
                for record in np.unique(ids):
                    mask = ids == record
                    print(record, "TN FP FN TP", confusion_matrix(
                        y[mask], pred[mask], labels=[0, 1]).ravel().tolist())


if __name__ == "__main__":
    evaluate()
