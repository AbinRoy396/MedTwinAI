"""Offline audit. Run from checkout with python -m scripts.v163."""

import ast, csv, hashlib, json, os, platform, subprocess, tempfile, traceback
from datetime import datetime, timezone
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import sklearn
import torch
from sklearn.base import clone
from sklearn.model_selection import train_test_split
from threadpoolctl import threadpool_limits
from scripts.phase22_tabular import metrics, load_task, split_task
from scripts.phase19_imaging import network, ecg_parts, cxr_parts
from scripts import phase19_ptbxl as pt
from scripts import phase25_train_sepsis as sep, phase25_train_stroke_status as stroke
from scripts.v15_data import cohort, group
from ai.train_public_diseases import kidney, diabetes, liver, exclusion_counts
from ai.train_heart_benchmark import load_site, exclude_training_matches, FEATURES
from ai.imaging.ecg.ecg_model import ECGClassifier
from scripts import v162_external_cxr_eval as cx

OUT = Path("ai/evaluation/v163_full_revalidation")
PRIVATE = Path(os.getenv("V163_PRIVATE", "D:/MedTwinAI-v163")).resolve()
BASE = Path(os.getenv("V163_PARENT", "D:/"))
CACHE = Path(
    os.getenv("V163_UCI", Path(tempfile.gettempdir()) / "medtwin-eval-sources")
)
D = BASE / "MedTwinAI-phase19/data"
R = BASE / "MedTwinAI-phase25"
RAW = Path("ai/data/raw")


