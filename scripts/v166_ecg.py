"""Frozen binary comparison. Never used by the application."""

import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
from scipy.signal import butter, sosfiltfilt
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from ai.ecg_quality import quality_issue
from scripts.v18_audit import stress
from scripts.v164 import OLD, positive, previous, pt, score, sha, summary, waves
from scripts.v166_fetch import ROOT, cohort


def clean(x):
    z = sosfiltfilt(
        butter(3, [0.5, 23], fs=100, btype="bandpass", output="sos"), x, axis=-1
    )
    return z / np.maximum(0.05, np.median(np.std(z, axis=2), axis=1)[:, None, None])


def accept(x):
    if (
        np.any(np.ptp(x, axis=1) < 0.08)
        or np.max(abs(x)) > 20
        or np.max(abs(np.diff(x))) > 3
    ):
        return False
    for lead in x:
        if (
            np.max(np.diff(np.r_[0, np.flatnonzero(np.diff(lead)) + 1, len(lead)]))
            >= 50
        ):
            return False
        if max((lead == lead.min()).sum(), (lead == lead.max()).sum()) > 50:
            return False
    # Robust estimate of broadband noise from second differences.
    return np.median(abs(np.diff(x, n=2))) < 0.04


def run():
    x, y, h, people, seen, _ = waves(False)
    if h != OLD["ecg"]["development"]["hash"]:
        raise ValueError("Development changed")
    rng = np.random.default_rng(166)
    features = np.vstack(
        [summary(clean(z)) for z in (x, x + rng.normal(0, 0.03, x.shape))]
    )
    model = make_pipeline(
        StandardScaler(), LogisticRegression(C=0.1, max_iter=2000, random_state=166)
    )
    model.fit(features, np.tile(y, 2))
    path = ROOT / "v166_ecg.joblib"
    joblib.dump({"model": model, "threshold": 0.5, "version": "166"}, path)
    result = {"training": h, "model": sha(path), "policy": sha(Path(__file__))}
    old = previous("ecg")
    picked, manifest = cohort()
    # Separate secondary cohort, every eligible staged fold 9 subject. Both
    # frozen estimators used folds 1-8, excluding the Phase19 benchmark.
    from scripts.v163 import RAW, ast, ecg_source

    rec, codes, _ = ecg_source()
    benchmark = {k for pairs in pt.select(rec, codes).values() for k, _ in pairs}
    excluded = {r["patient_id"] for r in rec if r["filename_lr"] in benchmark}
    secondary = []
    for r in rec:
        k = r["filename_lr"]
        if (
            r["strat_fold"] != "9"
            or r["patient_id"] in excluded
            or not (RAW / "ptbxl" / (k + ".dat")).exists()
        ):
            continue
        labs = {codes[t] for t in ast.literal_eval(r["scp_codes"]) if t in codes}
        if labs and not ("NORM" in labs and len(labs) > 1):
            secondary.append((r, labs))
    result["cohorts"] = {}
    for name, folder, items in [
        ("secondary_fold9", RAW / "ptbxl", secondary),
        ("new_fold10", ROOT, picked),
    ]:
        result["cohorts"][name] = evaluate(
            folder, items, people, seen, manifest, model, old
        )
    Path("ai/evaluation/v166/ecg_robustness.json").write_text(
        json.dumps(result, indent=2, default=lambda o: o.tolist(), allow_nan=False)
        + "\n"
    )


def evaluate(folder, picked, people, seen, manifest, model, old, suffix=""):
    result = {"requested": len(picked), "conditions": {}}
    signals = []
    used = []
    private = ROOT / ("fold" + picked[0][0]["strat_fold"] + suffix + ".lock")
    allowed = set(private.read_text().splitlines()) if private.exists() else None
    hashes = []
    for r, _ in picked:
        k = r["filename_lr"]
        if allowed is not None and manifest[k + ".dat"] not in allowed:
            continue
        if r["patient_id"] in people or manifest[k + ".dat"] in seen:
            continue
        try:
            raw = [(folder / (k + ext)).read_bytes() for ext in [".hea", ".dat"]]
        except FileNotFoundError:
            continue
        hs = [hashlib.sha256(b).hexdigest() for b in raw]
        if hs != [manifest[k + e] for e in [".hea", ".dat"]]:
            continue
        people.add(r["patient_id"])
        seen.add(hs[1])
        used.append((r, _))
        signals.append(pt.decode(*raw))
        hashes.extend(hs)
    if allowed is None:
        private.write_text("\n".join(hashes[1::2]))
    elif set(hashes[1::2]) != allowed:
        raise ValueError("Incomplete locked comparison")
    result.update(
        subject_overlap=0,
        waveform_overlap=0,
        subjects=len(signals),
        digest=hashlib.sha256("".join(hashes).encode()).hexdigest(),
    )
    picked = used
    if len({int("NORM" not in labs) for _, labs in picked}) < 2:
        return result
    x = np.stack(signals)
    y = np.array([int("NORM" not in labs) for _, labs in picked])
    for name, z in stress(x):
        keep = np.array([accept(a) for a in z])
        block = {
            "retained": int(keep.sum()),
            "previous_retained": sum(quality_issue(a, 100, 12) is None for a in z),
        }
        for tag, p, t in [
            ("previous", positive(old, summary(z)), old["threshold"]),
            ("filtered_augmented", model.predict_proba(summary(clean(z)))[:, 1], 0.5),
        ]:
            m = {
                "raw": score(y, p, t),
                "screened": score(y[keep], p[keep], t)
                if len(np.unique(y[keep])) == 2
                else None,
            }
            if name == "clean":
                for field in ["sex", "device", "site"]:
                    vals = np.array([r[field] for r, _ in picked])
                    for j, v in enumerate(sorted(set(vals))):
                        idx = vals == v
                        if v and min(np.bincount(y[idx], minlength=2)) >= 5:
                            m[field + str(j)] = score(y[idx], p[idx], t)
            block[tag] = m
        result["conditions"][name] = block
    return result


if __name__ == "__main__":
    with threadpool_limits(1):
        run()
