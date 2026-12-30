"""Offline technical replay. No clinical payloads, retraining or outcome scoring."""
import json
import time

import numpy as np
import pandas as pd

from ai.medication import verified_inference as med
from ai.model_artifacts import load_verified_joblib
from scripts.v5_evidence import read, require


def replay():
    rows = []
    for index, path, expected in (
        (12, med.ADR_MODEL_PATH, med.ADR_LABELS),
        (13, med.DDI_MODEL_PATH, med.DDI_LABELS),
        (14, med.OUTCOME_MODEL_PATH, med.OUTCOME_LABELS),
    ):
        pin = read("model_registry")[index-1]
        require(pin["name"] == "release:" + path.name, "identity")
        start = time.perf_counter()
        bundle = load_verified_joblib(path, deployment_digest=pin["sha256"])
        loaded = time.perf_counter()
        model = bundle["model"]
        names = list(model.feature_names_in_)
        require(names == bundle["feature_names"] and list(model.classes_) == pin["fitted_labels"]
                and bundle["labels"] == expected, "metadata")
        missing = sorted(set(expected) - set(model.classes_))
        require(missing == (["minor"] if index == 13 else []), "unexpected class change")
        for v in (0., 1., 2.):
            row = pd.Series(v, index=names)
            try:
                result = med._probabilities(bundle, row, expected)
            except med.MedicationEvidenceError:
                if not missing:
                    raise
                continue
            require(not missing, "missing class accepted")
            raw = model.predict_proba(row.to_frame().T)[0]
            require(list(result) == expected and np.allclose(
                [result[k] for k in model.classes_], raw, rtol=0, atol=.000051), "mapping")
        rows.append(dict(id=index, sha256=pin["sha256"], synthetic_rows=3, missing=missing,
                         adapter="withheld" if missing else "mapped", features=len(names),
                         load_seconds=loaded-start, check_seconds=time.perf_counter()-loaded))
    return dict(combined="withheld", clinical=False, checks=rows)


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2, allow_nan=False))
