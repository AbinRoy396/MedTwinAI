"""Development experiments, then one frozen comparison on new cohorts."""

from scripts.v163 import *
from scripts.v15_data import stroke as training_stroke
from collections import Counter
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from scripts.phase25_fetch_sepsis import read as fetch


def summary(x):
    # Per-lead voltage and first-difference summaries, no across-subject normalization.
    return np.hstack(
        [
            np.stack(
                [
                    v.std(2),
                    v.min(2),
                    v.max(2),
                    np.abs(v).mean(2),
                    np.quantile(v, 0.95, axis=2) - np.quantile(v, 0.05, axis=2),
                ],
                2,
            ).reshape(len(x), -1)
            for v in (x, np.diff(x, axis=2))
        ]
    )


def waves(test):
    rec, classes, manifest = ecg_source()
    old = {k for part in pt.select(rec, classes).values() for k, _ in part}
    used = {r["patient_id"] for r in rec if r["filename_lr"] in old}
    seen = {manifest[k + ".dat"] for k in old}
    root = RAW / "ptbxl"
    x, y, digests = [], [], []
    excluded = Counter()
    for r in rec:
        fold = int(r["strat_fold"])
        if (fold == 10) != test or fold == 9:
            continue
        k = r["filename_lr"]
        if r["patient_id"] in used or manifest[k + ".dat"] in seen:
            excluded["prior_or_repeat"] += 1
            continue
        if not (root / (k + ".dat")).exists():
            continue
        labels = {classes[c] for c in ast.literal_eval(r["scp_codes"]) if c in classes}
        if not labels or ("NORM" in labels and len(labels) > 1):
            excluded["ambiguous"] += 1
            continue
        try:
            raw = [(root / (k + ext)).read_bytes() for ext in (".hea", ".dat")]
            hs = [hashlib.sha256(b).hexdigest() for b in raw]
            require(hs == [manifest[k + e] for e in (".hea", ".dat")], "checksum")
            signal = pt.decode(*raw)
        except (FileNotFoundError, ValueError):
            excluded["invalid_or_unverified"] += 1
            continue
        used.add(r["patient_id"])
        seen.add(hs[1])
        x.append(signal)
        y.append(int("NORM" not in labels))
        digests.extend(hs)
    return (
        np.stack(x),
        np.array(y),
        hashlib.sha256("".join(digests).encode()).hexdigest(),
        used,
        seen,
        dict(excluded),
    )


def survey():
    frames = []
    hashes = {}
    for part, cols in dict(
        DEMO=["RIDAGEYR", "RIAGENDR", "RIDSTATR"],
        BMX=["BMXBMI"],
        BPQ=["BPQ020"],
        MCQ=["MCQ160F"],
    ).items():
        path = PRIVATE / (part + "_H.xpt")
        if not path.exists() or not path.stat().st_size:
            raw = fetch(
                "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2013/DataFiles/"
                + path.name,
                12000000,
            )
            require(raw.startswith(b"HEADER"), "CDC XPT")
            path.write_bytes(raw)
        hashes[part + "_H.xpt"] = sha(path)
        require(
            sha(path) == read("scripts/v163_pins.json")["nhanes"][path.name],
            "survey digest",
        )
        frames.append(
            pd.read_sas(path, format="xport").set_index("SEQN", verify_integrity=True)[
                cols
            ]
        )
    f = frames[0].join(frames[1:])
    f = f[
        f.RIDAGEYR.between(20, 80)
        & (f.RIDSTATR == 2)
        & f.RIAGENDR.isin([1, 2])
        & f.MCQ160F.isin([1, 2])
    ]
    x = np.array(
        [
            f.RIDAGEYR,
            f.RIAGENDR,
            f.BMXBMI.where(f.BMXBMI.between(10, 100)),
            f.BPQ020.map({1: 1, 2: 0}),
        ]
    ).T
    return x, (f.MCQ160F == 1).to_numpy(int), hashes, set(f.index)


def experiment(key, parents, x, y, features, source):
    trials = {}
    cv = StratifiedKFold(5, shuffle=True, random_state=163)
    for name, est in [
        (
            "logit",
            make_pipeline(
                SimpleImputer(add_indicator=True),
                StandardScaler(),
                LogisticRegression(C=0.1, max_iter=1500),
            ),
        ),
        (
            "trees",
            ExtraTreesClassifier(
                n_estimators=200, min_samples_leaf=4, random_state=163, n_jobs=2
            ),
        ),
    ]:
        model = (
            make_pipeline(SimpleImputer(add_indicator=True), est)
            if name == "trees"
            else est
        )
        p = cross_val_predict(model, x, y, cv=cv, method="predict_proba")[:, 1]
        grid = np.unique(np.r_[0.5, np.quantile(p, np.arange(0.05, 1, 0.025))])

        def quality(t):
            a = (p[y == 1] >= t).mean()
            b = (p[y == 0] < t).mean()
            return (min(a, b), a + b)

        t = float(max(grid, key=quality))
        trials[name] = (model, measure(y, p, t))
    pick = max(trials, key=lambda k: trials[k][1]["auroc"])
    model, m = trials[pick]
    path = PRIVATE / f"v163_{key}.joblib"
    joblib.dump(
        dict(
            model=model.fit(x, y),
            threshold=m["threshold"],
            features=features,
            version=path.stem,
        ),
        path,
    )
    return dict(
        parents=parents,
        artifact=path.name,
        sha256=sha(path),
        development=source,
        chosen=pick,
        trials={k: v[1] for k, v in trials.items()},
        status="development only",
    )


