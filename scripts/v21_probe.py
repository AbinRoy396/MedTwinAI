"""Synthetic interface probes only. No outcome labels, patients or predictions published."""

from pathlib import Path
import hashlib, json
import numpy as np
import pandas as pd
import joblib
from threadpoolctl import threadpool_limits

BASE = Path("ai/evaluation")


def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def probe(i, r):
    o = joblib.load(r["artifact"])
    m = o["model"]
    keys = r["features"]
    classes = m.classes_.tolist()
    if keys != o.get(
        "feature_names", o.get("feature_order", o.get("tabular_feature_names"))
    ):
        raise ValueError("schema")
    x = pd.DataFrame([np.zeros(len(keys)), np.ones(len(keys))], columns=keys)
    if i == 7:
        x = np.column_stack(
            [
                x,
                np.zeros((2, o["ecg_feature_dim"])),
                np.zeros((2, o["cxr_feature_dim"])),
            ]
        )
    elif i in (15, 17, 18):
        if hasattr(o["imputer"], "feature_names_in_"):
            if list(o["imputer"].feature_names_in_) != keys:
                raise ValueError("imputer order")
        else:
            x = x.to_numpy()
        x = o["scaler"].transform(o["imputer"].transform(x))
    elif list(m.feature_names_in_) != keys:
        raise ValueError("feature order")
    if x.shape[1] != r["width"]:
        raise ValueError("width")
    p = m.predict_proba(x)
    if (
        p.shape != (2, len(classes))
        or not np.isfinite(p).all()
        or not ((p >= 0) & (p <= 1)).all()
    ):
        raise ValueError("probability")
    np.testing.assert_allclose(p.sum(axis=1), 1)
    np.testing.assert_allclose(p, m.predict_proba(x), atol=1e-12, rtol=0)
    np.testing.assert_array_equal(m.predict(x), m.classes_[p.argmax(1)])
    adapter = None
    if i in (12, 13, 14):
        from ai.medication import verified_inference as med

        expected = {12: med.ADR_LABELS, 13: med.DDI_LABELS, 14: med.OUTCOME_LABELS}[i]
        for j in range(len(x)):
            try:
                aligned = med._probabilities(o, x.iloc[j], expected)
            except med.MedicationEvidenceError:
                if i != 13:
                    raise
                adapter = "WITHHELD"
                continue
            if i == 13:
                raise ValueError("incomplete classes accepted")
            np.testing.assert_array_equal([aligned[a] for a in classes], p[j].round(4))
            adapter = "ALIGNED"
    return dict(
        adapter=adapter,
        classes=classes,
        display_order=r["labels"],
        same_order=classes == r["labels"],
        width=x.shape[1],
        finite=True,
        repeated=True,
        synthetic_only=True,
    )


def run():
    rows = json.loads((BASE / "v170/replay.json").read_text())
    old = json.loads((BASE / "v2/replay.json").read_text())["results"]
    results = {}
    for key, r in rows.items():
        if digest(r["artifact"]) != r["sha256"] or r["sha256"] != old[key]["weights"]:
            raise ValueError(key)
        if not old[key]["scored"]:
            results[key] = probe(int(key), r)
            print(key, results[key], flush=True)
    if set(results) != {"7", "12", "13", "14", "15", "17", "18"}:
        raise ValueError("inventory")
    (BASE / "v21/probes.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    with threadpool_limits(1):
        run()
