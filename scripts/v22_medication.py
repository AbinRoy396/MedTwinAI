"""Reconstruct synthetic training-label support. No fitting or patient data."""

import time, json
from pathlib import Path
from hashlib import sha256
import numpy as np
from ai.medication import medication_ml as old, verified_inference as med
from ai.model_artifacts import load_verified_joblib


def run():
    start = time.perf_counter()
    frame = old._generate_medication_dataset(n_samples=2400, seed=42)
    out = dict(
        seed=42,
        synthetic=True,
        rows=len(frame),
        rules=frame.co_prescribed_interaction_risk.value_counts().to_dict(),
    )
    for i, name in [(12, "ADR"), (13, "DDI"), (14, "OUTCOME")]:
        path = getattr(old, name + "_MODEL_PATH")
        labels = getattr(old, name + "_LABELS")
        bundle = load_verified_joblib(path)
        model = bundle["model"]
        if (
            list(model.feature_names_in_) != bundle["feature_names"]
            or bundle["labels"] != labels
        ):
            raise ValueError("schema drift")
        x = frame[bundle["feature_names"]].iloc[:32]
        expected = model.predict_proba(x)
        for j, (_, row) in enumerate(x.iterrows()):
            try:
                p = med._probabilities(bundle, row, labels)
            except med.MedicationEvidenceError:
                if i != 13:
                    raise
                continue
            if i == 13:
                raise AssertionError("DDI escaped withholding")
            np.testing.assert_array_equal(
                [p[k] for k in model.classes_], expected[j].round(4)
            )
        out[i] = dict(
            sha256=sha256(path.read_bytes()).hexdigest(),
            classes=list(model.classes_),
            declared=labels,
            features=len(x.columns),
            reconstructed=frame[name.lower() + "_label"].value_counts().to_dict(),
            stored_test=bundle["metrics"]["class_distribution"],
            checks=32,
            adapter="WITHHELD" if i == 13 else "PASS",
        )
    out["seconds"] = time.perf_counter() - start
    Path("ai/evaluation/v22/medication.json").write_text(
        json.dumps(out, indent=2) + "\n"
    )


if __name__ == "__main__":
    run()