def run():
    require(not PRIVATE.is_relative_to(Path.cwd()), "private candidates")
    base = read(OUT / "fresh_evaluation_results.json")
    require(
        all(r.get("status") in ("PASS", "FAIL", "BLOCKED") for r in base.values()),
        "baseline incomplete",
    )
    results = {}
    for i, name, parents in [
        (1, "ckd", [1]),
        (4, "pima", [4, 5]),
        (10, "ilpd", [10, 11, 24]),
    ]:
        f, s, c, a, b = public(i)
        if i == 10:
            u, features, _, g = load_task("liver", D)
            _, _, test = split_task("liver", u, features, g)
            a = a[
                ~pd.util.hash_pandas_object(a[c], index=False).isin(
                    keys(u.iloc[test][c])
                )
            ]
        results[name] = experiment(
            name,
            parents,
            a[c],
            a.target.to_numpy(),
            c,
            s["url"]
            + " development only, public test and applicable Phase22 liver test excluded",
        )
    f = pd.read_csv(RAW / "tabular/heart_disease.csv", na_values="?")
    a, _ = train_test_split(f, stratify=f.target, test_size=0.2, random_state=42)
    results["heart"] = experiment(
        "heart",
        [9, 19],
        a.drop(columns="target"),
        a.target.to_numpy(),
        list(a.columns.drop("target")),
        "single Cleveland copy, seed42 training 80%, fold-local imputation",
    )
    data = list(training_stroke(BASE / "MedTwinAI-v15", Counter()))
    train = [r for r in data if group(r[0]) != "test"]
    original = read("ai/v15/stroke.json")
    results["stroke"] = experiment(
        "stroke",
        [21],
        np.array([r[1] for r in train], float),
        np.array([r[2] for r in train]),
        original["features"],
        "NHANES I train + validation, distinct respondents",
    )
    x, y, h, used, seen, errors = waves(False)
    results["ecg"] = experiment(
        "ecg",
        [26],
        summary(x),
        y,
        "v163_candidates.summary PTB-XL lead order",
        dict(folds="1-8 outside original benchmark", hash=h, exclusions=errors),
    )
    save("model_improvement_experiments.json", results)
    for key, i in [("ecg", 26), ("stroke", 21)]:
        result = results[key]
        path = PRIVATE / result["artifact"]
        require(sha(path) == result["sha256"], "candidate changed")
        candidate = joblib.load(path)
        row = base[str(i)]
        require(sha(row["artifact"]) == row["sha256"], "original changed")
        if key == "ecg":
            x, y, h, people, signals, errors = waves(True)
            require(len(people - used) == len(signals - seen) == len(y), "ECG overlap")
            require(h == read("scripts/v163_pins.json")["ecg"], "ECG test changed")
            model = network("ecg")
            model.load_state_dict(
                torch.load(row["artifact"], map_location="cpu", weights_only=True)
            )
            with torch.inference_mode():
                p = model.eval()(torch.tensor(x)).sigmoid().numpy().ravel()
            t = 0.5
            x = summary(x)
            dataset = "PTB-XL 1.0.3 unused local fold 10"
            result["test_exclusions"] = errors
        else:
            x, y, h, ids = survey()
            require(
                not ids & {int(r[0].split("/")[-1]) for r in data}, "survey overlap"
            )
            z = np.c_[np.where(np.isnan(x), original["median"], x), np.isnan(x)]
            p = 1 / (
                1
                + np.exp(
                    -(
                        (z - original["center"])
                        / original["scale"]
                        @ original["weights"]
                        + original["intercept"]
                    )
                )
            )
            t = original["threshold"]
            dataset = "CDC NHANES 2013-14 H, prior stroke"
        for tag, q, cut in [
            ("original", p, t),
            ("candidate", positive(candidate, x), candidate["threshold"]),
        ]:
            result[tag] = record(
                key + tag,
                y,
                q,
                cut,
                dataset,
                h,
                "new subject-disjoint comparison",
                np.arange(len(y)),
                subject_overlap=0,
            )
        result["status"] = "IMPROVED CANDIDATE experiment, no promotion"
        save("model_improvement_experiments.json", results)
        print(
            key,
            len(y),
            result["original"]["metrics"]["accuracy"],
            result["candidate"]["metrics"]["accuracy"],
        )


if __name__ == "__main__":
    with threadpool_limits(2):
        run()
