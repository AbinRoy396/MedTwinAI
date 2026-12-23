"""Offline recovery. Never write to v163 or to runtime registries."""

import ast
import hashlib
import io
import json
import platform
import sys
from collections import Counter
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
import torch
from sklearn.base import clone
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import (
    StratifiedGroupKFold,
    StratifiedKFold,
    cross_val_predict,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from scripts.v163 import (
    BASE,
    CACHE,
    OUT,
    PRIVATE,
    RAW,
    D,
    ecg_source,
    group,
    keys,
    load_task,
    measure,
    network,
    positive,
    pt,
    public,
    read,
    require,
    sha,
    split_task,
)
from scripts.v163_candidates import summary, survey, training_stroke, waves
from scripts.v164_fetch import ROOT, eligible

DEST = Path("ai/evaluation/v164")
ROWS = read(OUT / "fresh_evaluation_results.json")
OLD = read(OUT / "model_improvement_experiments.json")
PINS = read("scripts/v164_pins.json")


def digest(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def emit(name, obj):
    DEST.mkdir(exist_ok=True)
    (DEST / (name + ".json")).write_text(
        json.dumps(obj, indent=2, allow_nan=False, default=lambda v: v.tolist()) + "\n",
        encoding="utf8",
    )


def verified(path, expected):
    require(sha(path) == expected, "artifact hash mismatch")
    return joblib.load(path)


def previous(key):
    r = OLD[key]
    return verified(PRIVATE / r["artifact"], r["sha256"])


def score(y, p, t, unit="subject"):
    m = measure(y, p, t)
    tn, fp, fn, tp = m["confusion_tn_fp_fn_tp"]
    for key, hits, n in [("sensitivity", tp, tp + fn), ("specificity", tn, tn + fp)]:
        z = 1.959963984540054
        centre = (hits + z * z / 2) / (n + z * z)
        radius = z * np.sqrt(hits * (n - hits) / n + z * z / 4) / (n + z * z)
        m[key + "_ci95"] = [max(0, centre - radius), min(1, centre + radius)]
    m.update(
        uncertainty_unit=unit, score_sha256=digest(p), decision_sha256=digest(p >= t)
    )
    return m


def original(i):
    r = ROWS[str(i)]
    return verified(r["artifact"], r["sha256"])


def fit(key, x, y, est, groups):
    cv = StratifiedGroupKFold(5, shuffle=True, random_state=164)
    splits = list(cv.split(x, y, groups))
    for a, b in splits:
        require(not set(groups[a]) & set(groups[b]), "cross-fold duplicate")
    model = make_pipeline(SimpleImputer(add_indicator=True), StandardScaler(), est)
    pred = cross_val_predict(model, x, y, cv=splits, method="predict_proba")[:, 1]
    path = ROOT / ("v164_" + key + ".joblib")

    def train():
        m = clone(model).fit(x, y)
        stream = io.BytesIO()
        joblib.dump(
            {
                "model": m,
                "features": list(x.columns),
                "threshold": 0.5,
                "version": path.stem,
            },
            stream,
        )
        return stream.getvalue()

    binary = train()
    repeat = train()
    path.write_bytes(binary)
    return {
        "artifact": path.name,
        "sha256": sha(path),
        "repeat_binary_equal": binary == repeat,
        "folds": 5,
        "group_overlap": 0,
        "development": score(y, pred, 0.5, "row"),
        "features": list(x.columns),
    }


def recovery():
    results = {}
    for i, key in [(1, "ckd"), (4, "diabetes"), (10, "liver")]:
        f, s, c, a, b = public(i)
        if i == 10:
            u, features, _, g = load_task("liver", D)
            _, _, test = split_task("liver", u, features, g)
            a = a[
                ~pd.util.hash_pandas_object(a[c], index=False).isin(
                    keys(u.iloc[test][c])
                )
            ]
        require(not keys(a[c]) & keys(b[c]), "held-out match")
        require(
            s["sha256"] == ROWS[str(i)]["dataset_sha256"], "development source changed"
        )
        r = fit(
            key,
            a[c],
            a.target.to_numpy(),
            LogisticRegression(C=0.1, max_iter=1500, random_state=164),
            pd.util.hash_pandas_object(a[c], index=False).to_numpy(),
        )
        r.update(
            parent=i,
            source=s["url"],
            source_sha256=s["sha256"],
            independent=None,
            public_holdout_feature_overlap=0,
            development_rows=len(a),
            positives=int(a.target.sum()),
        )
        if i in (4, 10):
            r["balanced_experiment"] = fit(
                key + "_balanced",
                a[c],
                a.target.to_numpy(),
                LogisticRegression(
                    C=0.1, max_iter=1500, random_state=164, class_weight="balanced"
                ),
                pd.util.hash_pandas_object(a[c], index=False).to_numpy(),
            )
        results[key] = r
    path = RAW / "tabular/heart_disease.csv"
    require(sha(path) == ROWS["19"]["dataset_sha256"], "Cleveland changed")
    f = pd.read_csv(path, na_values="?")
    c = list(f.columns[:-1])
    x = f[c].astype(float)
    for i, key, est in [
        (9, "heart", LogisticRegression(C=0.1, max_iter=1500, random_state=164)),
        (
            19,
            "hgb",
            HistGradientBoostingClassifier(
                max_iter=80, max_leaf_nodes=7, random_state=164, early_stopping=False
            ),
        ),
    ]:
        r = fit(
            key,
            x,
            f.target.to_numpy(),
            est,
            pd.util.hash_pandas_object(x, index=False).to_numpy(),
        )
        r.update(
            parent=i,
            source="UCI Cleveland single copy",
            source_sha256=sha(path),
            independent={},
        )
        results[key] = r
    seen = keys(x)
    for site in ["switzerland", "va"]:
        p = CACHE / f"processed.{site}.data"
        require(sha(p) == PINS["heart"][site], "heart site changed")
        b = pd.read_csv(p, names=f.columns, na_values="?").dropna(subset=["target"])
        b.target = (b.target > 0).astype(int)
        b[["chol", "trestbps"]] = b[["chol", "trestbps"]].replace(0, np.nan)
        total = len(b)
        b = b.drop_duplicates(c, keep=False)
        b = b[~pd.util.hash_pandas_object(b[c].astype(float), index=False).isin(seen)]
        z = b[c].astype(float)
        require(not keys(z) & seen, "overlap")
        seen.update(keys(z))
        y = b.target.to_numpy()
        for key in ["heart", "hgb"]:
            r = results[key]
            obj = original(r["parent"])
            cols = list(obj["imputer"].feature_names_in_)
            require(set(cols) == set(c), "feature mismatch")
            old = positive(
                obj, obj["scaler"].transform(obj["imputer"].transform(z[cols]))
            )
            new = positive(verified(ROOT / r["artifact"], r["sha256"]), z)
            r["independent"][site] = {
                "source": "UCI processed." + site + ".data",
                "sha256": sha(p),
                "excluded": total - len(y),
                "feature_overlap": 0,
                "patient_overlap": None,
                "missing": z.isna().sum().to_dict(),
                "original": score(y, old, 0.5, "row"),
                "candidate": score(y, new, 0.5, "row"),
            }
    emit("recovery", results)


def repeatability():
    checks = {}
    for i in [22, 23, 24]:
        o = original(i)
        task = o["task"]
        f, c, _, g = load_task(task, BASE / "MedTwinAI-phase21/data" if i == 23 else D)
        _, _, b = split_task(task, f, c, g)
        x = f.iloc[b][c]
        if o["missingness_only"]:
            x = x.isna().astype(float)
        est = o["estimator"][-1]
        parallel = [positive(o, x) for _ in range(8)]
        est.n_jobs = 1
        serial = [positive(o, x) for _ in range(8)]
        prior = np.load(PRIVATE / f"{i}.npz")["scores"]
        checks[i] = {
            "parallel_hashes": len(set(map(digest, parallel))),
            "serial_hashes": len(set(map(digest, serial))),
            "serial_sha256": digest(serial[0]),
            "max_delta": max(np.max(abs(p - serial[0])) for p in parallel + [prior]),
            "changed_decisions": max(
                int(np.sum((p >= o["threshold"]) != (serial[0] >= o["threshold"])))
                for p in parallel + [prior]
            ),
        }
    artifacts = {}
    for key in OLD:
        o = previous(key)

        def dump(o=o):
            b = io.BytesIO()
            joblib.dump(o, b)
            return hashlib.sha256(b.getvalue()).hexdigest()

        a = dump()
        artifacts[key] = {
            "repeated_dump_equal": a == dump(),
            "round_trip_equal": a == OLD[key]["sha256"],
        }
    emit(
        "reproducibility",
        {
            "seed": 164,
            "platform": platform.platform(),
            "python": sys.version,
            "packages": {
                m.__name__: m.__version__ for m in (np, pd, sklearn, torch, joblib)
            },
            "baseline_verified": len(ROWS),
            "extra_trees": checks,
            "old_candidates": artifacts,
        },
    )


def main():
    ROOT.mkdir(exist_ok=True)
    torch.set_num_threads(1)
    torch.manual_seed(164)
    np.random.seed(164)
    for r in ROWS.values():
        require(sha(r["artifact"]) == r["sha256"], "baseline artifact changed")
    with threadpool_limits(1), torch.inference_mode():
        for name in sys.argv[1:]:
            {
                "recovery": recovery,
                "repeat": repeatability,
                "stroke": stroke_test,
                "ecg": ecg_test,
            }[name]()
            print(name, "done", flush=True)


def stroke_test():
    old = read("ai/v15/stroke.json")
    cand = previous("stroke")
    rows = list(training_stroke(BASE / "MedTwinAI-v15", Counter()))
    train = [r for r in rows if group(r[0]) != "test"]
    x = np.array([r[1] for r in train], float)
    y = np.array([r[2] for r in train])
    cv = StratifiedKFold(5, shuffle=True, random_state=163)
    q = cross_val_predict(clone(cand["model"]), x, y, cv=cv, method="predict_proba")[
        :, 1
    ]
    # Highest threshold retaining at least 90% development sensitivity.
    cut = float(np.sort(q[y == 1])[int((y == 1).sum() // 10)])
    result = {
        "development": score(y, q, cut),
        "old_development": score(y, q, cand["threshold"]),
        "parent": 21,
        "version": "v164_stroke_cut",
        "candidate_sha256": OLD["stroke"]["sha256"],
        "hashes": {},
        "dataset": "CDC NHANES G 2011-12, examined adults with MCQ160F 1 or 2",
    }
    frames = []
    for part, fields in {
        "DEMO": ["RIDAGEYR", "RIAGENDR", "RIDSTATR"],
        "MCQ": ["MCQ160F"],
        "BMX": ["BMXBMI"],
        "BPQ": ["BPQ020"],
    }.items():
        path = ROOT / (part + "_G.xpt")
        result["hashes"][path.name] = sha(path)
        require(sha(path) == PINS["nhanes"][path.name], "NHANES cycle changed")
        frames.append(
            pd.read_sas(path, format="xport").set_index("SEQN", verify_integrity=True)[
                fields
            ]
        )
    f = frames[0].join(frames[1:])
    f = f[
        f.RIDAGEYR.between(20, 80)
        & (f.RIDSTATR == 2)
        & f.RIAGENDR.isin([1, 2])
        & f.MCQ160F.isin([1, 2])
    ]
    prior = {int(r[0].split("/")[-1]) for r in rows} | survey()[3]
    require(not f.index.hasnans and not prior.intersection(f.index), "survey overlap")
    x = np.array(
        [
            f.RIDAGEYR,
            f.RIAGENDR,
            f.BMXBMI.where(f.BMXBMI.between(10, 100)),
            f.BPQ020.map({1: 1, 2: 0}),
        ]
    ).T
    y = (f.MCQ160F == 1).to_numpy(int)
    z = np.c_[np.where(np.isnan(x), old["median"], x), np.isnan(x)]
    p = 1 / (
        1
        + np.exp(
            -((z - old["center"]) / old["scale"] @ old["weights"] + old["intercept"])
        )
    )
    q = positive(cand, x)
    result.update(subject_overlap=0, subgroups={})
    for name, idx in {
        "all": x[:, 0] >= 20,
        "age20_59": x[:, 0] < 60,
        "age60_plus": x[:, 0] >= 60,
        "sex1": x[:, 1] == 1,
        "sex2": x[:, 1] == 2,
    }.items():
        result["subgroups"][name] = {
            k: score(y[idx], v[idx], t)
            for k, v, t in [
                ("original", p, old["threshold"]),
                ("candidate", q, cand["threshold"]),
                ("adjusted", q, cut),
            ]
        }
    emit("stroke", result)


def ecg_test():
    rec, classes, manifest = ecg_source()
    pool = eligible(rec, classes, manifest)
    _, _, train_hash, used, seen, _ = waves(False)
    _, _, test_hash, prior, prior_hashes, _ = waves(True)
    require(
        train_hash == OLD["ecg"]["development"]["hash"]
        and test_hash == read("scripts/v163_pins.json")["ecg"],
        "prior ECG changed",
    )
    used.update(prior)
    seen.update(prior_hashes)
    signals, labels, hashes = [], [], []
    exclusions = Counter()
    for r in pool:
        k = r["filename_lr"]
        require(
            r["patient_id"] not in used and manifest[k + ".dat"] not in seen,
            "prior ECG match",
        )
        paths = [ROOT / (k + ext) for ext in (".hea", ".dat")]
        if not all(p.exists() for p in paths):
            exclusions["missing"] += 1
            continue
        hs = [sha(p) for p in paths]
        require(
            hs == [manifest[k + ext] for ext in (".hea", ".dat")], "ECG hash mismatch"
        )
        try:
            a = pt.decode(*(p.read_bytes() for p in paths))
        except ValueError:
            exclusions["decoder"] += 1
            continue
        if not np.isfinite(a).all() or np.any(np.ptp(a, axis=1) == 0):
            exclusions["flat_or_nonfinite"] += 1
            continue
        labels.append(
            {classes[tag] for tag in ast.literal_eval(r["scp_codes"]) if tag in classes}
        )
        hashes.extend(hs)
        signals.append(a)
        used.add(r["patient_id"])
        seen.add(hs[1])
    x = np.stack(signals)
    y = np.array([int("NORM" not in labs) for labs in labels])
    r = ROWS["26"]
    model = network("ecg")
    model.load_state_dict(
        torch.load(r["artifact"], weights_only=True, map_location="cpu")
    )
    model.eval()
    cand = previous("ecg")
    result = {
        "parent": 26,
        "candidate_sha256": OLD["ecg"]["sha256"],
        "dataset": "PTB-XL 1.0.3 fold 10, seed 164",
        "digest": hashlib.sha256("".join(hashes).encode()).hexdigest(),
        "requested": len(pool),
        "metadata": {
            k: manifest[k] for k in ["ptbxl_database.csv", "scp_statements.csv"]
        },
        "subject_overlap": 0,
        "waveform_overlap": 0,
        "excluded": dict(exclusions),
        "experiments": {},
    }
    require(
        result["digest"] == PINS["ecg"] and result["metadata"] == PINS["metadata"],
        "ECG cohort incomplete or changed. Re-run v164_fetch.",
    )
    for name, z in [
        ("clean", x),
        (
            "noise",
            x + np.random.default_rng(164).normal(0, 0.03, x.shape).astype("float32"),
        ),
        ("gain", x * 1.2),
    ]:
        p = model(torch.tensor(z)).sigmoid().numpy().ravel()
        q = positive(cand, summary(z))
        result["experiments"][name] = {}
        for key, v, t in [("original", p, 0.5), ("candidate", q, cand["threshold"])]:
            m = score(y, v, t)
            if name == "clean":
                m["abnormal_vs_normal"] = {}
                for label in ["MI", "CD", "STTC", "HYP"]:
                    idx = np.array([label in labs or "NORM" in labs for labs in labels])
                    m["abnormal_vs_normal"][label] = score(y[idx], v[idx], t)
            result["experiments"][name][key] = m
    emit("ecg", result)


if __name__ == "__main__":
    main()
