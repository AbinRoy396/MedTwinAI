"""Refit the selected development procedure. Never writes to release roots."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
from scripts.v170_nested import v
from scripts.v5_study import OUT, fit_selected, save


def run():
    result=json.loads((OUT/"diabetes.json").read_text())
    _,source,cols,train,holdout=v.public(4)
    if (result["failures"] or source["sha256"]!=result["source"] or cols!=result["features"]
            or v.keys(train[cols]) & v.keys(holdout[cols])):
        raise ValueError("data contract")
    x=train[cols].astype(float)
    y=train.target.to_numpy()
    groups=pd.util.hash_pandas_object(train[cols],index=False).to_numpy()
    model,meta=fit_selected(x,y,groups,np.arange(len(y)),4)
    buf=BytesIO()
    joblib.dump(dict(pipeline=model,threshold=meta["cutoff"],features=cols,research_only=True),buf)
    raw=buf.getvalue()
    restored=joblib.load(BytesIO(raw))
    fixture=pd.DataFrame(np.zeros((2,len(cols))),columns=cols)
    fixture.iloc[1,:]=np.nan
    if not np.array_equal(model.predict_proba(fixture),restored["pipeline"].predict_proba(fixture)):
        raise ValueError("serialization drift")
    dest=Path("D:/MedTwinAI-v5/development")
    dest.mkdir(exist_ok=True)
    with (dest/"diabetes.joblib").open("xb") as out:
        out.write(raw)
    save("candidate",dict(**meta,sha256=sha256(raw).hexdigest(),bytes=len(raw),features=cols,
         n=len(y),source=source["sha256"],eligible_for_clinical_use=False,independent=False,
         replay="two synthetic rows",stage="development refit only"))


if __name__=="__main__":
    with threadpool_limits(1):
        run()