def read(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def save(name, obj):
    (OUT / name).write_text(
        json.dumps(obj, indent=2, allow_nan=False, default=lambda x: x.tolist()) + "\n",
        encoding="utf8",
    )


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def measure(y, p, t, groups=None):
    y, p = np.asarray(y), np.asarray(p, float)
    require(
        y.shape == p.shape
        and set(np.unique(y)) == {0, 1}
        and np.all((0 <= p) & (p <= 1)),
        "invalid binary input",
    )
    m = metrics(y, p, t)
    tn, fp, fn, tp = m["confusion_tn_fp_fn_tp"]
    if tp + fp == 0:
        m["precision"] = None
    m.update(
        fp=fp,
        fn=fn,
        prevalence=float(y.mean()),
        majority=max(y.mean(), 1 - y.mean()),
        mean_probability=p.mean(),
        negative_class=dict(
            recall=m["specificity"],
            precision=tn / (tn + fn) if tn + fn else None,
            f1=2 * tn / (2 * tn + fp + fn),
        ),
        score_range=[p.min(), p.max()],
    )
    rng = np.random.default_rng(163)
    g = (
        np.arange(len(y))
        if groups is None
        else np.unique(groups, return_inverse=True)[1]
    )
    counts = np.bincount(g)
    hits = np.bincount(g, weights=(p >= t) == y)
    ix = rng.integers(len(counts), size=(1000, len(counts)))
    m["accuracy_ci95"] = np.quantile(
        hits[ix].sum(1) / counts[ix].sum(1), [0.025, 0.975]
    )
    m["uncertainty_unit"] = "subject" if groups is not None else "row"
    return m


def record(i, y, p, t, source, digest, split, groups=None, classes=None, **checks):
    y, p = np.asarray(y), np.asarray(p)
    if classes:
        require(y.shape == (len(y), len(classes)), "label width")
        detail = {
            k: measure(y[:, j], p[:, j], t, groups) for j, k in enumerate(classes)
        }
        m = {
            k: np.mean([v[k] for v in detail.values()])
            if all(v[k] is not None for v in detail.values())
            else None
            for k in (
                "accuracy",
                "balanced_accuracy",
                "sensitivity",
                "specificity",
                "precision",
                "f1",
                "auroc",
                "auprc",
                "brier",
                "ece_10_bins",
                "majority",
            )
        }
        m.update(
            per_label=detail,
            sample_count=len(y),
            threshold=t,
            exact_match=((p >= t) == y).all(1).mean(),
            fp=sum(v["fp"] for v in detail.values()),
            fn=sum(v["fn"] for v in detail.values()),
        )
        _, g = np.unique(groups, return_inverse=True)
        ix = np.random.default_rng(163).integers(g.max() + 1, size=(1000, g.max() + 1))
        m["accuracy_ci95"] = np.quantile(
            np.bincount(g, weights=((p >= t) == y).mean(1))[ix].sum(1)
            / np.bincount(g)[ix].sum(1),
            [0.025, 0.975],
        )
    else:
        m = measure(y, p, t, groups)
    path = PRIVATE / f"{i}.npz"
    np.savez_compressed(path, truth=y, scores=p, decision=p >= t)
    return dict(
        dataset=source,
        dataset_sha256=digest,
        split=split,
        subjects=len(np.unique(groups)) if groups is not None else None,
        checks=checks,
        metrics=m,
        prediction_sha256=sha(path),
    )


def inspect():
    rows = {}
    models = {}
    pins = read("ai/models/release_manifest.json")
    for i, r in enumerate(read("scripts/v163_pins.json")["models"], 1):
        path = Path(
            r["artifact"].replace(
                "D:/MedTwinAI-", BASE.as_posix().rstrip("/") + "/MedTwinAI-"
            )
        )
        row = rows[i] = {k: r[k] for k in ("model_id", "task", "artifact")}
        row["artifact"] = path.as_posix()
        actual = sha(path)
        expected = pins.get(path.name, r["expected"])
        row.update(sha256=actual, expected=expected)
        require(
            actual == expected
            or (
                path.suffix == ".json"
                and hashlib.sha256(
                    path.read_bytes().replace(b"\r\n", b"\n")
                ).hexdigest()
                == expected
            ),
            str(path),
        )
        if path.suffix == ".joblib":
            obj = joblib.load(path)
            model = obj.get("model", obj.get("estimator"))
            row.update(
                features=obj.get(
                    "feature_order",
                    obj.get("feature_names", obj.get("tabular_feature_names")),
                ),
                labels=obj.get("labels", model.classes_),
                model=repr(model),
                width=model.n_features_in_,
                preprocessing=[repr(obj[k]) for k in ("imputer", "scaler") if k in obj],
                fitted_order=getattr(obj.get("imputer"), "feature_names_in_", None),
            )
            if i == 7:
                row.update(ecg=obj["ecg_feature_dim"], cxr=obj["cxr_feature_dim"])
            if i == 16:
                row.update(features="28x28 grayscale, row-major flatten /255")
        elif path.suffix == ".json":
            obj = read(path)
            row.update(
                features=obj["features"],
                model="median, missing flags, standardization, logistic",
                C=obj["C"],
            )
        else:
            state = torch.load(path, map_location="cpu", weights_only=True)
            if i == 3:
                obj = cx.ChestXrayModel(model_path=path, device="cpu").model
                require(
                    state["target_classes"] == cx.CHEXPERT_TARGET_CLASSES, "CXR order"
                )
                row.update(
                    labels=state["target_classes"],
                    version=state["version"],
                    features="RGB resize 224, ImageNet normalization",
                )
            elif i == 6:
                obj = ECGClassifier()
                obj.load_state_dict(state["model_state_dict"], strict=True)
                row.update(labels=state["classes"], version=state["version"])
            else:
                obj = network("cxr" if i == 25 else "ecg")
                obj.load_state_dict(state, strict=True)
            obj.eval()
            if i in (6, 26):
                row.update(
                    features=[
                        list(pt.LEADS),
                        "100 Hz x 10 s, mV, no additional filtering",
                    ]
                )
            if i == 25:
                row.update(features="28x28 grayscale /255")
        models[i] = obj
        row["loaded"] = True
    require(len(rows) == len({v["model_id"] for v in rows.values()}) == 28, "inventory")
    save("model_inventory.json", rows)
    save(
        "artifact_checksums.json",
        {v["model_id"]: [v["expected"], v["sha256"]] for v in rows.values()},
    )
    return rows, models


def positive(o, x):
    model = o.get("model", o.get("estimator"))
    require(list(model.classes_) == [0, 1], "class map")
    return model.predict_proba(x)[:, 1]


def public(i):
    fn, path = {
        1: (kidney, D / "ckd.csv"),
        4: (diabetes, CACHE / "diabetes.arff"),
        10: (liver, D / "ilpd.csv"),
    }[i]
    f, s, _ = fn(local=path)
    cols = list(f.columns.drop("target"))
    u, _ = exclusion_counts(f, cols)
    a, b = train_test_split(u, test_size=0.25, stratify=u.target, random_state=42)
    return f, s, cols, a, b


def keys(f):
    return set(pd.util.hash_pandas_object(f, index=False))


def ecg_source():
    root = D / "ptbxl"
    manifest = {
        name.strip(): h
        for h, name in (
            line.split(maxsplit=1)
            for line in (root / "SHA256SUMS.txt").read_text().splitlines()
        )
    }

    def table(name):
        return list(
            csv.DictReader(
                pt.payload(root, name, 7000000, manifest[name]).decode().splitlines()
            )
        )

    records = table("ptbxl_database.csv")
    classes = {
        next(iter(r.values())): r["diagnostic_class"]
        for r in table("scp_statements.csv")
        if r["diagnostic_class"]
    }
    return records, classes, manifest


def baseline(i, o, row):
    if i in (1, 2, 4, 5, 10, 11):
        synthetic = i in (1, 4, 10)
        f, s, c, a, b = public(i if synthetic else i - 1)
        require(o["feature_names"] == c, "feature order")
        if synthetic:
            b = f.copy()
            if i == 1:
                b["appet"] = 1 - b.appet
            x = o["scaler"].transform(o["imputer"].transform(b[c].to_numpy(float)))
        else:
            key = {2: "ckd", 5: "diabetes", 11: "liver_disease"}[i]
            require(
                read("ai/models/public_disease_metrics.json")[key]["dataset_version"]
                == s["sha256"],
                "public data",
            )
            x = b[c]
        return record(
            i,
            b.target,
            positive(o, x),
            o.get("threshold", 0.5),
            s["url"],
            s["sha256"],
            "full external vs generated training"
            if synthetic
            else "unique stratified seed 42 test 25%",
            test_duplicates=int(b.duplicated(c).sum()),
            train_matches=None if synthetic else len(keys(a[c]) & keys(b[c])),
            missing_cells=int(b[c].isna().to_numpy().sum()),
        )
    if i == 8:
        a, _ = load_site("cleveland", local=CACHE / "processed.cleveland.data")
        f, s = load_site("hungarian", local=CACHE / "processed.hungarian.data")
        b, _ = exclude_training_matches(f, a.drop_duplicates(FEATURES))
        require(FEATURES == o["feature_names"], "heart schema")
        return record(
            i,
            b.target,
            positive(o, b[FEATURES]),
            o["threshold"],
            s["url"],
            s["sha256"],
            "Hungary vs Cleveland, cp minus one, zero BP/chol missing",
            train_matches=len(keys(a[FEATURES]) & keys(b[FEATURES])),
        )
    if i in (9, 19):
        path = RAW / "tabular/heart_disease.csv"
        f = pd.read_csv(path, na_values="?")
        names = o["imputer"].feature_names_in_.tolist()
        digest = sha(path)
        if i == 9:
            path2 = RAW / "uci_datasets/heart_cleveland.csv"
            dup = pd.read_csv(path2, header=None, names=f.columns, na_values="?")
            dup.target = (dup.target > 0).astype(int)
            require(
                np.allclose(dup.to_numpy(float), f.to_numpy(float), equal_nan=True),
                "Cleveland copy",
            )
            f = pd.concat([dup, f], ignore_index=True)
            digest = [sha(path2), digest]
        a, b = train_test_split(
            np.arange(len(f)), stratify=f.target, test_size=0.2, random_state=42
        )
        x = f[names]
        z = o["imputer"].transform(x)
        require(
            np.allclose(
                o["imputer"].statistics_, clone(o["imputer"]).fit(x).statistics_
            ),
            "median mismatch",
        )
        require(
            np.allclose(o["scaler"].mean_, (z if i == 9 else z[a]).mean(0)),
            "scale mismatch",
        )
        z = o["scaler"].transform(z)
        p = positive(o, z)
        if i == 19:
            refit = clone(o["model"]).fit(z[a], f.target.iloc[a])
            require(
                np.array_equal(p, refit.predict_proba(z)[:, 1]), "HGB reconstruction"
            )
            require(
                not np.allclose(
                    o["imputer"].statistics_,
                    clone(o["imputer"]).fit(x.iloc[a]).statistics_,
                ),
                "training medians indistinguishable",
            )
        return record(
            i,
            f.target.iloc[b],
            p[b],
            0.5,
            "Cleveland target >0",
            digest,
            "reconstructed stratified seed 42 test 20%",
            train_matches=len(keys(x.iloc[a]) & keys(x.iloc[b])),
            duplicate_test_rows=int(
                pd.util.hash_pandas_object(x.iloc[b], index=False)
                .isin(keys(x.iloc[a]))
                .sum()
            ),
            full_medians_match=True,
            order_match=names == o["feature_names"],
            refit_exact=i == 19,
        )
    if i in (22, 23, 24):
        task = o["task"]
        f, c, s, g = load_task(task, BASE / "MedTwinAI-phase21/data" if i == 23 else D)
        a, v, b = split_task(task, f, c, g)
        require(
            c == o["feature_order"] and s["sha256"] == o["dataset"]["sha256"],
            "phase22 contract",
        )
        x = f.iloc[b][c]
        return record(
            i,
            f.target.iloc[b],
            positive(o, x.isna().astype(float) if o["missingness_only"] else x),
            o["threshold"],
            s["name"],
            s["sha256"],
            "phase22_tabular.split_task",
            train_matches=len(keys(f.iloc[np.r_[a, v]][c]) & keys(x)),
            test_duplicates=int(x.duplicated().sum()),
        )
    if i in (20, 21):
        task = "stroke" if i == 21 else "sepsis"
        data, _, digest = cohort(BASE / "MedTwinAI-v15", task)
        require(o["source_hash"] == digest, "v15 manifest")
        b = [r for r in data if group(r[0]) == "test"]
        x = np.array([r[1] for r in b], float)
        z = np.c_[np.where(np.isnan(x), o["median"], x), np.isnan(x)]
        p = 1 / (
            1
            + np.exp(-((z - o["center"]) / o["scale"] @ o["weights"] + o["intercept"]))
        )
        return record(
            i,
            [r[2] for r in b],
            p,
            o["threshold"],
            "NHANES 2015-16" if i == 21 else "PhysioNet 2019 B",
            digest,
            "v15_data.group, one row per subject",
            np.arange(len(b)),
            subject_overlap=0,
            median_hours_to_first_positive_label_among_hits=np.median(
                [r[3] - 6 for r, q in zip(b, p) if r[3] and q >= o["threshold"]]
            )
            if i == 20 and any(r[3] and q >= o["threshold"] for r, q in zip(b, p))
            else None,
        )
    if i in (27, 28):
        key = "sepsis" if i == 27 else "stroke-status"
        ids = read(R / f"manifests/{key}-splits.json")
        require(
            len(set(sum(ids.values(), []))) == sum(map(len, ids.values())),
            "patient leakage",
        )
        extra = {}
        if i == 27:
            by = {r.patient: r for r in sep.load_records(R)[0]}
            test = [by[k] for k in ids["test"]]
            x, y = sep.combine(test)
            groups = np.repeat(np.arange(len(test)), [len(r.target) for r in test])
            p = positive(o, x)
            alarms = p >= o["threshold"]
            events = [j for j, r in enumerate(test) if r.target.any()]
            extra = dict(
                event_patients=len(events),
                patients_with_detected_positive_hour=sum(
                    bool((alarms[groups == j] & test[j].target.astype(bool)).any())
                    for j in events
                ),
                false_alert_patients=sum(
                    bool(alarms[groups == j].any())
                    for j in range(len(test))
                    if j not in events
                ),
                site_metrics={
                    s: measure(y[mask], p[mask], o["threshold"], groups[mask])
                    for s in ("A", "B")
                    for mask in [np.array([r.site for r in test])[groups] == s]
                },
                sites={s: sum(r.site == s for r in test) for s in ("A", "B")},
            )
        else:
            f, manifest = stroke.joined(R)
            require(
                manifest == read(R / "manifests/stroke-status-files.json"),
                "NHANES hashes",
            )
            test = f.iloc[stroke.partitions(f)[0]["test"]]
            require(test.SEQN.tolist() == ids["test"], "respondents")
            groups = test.SEQN.to_numpy()
            x = test[list(o["feature_order"])]
            y = test.target
            p = positive(o, x)
        np.testing.assert_allclose(
            x,
            np.load(Path(row["artifact"]).with_name("replay.npz"))["inputs"],
            equal_nan=True,
        )
        return record(
            i,
            y,
            p,
            o["threshold"],
            "PhysioNet 2019 hours <=48" if i == 27 else "NHANES 2017-18",
            sha(R / f"manifests/{key}-files.json"),
            "Phase25 " + key + "-splits.json",
            groups,
            subject_overlap=0,
            **extra,
        )
    raise ValueError("unknown model")
