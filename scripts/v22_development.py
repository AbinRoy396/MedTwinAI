"""Matched development folds with train-only transforms. No deployable artifacts."""

import json, time
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import (
    StandardScaler,
    PolynomialFeatures,
    QuantileTransformer,
)
from sklearn.ensemble import RandomForestClassifier
from threadpoolctl import threadpool_limits
from scripts.v170_nested import v
from scripts.v170_stats import summary
from scripts.v2_development import fit
from scipy.stats import binomtest


def study(x, y, g, key, source):
    folds = list(StratifiedGroupKFold(5, shuffle=True, random_state=170).split(x, y, g))
    cols = list(x.columns)
    variants = {"baseline": x}
    if key == "ckd":
        variants.update(
            median=x, history=x[["age", "bp", "htn", "dm", "cad"]], without_flags=x
        )
    if key == "liver":
        variants.update(robust=x, interactions=x, forest=x)
    if key in ("heart", "diabetes"):
        variants.update(interactions=x, trees=x)
    if key == "stroke":
        variants.update(age=x.iloc[:, [0]], reweight=x)
    out = dict(
        sha256=source,
        features=cols,
        rows=len(y),
        positive=int(sum(y)),
        distinct=len(set(g)),
        methods={},
    )
    for name, z in variants.items():
        start = time.perf_counter()
        scores = np.empty(len(y))
        importance = []
        for a, b in folds:
            if set(g[a]) & set(g[b]):
                raise ValueError("overlap")
            steps = [
                SimpleImputer(
                    strategy="median" if name == "median" else "mean",
                    add_indicator=name != "without_flags",
                )
            ]
            if name == "robust":
                steps.append(
                    QuantileTransformer(
                        n_quantiles=50, output_distribution="normal", random_state=220
                    )
                )
            steps.append(StandardScaler())
            if name == "interactions":
                steps.extend(
                    [
                        PolynomialFeatures(interaction_only=True, include_bias=False),
                        StandardScaler(),
                    ]
                )
            steps.append(
                LogisticRegression(C=0.25, class_weight="balanced", max_iter=2000)
            )
            if name == "forest":
                steps[-1] = RandomForestClassifier(
                    n_estimators=160,
                    min_samples_leaf=6,
                    class_weight="balanced",
                    random_state=220,
                    n_jobs=1,
                )
            model = fit() if name == "trees" else make_pipeline(*steps)
            kw = {}
            if name == "reweight":
                kw["logisticregression__sample_weight"] = np.where(
                    (z.iloc[a, 0] < 60) & (y[a] == 1), 2.0, 1.0
                )
            model.fit(z.iloc[a], y[a], **kw)
            scores[b] = model.predict_proba(z.iloc[b])[:, 1]
            if name == "baseline":
                rng = np.random.default_rng(220)
                shifts = []
                for col in cols:
                    perm = z.iloc[b].copy()
                    perm[col] = rng.permutation(perm[col].to_numpy())
                    q = model.predict_proba(perm)[:, 1]
                    shifts.append(
                        float(np.mean((q - y[b]) ** 2 - (scores[b] - y[b]) ** 2))
                    )
                importance.append(shifts)
        if name == "baseline":
            base = scores.copy()
        wins = int((((scores >= 0.5) == y) & ((base >= 0.5) != y)).sum())
        losses = int((((scores >= 0.5) != y) & ((base >= 0.5) == y)).sum())
        m = dict(
            seconds=time.perf_counter() - start,
            summary=summary(y, scores, 0.5, g),
            wins=wins,
            losses=losses,
            permutation_brier_by_fold=importance,
        )
        if wins + losses and len(set(g)) == len(y):
            m["row_mcnemar"] = binomtest(wins, wins + losses).pvalue
        if key == "stroke":
            for label, mask in [
                ("under60", x.iloc[:, 0].to_numpy() < 60),
                ("older", x.iloc[:, 0].to_numpy() >= 60),
            ]:
                m[label] = summary(y[mask], scores[mask], 0.5, g[mask])
        out["methods"][name] = m
        print(key, name, round(m["summary"]["auroc"], 4), flush=True)
    return out


def run():
    results = {}
    path = Path("ai/evaluation/v22/development.json")

    def record(k, x, y, source, g=None):
        if g is None:
            g = pd.util.hash_pandas_object(x, index=False).to_numpy()
        results[k] = study(x, y, g, k, source)
        path.write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")

    for i, k in [(10, "liver"), (1, "ckd"), (4, "diabetes")]:
        _, s, c, a, b = v.public(i)
        if i != 4:
            f, cols, _, g = v.load_task(k, v.D)
            _, _, test = v.split_task(k, f, cols, g)
            a = a[
                ~pd.util.hash_pandas_object(a[c], index=False).isin(
                    v.keys(f.iloc[test][c])
                )
            ]
        v.require(
            not v.keys(a[c]) & v.keys(b[c])
            and s["sha256"] == v.ROWS[str(i)]["dataset_sha256"],
            "source",
        )
        record(k, a[c], a.target.to_numpy(), s["sha256"])
    src = v.RAW / "tabular/heart_disease.csv"
    v.require(v.sha(src) == v.ROWS["19"]["dataset_sha256"], "source")
    f = pd.read_csv(src, na_values="?")
    record(
        "heart", f.iloc[:, :-1].astype(float), (f.target > 0).to_numpy(int), v.sha(src)
    )
    old = v.read("ai/v15/stroke.json")
    train = [
        r
        for r in v.training_stroke(v.BASE / "MedTwinAI-v15", v.Counter())
        if v.group(r[0]) == "train"
    ]
    record(
        "stroke",
        pd.DataFrame([r[1] for r in train], columns=old["features"], dtype=float),
        np.array([r[2] for r in train]),
        old["source_hash"],
        np.array([r[0] for r in train]),
    )


if __name__ == "__main__":
    with threadpool_limits(1):
        run()
