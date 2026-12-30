"""Refit the selected development procedure. Never writes to release roots."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import tempfile
import time
import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from threadpoolctl import threadpool_limits
from ai.train_public_diseases import diabetes, exclusion_counts
from scripts.v5_study import OUT, fit_selected
from scripts import v5_experiment


ROOT = Path(__file__).resolve().parents[1]


def default_source():
    return Path(os.getenv("V163_UCI", Path(tempfile.gettempdir()) / "medtwin-eval-sources")) / "diabetes.arff"


def local_development(path, digest):
    """Apply the original public diabetes exclusion and split procedure locally."""
    if sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError("source digest")
    frame, source, _ = diabetes(local=path)
    if source["sha256"] != digest:
        raise ValueError("source changed")
    cols = list(frame.columns.drop("target"))
    unique, _ = exclusion_counts(frame, cols)
    train, holdout = train_test_split(unique, test_size=.25, stratify=unique.target, random_state=42)
    return source, cols, train, holdout


def profile_keys(frame):
    return set(pd.util.hash_pandas_object(frame, index=False))


def destination_check(artifact, receipt, manifest=None):
    artifact, receipt = artifact.resolve(), receipt.resolve()
    if artifact.is_relative_to(ROOT) or artifact == receipt:
        raise ValueError("private candidate must be outside the repository")
    if receipt.is_relative_to(ROOT/"ai/models"):
        raise ValueError("receipt must be outside the runtime model directory")
    destinations = (artifact, receipt) if manifest is None else (artifact, receipt, manifest.resolve())
    if len(set(destinations)) != len(destinations):
        raise ValueError("experiment destinations must differ")
    if manifest is not None and manifest.resolve().is_relative_to(ROOT):
        raise ValueError("private manifest must be outside the repository")
    for dest in destinations:
        if dest.exists():
            raise FileExistsError(dest)
    return artifact, receipt


def write_candidate(artifact, receipt, raw, encoded, manifest=None, manifest_encoded=None):
    """Reserve both destinations exclusively and clean up only files created here."""
    created=[]
    try:
        with artifact.open("xb") as out:
            created.append(artifact)
            with receipt.open("x",encoding="utf8") as report:
                created.append(receipt)
                out.write(raw)
                report.write(encoded)
                if manifest is not None:
                    with manifest.open("x", encoding="utf8") as tracking:
                        created.append(manifest)
                        tracking.write(manifest_encoded)
    except Exception:
        for path in created:
            path.unlink(missing_ok=True)
        raise


def run(artifact, receipt=OUT/"candidate.json",
        study=OUT/"diabetes.json", source_path=None, manifest=None):
    artifact, receipt = destination_check(artifact, receipt, manifest)
    result=json.loads(study.read_text(encoding="utf8"))
    source,cols,train,holdout=local_development(source_path or default_source(),result["source"])
    if (result["failures"] or cols!=result["features"]
            or profile_keys(train[cols]) & profile_keys(holdout[cols])):
        raise ValueError("data contract")
    x=train[cols].astype(float)
    y=train.target.to_numpy()
    groups=pd.util.hash_pandas_object(train[cols],index=False).to_numpy()
    training_started=time.monotonic()
    model,meta=fit_selected(x,y,groups,np.arange(len(y)),4)
    training_seconds=time.monotonic()-training_started
    buf=BytesIO()
    joblib.dump(dict(pipeline=model,threshold=meta["cutoff"],features=cols,research_only=True),buf)
    raw=buf.getvalue()
    restored=joblib.load(BytesIO(raw))
    fixture=pd.DataFrame(np.zeros((2,len(cols))),columns=cols)
    fixture.iloc[1,:]=np.nan
    if not np.array_equal(model.predict_proba(fixture),restored["pipeline"].predict_proba(fixture)):
        raise ValueError("serialization drift")
    summary=dict(**meta,sha256=sha256(raw).hexdigest(),bytes=len(raw),features=cols,
         n=len(y),source=source["sha256"],eligible_for_clinical_use=False,independent=False,
         replay="two synthetic rows",stage="development refit only")
    encoded=json.dumps(summary,indent=2,allow_nan=False,default=lambda x:x.tolist())
    artifact.parent.mkdir(parents=True,exist_ok=True)
    receipt.parent.mkdir(parents=True,exist_ok=True)
    tracking = None
    if manifest is not None:
        original = next(row for row in json.loads(
            (ROOT/"ai/evaluation/v5/model_registry.json").read_text(encoding="utf8"))
            if row["id"] == 4)
        probe = sha256(model.predict_proba(fixture).tobytes()).hexdigest()
        # Construct the manifest from exact bytes before committing any destination.
        import contextlib
        with contextlib.ExitStack() as stack:
            scratch = Path(stack.enter_context(tempfile.TemporaryDirectory()))
            scratch_artifact, scratch_receipt = scratch/"artifact", scratch/"receipt"
            scratch_artifact.write_bytes(raw)
            scratch_receipt.write_text(encoded, encoding="utf8")
            paths = dict(artifact=scratch_artifact, receipt=scratch_receipt,
                         study=study, source=source_path or default_source())
            tracking = v5_experiment.create(paths, summary, training_seconds,
                                            original, probe, ROOT)
    artifact.parent.mkdir(parents=True,exist_ok=True)
    receipt.parent.mkdir(parents=True,exist_ok=True)
    if manifest is not None:
        manifest.parent.mkdir(parents=True, exist_ok=True)
    write_candidate(artifact, receipt, raw, encoded, manifest,
                    json.dumps(tracking, indent=2, allow_nan=False) if tracking else None)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact",type=Path,required=True)
    parser.add_argument("--receipt",type=Path,default=OUT/"candidate.json")
    parser.add_argument("--study",type=Path,default=OUT/"diabetes.json")
    parser.add_argument("--source",type=Path,default=default_source())
    parser.add_argument("--manifest",type=Path,help="private content-addressed experiment receipt")
    args=parser.parse_args()
    with threadpool_limits(1):
        run(args.artifact,args.receipt,args.study,args.source,args.manifest)
