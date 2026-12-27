"""Replay the exact pinned development refit without opening holdout outcomes for scoring."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.pipeline import make_pipeline
from scripts.v5_candidate import default_source, local_development, profile_keys
from scripts.v5_diabetes_review import explain_linear
from scripts.v5_evidence import read, require


def check(path, source_path=None):
    pin = read("candidate")
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == pin["sha256"], "refit digest")
    obj = joblib.load(BytesIO(raw))
    source, cols, train, holdout = local_development(source_path or default_source(), pin["source"])
    require(source["sha256"] == pin["source"] and cols == pin["features"] == obj["features"]
            and len(train) == pin["n"] and obj["research_only"] is True
            and obj["threshold"] == pin["cutoff"] and not profile_keys(train[cols]) & profile_keys(holdout[cols]),
            "development contract")
    x = train[cols].astype(float)
    original = obj["pipeline"]
    pipe = make_pipeline(original[0][0], original[0][1], original[1])
    require(np.array_equal(pipe.decision_function(x), original.decision_function(x)), "score drift")
    _, a, err = explain_linear(pipe, x, x)
    _, b, other = explain_linear(pipe, x.iloc[::2], x)
    _, repeat, _ = explain_linear(pipe, x, x)
    require(np.array_equal(a, repeat), "repeat drift")
    return dict(sha256=pin["sha256"], n=len(x), independent=False, units="log odds",
                max_error=max(err, other), repeat_equal=True,
                mean_absolute=dict(zip(cols, abs(a).mean(axis=0))),
                background_mean_absolute_shift=abs(a-b).mean(),
                leading_changes=int((abs(a).argmax(1) != abs(b).argmax(1)).sum()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("refit", type=Path)
    parser.add_argument("--source",type=Path,default=default_source())
    args=parser.parse_args()
    print(json.dumps(check(args.refit,args.source), allow_nan=False, indent=2))
