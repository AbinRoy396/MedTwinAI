"""Post-replay audit. All scores stay private. No exposed data enter external preflight."""

import json
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
from scripts import v163 as b, v164 as v
from scripts.v170_fetch import ROOT
from scripts.v170_stats import summary
from scripts.v170_diabetes_pair import CUTOFF, WEIGHTS
from scripts.v169_report import load
from scripts.v170_evidence_gate import audit
from scripts.v170_ecg import paired, OUT


def save(key, data):
    (OUT / (key + ".json")).write_text(
        json.dumps(data, indent=2, allow_nan=False, default=lambda a: a.tolist()) + "\n"
    )


def heart(rows):
    f = pd.read_csv(v.RAW / "tabular/heart_disease.csv", na_values="?")
    c = f.columns[:-1]
    seen = v.keys(f[c].astype(float))
    for site in ("switzerland", "va"):
        path = v.CACHE / f"processed.{site}.data"
        b.require(b.sha(path) == v.PINS["heart"][site], "site")
        frame = pd.read_csv(path, names=f.columns, na_values="?").dropna(
            subset=["target"]
        )
        frame[["chol", "trestbps"]] = frame[["chol", "trestbps"]].replace(0, np.nan)
        z = frame.drop_duplicates(list(c), keep=False)
        z = z[~pd.util.hash_pandas_object(z[c].astype(float), index=False).isin(seen)]
        x = z[c].astype(float)
        seen.update(v.keys(x))
        y = (z.target > 0).to_numpy(int)
        for i in (9, 19):
            obj = v.original(i)
            imp = obj["imputer"]
            features = obj["scaler"].transform(
                imp.transform(x[list(imp.feature_names_in_)])
            )
            p = b.positive(obj, features)
            result = summary(y, p, 0.5)
            b.require(
                result["confusion_tn_fp_fn_tp"]
                == load("../v168/exposed_sites")[site][str(i)]["confusion_tn_fp_fn_tp"],
                "site drift",
            )
            rows[str(i) + "_" + site] = result


def pair(y, p, t, groups):
    _, g = np.unique(groups, return_inverse=True)
    rng = np.random.default_rng(170)
    out = {}
    for label, name, sign in (
        (1, "additional_misses", -1),
        (0, "avoided_false_positives", 1),
    ):
        flags = (p >= t) & (p < CUTOFF) & (y == label)
        counts = np.bincount(g, weights=flags)
        denom = np.bincount(g, weights=y == label)
        indices = rng.integers(len(denom), size=(2000, len(denom)))
        n = denom[indices].sum(1)
        good = n > 0
        change = sign * counts[indices].sum(1)[good] / n[good]
        out[name] = dict(
            count=int(flags.sum()),
            rate_delta=sign * flags.sum() / denom.sum(),
            ci95=np.quantile(change, [0.025, 0.975]),
        )
    return out


def run():
    fresh = b.read(ROOT / "baseline/fresh_evaluation_results.json")
    archived = load("fresh_evaluation_results")
    rows = {}
    b.require(len(fresh) == 28, "incomplete")
    for k, r in fresh.items():
        b.require(
            r["loaded"]
            and b.sha(r["artifact"]) == r["expected"] == archived[k]["sha256"],
            "hash",
        )
        r["legacy_screen"] = r.pop("status")
        if "metrics" not in r:
            continue
        data = np.load(ROOT / (k + ".npz"))
        prior = np.load(ROOT.parent / "MedTwinAI-v169" / (k + ".npz"))
        np.testing.assert_array_equal(data["truth"], prior["truth"])
        np.testing.assert_array_equal(data["decision"], prior["decision"])
        if k in ("9", "19", "6"):
            continue
        y, p, t = data["truth"], data["scores"], r["metrics"]["threshold"]
        groups = None
        if k == "3":
            groups = (
                pd.read_csv(b.cx.LABELS)
                .Path.str.extract(r"(patient\d+)", expand=False)
                .to_numpy()
            )
            for j, name in enumerate(r["labels"]):
                rows[k + "_" + name] = summary(y[:, j], p[:, j], t, groups)
            continue
        if k == "27":
            ids = b.read(b.R / "manifests/sepsis-splits.json")["test"]
            by = {rec.patient: rec for rec in b.sep.load_records(b.R)[0]}
            recs = [by[a] for a in ids]
            np.testing.assert_array_equal(np.concatenate([a.target for a in recs]), y)
            groups = np.repeat(np.arange(len(ids)), [len(a.target) for a in recs])
        if k == "23":
            f, c, _, g = b.load_task("diabetes_529", b.BASE / "MedTwinAI-phase21/data")
            _, _, test = b.split_task("diabetes_529", f, c, g)
            groups = g[test]
            np.testing.assert_array_equal(f.target.iloc[test], y)
            b.require(r["sha256"] == WEIGHTS and t < CUTOFF, "cutoff")
            save(
                "paired23",
                dict(
                    exposed=True,
                    patient_ids=False,
                    threshold=CUTOFF,
                    original_threshold=t,
                    profile_clusters=len(set(groups)),
                    sha256=WEIGHTS,
                    changes=pair(y, p, t, groups),
                    candidate=summary(y, p, CUTOFF, groups),
                ),
            )
        rows[k] = summary(y, p, t, groups)
        print(k, rows[k]["accuracy"], flush=True)
    heart(rows)
    save("replay", fresh)
    save("statistics", rows)
    gate = audit(load("decisions"), load("dataset_provenance"))
    save("baseline", gate)
    cnn = b.read(ROOT / "cnn.json")
    b.require(b.sha(ROOT / "cxr.pt") == cnn["sha256"], "cnn")
    arr = np.load(ROOT / "cnn.npz")
    check = np.load(ROOT / "25.npz")
    np.testing.assert_array_equal(arr["truth"], check["truth"])
    cnn.update(
        validation=summary(arr["val_truth"], arr["val_scores"], cnn["threshold"]),
        test=summary(arr["truth"], arr["scores"], cnn["threshold"]),
        changes=paired(
            arr["truth"], check["decision"], arr["scores"] >= cnn["threshold"]
        ),
    )
    save("cnn", cnn)


if __name__ == "__main__":
    with threadpool_limits(1):
        run()
