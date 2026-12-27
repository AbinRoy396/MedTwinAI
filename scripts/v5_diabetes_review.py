"""Offline development comparison using the public CSV mirror. No patient outputs."""
from hashlib import sha256
from pathlib import Path
import json
import sys

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, confusion_matrix, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import RobustScaler
from threadpoolctl import threadpool_limits
from scripts.v5_study import fit_selected, select_cut, LIMIT

SOURCE = "06f5b7c2cd7bca686fda4f92eab5f61e7ff6426a9acefa2e3dda04fc54293cf5"
ROOT = Path(__file__).resolve().parents[1] / "ai/evaluation/v5"


def development(path):
    from io import BytesIO

    raw = path.read_bytes().replace(b"\r\n", b"\n").rstrip(b"\n") + b"\n"
    if sha256(raw).hexdigest() != SOURCE:
        raise ValueError("unrecognized public mirror")
    names = json.loads((ROOT / "candidate.json").read_text())["features"]
    f = pd.read_csv(BytesIO(raw), names=names + ["target"], dtype=float)
    f[names[1:6]] = f[names[1:6]].replace(0, np.nan)
    if len(f) != 768 or f.duplicated(names).any() or set(f.target) != {0, 1}:
        raise ValueError("dataset mismatch")
    train, _ = train_test_split(f, test_size=.25, stratify=f.target, random_state=42)
    x = train[names]
    return x, train.target.to_numpy(int), pd.util.hash_pandas_object(x, index=False).to_numpy()


def explain_linear(pipe, background, examples):
    """Exact interventional linear SHAP on log odds after per-column preprocessing."""
    if (list(background) != list(pipe.feature_names_in_) or list(examples) != list(background)
            or not len(background) or not len(examples)
            or tuple(type(step) for _, step in pipe.steps) != (SimpleImputer, RobustScaler, LogisticRegression)
            or pipe[0].add_indicator or tuple(pipe.classes_) != (0, 1)):
        raise ValueError("unsupported explanation contract")
    weights = pipe[-1].coef_[0]
    center = pipe[:-1].transform(background).mean(axis=0)
    if len(center) != len(examples.columns):
        raise ValueError("feature mapping changed")
    base = pipe[-1].intercept_[0] + center @ weights
    contributions = (pipe[:-1].transform(examples) - center) * weights
    errors = abs(base + contributions.sum(axis=1) - pipe.decision_function(examples))
    if not np.isfinite(errors).all() or errors.max() > 1e-9:
        raise ValueError("invalid explanation")
    return float(base), contributions, float(errors.max())


def metrics(y, p, cut):
    tn, fp, fn, tp = confusion_matrix(y, p >= cut).ravel()
    return dict(fp=int(fp), fn=int(fn), sensitivity=tp/(tp+fn), specificity=tn/(tn+fp),
                auroc=roc_auc_score(y, p), ap=average_precision_score(y, p),
                brier=brier_score_loss(y, p))


def risk_curve(y, p, cut, age):
    """Fixed retrospective coverage, including every withheld label."""
    if (y.ndim != 1 or not len(y) or not set(y) <= {0, 1}
            or any(v.shape != y.shape or not np.isfinite(v).all() for v in (age, p, cut))
            or any(np.any((v < 0) | (v > 1)) for v in (p, cut))):
        raise ValueError("invalid panel")
    order = np.argsort(-abs(p-cut), kind="stable")
    curve = []
    for target in (100, 95, 90, 80, 70):
        keep = np.zeros(len(y), dtype=bool)
        keep[order[:len(y)*target//100]] = True
        if not keep.any():
            raise ValueError("insufficient panel")
        decision = p >= cut
        fp = int((keep & decision & (y == 0)).sum())
        fn = int((keep & ~decision & (y == 1)).sum())
        subgroups = {}
        for key, mask in (("under60", age < 60), ("older", age >= 60)):
            subgroups[key] = dict(n=int(mask.sum()), withheld=int((mask & ~keep).sum()),
                                  abstention=float((~keep[mask]).mean()) if mask.any() else None)
        curve.append(dict(target_percent=target, coverage=float(keep.mean()), retained=int(keep.sum()),
                          fp=fp, fn=fn, retained_risk=(fp+fn)/int(keep.sum()),
                          withheld_positive=int((~keep & (y == 1)).sum()),
                          withheld_negative=int((~keep & (y == 0)).sum()),
                          full_panel_correct=int((keep & (decision == y)).sum()),
                          subgroups=subgroups))
    return curve


def study(path):
    x, y, g = development(path)
    scores = np.zeros((2, len(y)))
    cuts = np.zeros_like(scores)
    importance, shifts, errors, flips = [], [], [], []
    for a, b in StratifiedGroupKFold(5, shuffle=True, random_state=500).split(x, y, g):
        if set(g[a]) & set(g[b]):
            raise ValueError("profile overlap")
        reference, config = fit_selected(x, y, g, a, 4)
        train, test = x.iloc[a], x.iloc[b]
        scores[0, b] = reference.predict_proba(test)[:, 1]
        cuts[0, b] = config["cutoff"]
        model = make_pipeline(SimpleImputer(strategy="median"), RobustScaler(),
                              LogisticRegression(C=.05, max_iter=1000))
        folds = list(StratifiedGroupKFold(4, shuffle=True, random_state=501).split(train, y[a], g[a]))
        inner = cross_val_predict(model, train, y[a], cv=folds, method="predict_proba")[:, 1]
        cuts[1, b], _ = select_cut(y[a], inner, np.zeros(len(a)), LIMIT[4])
        model.fit(train, y[a])
        scores[1, b] = model.predict_proba(test)[:, 1]
        _, phi, error = explain_linear(model, train, test)
        _, alt, _ = explain_linear(model, train.iloc[::2], test)
        importance.append(abs(phi).mean(axis=0))
        shifts.append(abs(phi-alt).mean(axis=0))
        errors.append(error)
        perturbed = test.copy()
        perturbed["glucose"] += 1
        _, moved, _ = explain_linear(model, train, perturbed)
        if not np.array_equal(moved[:, 2:], phi[:, 2:]):
            raise ValueError("unrelated attribution drift")
        flips.append(int((np.argmax(abs(phi), axis=1) != np.argmax(abs(moved), axis=1)).sum()))
    rng = np.random.default_rng(817)
    delta = (scores[1]-y)**2 - (scores[0]-y)**2
    boot = rng.choice(delta, (2000, len(y))).mean(axis=1)
    return dict(selective={key: risk_curve(y, scores[i], cuts[i], x.age.to_numpy())
                           for i, key in enumerate(("reference", "stronger_l2"))},
                source_sha256=SOURCE, n=len(y), independent=False, promoted=False,
                reference=metrics(y, scores[0], cuts[0]), stronger_l2=metrics(y, scores[1], cuts[1]),
                paired_brier_difference_interval=np.quantile(boot, [.025,.975]).tolist(),
                mean_absolute_log_odds=dict(zip(x, np.mean(importance, axis=0))),
                fold_sd=dict(zip(x, np.std(importance, axis=0))),
                background_shift=dict(zip(x, np.mean(shifts, axis=0))),
                top_feature_changes=sum(flips), max_reconstruction_error=max(errors))


if __name__ == "__main__":
    with threadpool_limits(1):
        print(json.dumps(study(Path(sys.argv[1])), indent=2, allow_nan=False))
