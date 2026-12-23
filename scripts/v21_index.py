"""Frozen compatibility index. Previous performance stays attached to its evaluated panel."""

from pathlib import Path
import json, hashlib
import joblib
from scripts.v167_policy import LIMIT
from scripts.v21_sources import OUT, ROOT


def load(k):
    return json.loads((OUT.parent / (k + ".json")).read_text(encoding="utf-8-sig"))


def verify(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError("candidate drift")
    return joblib.load(path)


def candidates():
    locks = {}
    for name, r in load("v170/nested").items():
        obj = verify(
            ROOT.parent / "MedTwinAI-v170" / (name + "_nested.joblib"),
            r["artifact_sha256"],
        )
        if (
            obj["threshold"] != r["threshold"]
            or list(obj["model"].feature_names_in_) != obj["features"]
        ):
            raise ValueError(name)
        locks[name] = dict(
            parent=r["parent"],
            weights=r["artifact_sha256"],
            threshold=r["threshold"],
            source=r["source_sha256"],
            features=obj["features"],
            estimator=type(obj["model"][-1]).__name__,
            acceptance=False,
        )
    ecg = load("v168/ecg_lock")
    obj = verify(ROOT.parent / "MedTwinAI-v166/v166_ecg.joblib", ecg["weights"])
    if ecg["threshold"] != 0.34 or ecg["weights"] != load("v170/ecg")["candidate"]:
        raise ValueError("ECG")
    locks["binary_ecg"] = dict(
        parent=26,
        weights=ecg["weights"],
        threshold=0.34,
        source=ecg["training"],
        estimator=type(obj["model"]).__name__,
        acceptance=False,
    )
    rule = load("v168/development_thresholds")["23"]
    r = load("v170/replay")["23"]
    if rule["development"]["threshold"] != 0.216 or rule["sha256"] != r["sha256"]:
        raise ValueError("cutoff")
    verify(Path(r["artifact"]), rule["sha256"])
    locks["cutoff"] = dict(
        parent=23,
        weights=rule["sha256"],
        threshold=0.216,
        source=r["dataset_sha256"],
        estimator="ExtraTrees",
        acceptance=False,
    )
    (OUT / "candidates.json").write_text(json.dumps(locks, indent=2) + "\n")


def run():
    old = load("v2/matrix")["originals"]
    stats = load("v170/statistics")
    probes = load("v21/probes")
    result = {}
    lines = [
        "# V2.1 original results",
        "",
        "A. Historical eligible benchmark summaries. A technical probe has no measured accuracy. Each tuple gives accuracy, sensitivity, specificity, AUROC and AP. Brackets give 95% intervals. See the [machine index](../ai/evaluation/v21/compatibility.json) for full hashes, confusion counts and conditional resampling units. Research decisions retain all earlier sites and replications in [V2](V2_MODEL_STATUS.md).",
        "",
        "ID | Model and SHA-256 | Technical / numerical / independent | Dataset and metrics | Remaining requirement",
        "---|---|---|---|---",
    ]
    train = [
        "generated renal",
        "UCI336",
        "CheXpert dev stub, training unknown",
        "generated diabetes",
        "OpenML37",
        "PTB-XL, exclusion list absent",
        "positional fusion",
        "UCI45 Cleveland",
        "Cleveland derivative",
        "generated liver",
        "ILPD",
        "synthetic ADR",
        "synthetic DDI",
        "synthetic response",
        "synthetic presentation",
        "PneumoniaMNIST",
        "synthetic sepsis",
        "synthetic stroke",
        "Cleveland derivative",
        "PhysioNet 2019",
        "NHANES 2015-16",
        "UCI336",
        "UCI529",
        "ILPD",
        "PneumoniaMNIST",
        "PTB-XL",
        "PhysioNet 2019",
        "NHANES 2017-18",
    ]
    routes = [
        "renal",
        "renal",
        "cxr",
        "pima",
        "pima",
        "ecg",
        "linked",
        "heart",
        "heart",
        "liver",
        "liver",
        "drug",
        "drug",
        "drug",
        "presentation",
        "pediatric",
        "onset",
        "incident",
        "heart",
        "onset",
        "survey",
        "renal",
        "symptom",
        "liver",
        "pediatric",
        "ecg",
        "onset",
        "survey",
    ]
    for k, r in load("v170/replay").items():
        i = int(k)
        a = old[k]
        metrics = {j: v for j, v in stats.items() if j.split("_")[0] == k}
        panels = a["historical_panels"]
        status = "PASS" if k not in probes or probes[k]["same_order"] else "BLOCKED"
        source = (
            "UCI45 Switzerland and VA"
            if i in (9, 19)
            else panels[0]["dataset"]
            if panels
            else "No eligible endpoint"
        )
        summary = []
        for name, p in metrics.items():

            def fmt(j):
                ci = p["ci95"][j]["interval"]
                return f"{p[j]:.3f} [{ci[0]:.3f},{ci[1]:.3f}]" if ci else "undefined"

            summary.append(
                name
                + " n="
                + str(p["n"])
                + " "
                + ", ".join(
                    map(
                        fmt,
                        ["accuracy", "sensitivity", "specificity", "auroc", "auprc"],
                    )
                )
            )
        label = " / ".join([status, a["performance"], a["independent"]])
        lines.append(
            f"{k} | {r['model_id']} {r['sha256']} | {label} | "
            + source
            + "<br>"
            + "<br>".join(summary)
            + " | "
            + a["required"]
        )
        result[k] = dict(
            name=r["model_id"],
            sha256=r["sha256"],
            technical=status,
            synthetic_probe=probes.get(k),
            performance=a["performance"],
            independent=a["independent"],
            failures=a["failures"],
            training_source=train[i - 1],
            training_population="unverified beyond source description",
            architecture=r.get("model")
            or {
                3: "ChestXrayModel",
                6: "ECGClassifier",
                25: "phase19 network cxr",
                26: "phase19 network ecg",
            }.get(i),
            feature_order=r["features"],
            preprocessing=r.get("preprocessing")
            or (
                r["features"]
                if i in (3, 16, 25)
                else "phase19_ptbxl.decode, 100 Hz 12 leads. Original training transform unverified"
                if i in (6, 26)
                else "13 tabular values followed by 256 ECG and 1024 CXR embedding values"
                if i == 7
                else "medication_ml engineered numeric feature row"
                if i in (12, 13, 14)
                else "see fitted pipeline in architecture"
            ),
            input_dtype="numeric arrays with source-specific categorical encoding. Verify against fitted names and source dictionary",
            training_exclusion_proven=False,
            operating_point_verified=r.get("metrics") is not None and i != 6,
            endpoint=a["task"],
            fitted_labels=probes.get(k, {}).get("classes", r.get("labels") or [0, 1]),
            threshold=r.get("metrics", {}).get("threshold"),
            horizon={
                17: "unknown",
                18: "unknown",
                20: "next 12 hours",
                21: "prior status",
                27: "hourly challenge label",
                28: "prior status",
            }.get(i, "no prospective horizon verified"),
            modality={
                3: "CXR",
                6: "ECG",
                7: "tabular plus ECG256 and CXR1024",
                16: "CXR",
                25: "CXR",
                26: "ECG",
                27: "hourly",
            }.get(i, "tabular"),
            units_and_types="V21_DATASET_COMPATIBILITY.md route dictionary, unresolved where absent",
            identity="custodian patient key across sites plus encounter and study provenance",
            exposed=panels,
            minimum_per_class_per_site=385 if i in LIMIT else None,
            floors=LIMIT.get(i),
            route=routes[i - 1],
            permission="no approved untouched panel",
            blocker=a["missing"] or a["required"],
            recovery=a["required"],
            replay=metrics,
        )
    (OUT / "compatibility.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )
    Path("docs/V21_MODEL_RESULTS.md").write_text(
        "\n".join(lines) + "\n", encoding="utf8"
    )
    candidates()


if __name__ == "__main__":
    run()
