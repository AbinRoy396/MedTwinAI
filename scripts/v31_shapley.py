"""Synthetic permutation Shapley estimates relative to zero at the estimator input."""
import json
from pathlib import Path
import numpy as np
import joblib
from threadpoolctl import threadpool_limits
from scripts.v31_probes import score
from scripts.v21_probe import digest


def explain(fn, x, seed=310, pairs=16):
    rng = np.random.default_rng(seed)
    orders = [rng.permutation(len(x)) for _ in range(pairs)]
    orders = np.stack(orders + [o[::-1] for o in orders])
    rank = np.argsort(orders, axis=1)
    design = x * (rank[:, None, :] < np.arange(len(x)+1)[None, :, None])
    p = fn(design.reshape(-1, len(x))).reshape(len(orders), len(x)+1)
    effects = np.take_along_axis(np.diff(p), rank, axis=1)
    np.testing.assert_allclose(effects.sum(axis=1), p[:, -1]-p[:, 0], atol=1e-10)
    first, second = np.split((effects[:pairs]+effects[pairs:])/2, 2)
    return dict(mean=effects.mean(axis=0).tolist(),
                split_max_delta=float(abs(first.mean(0)-second.mean(0)).max()),
                reconstruction_error=float(abs(effects.mean(0).sum()-p[0,-1]+p[0,0])))


def run():
    rows=json.loads(Path("ai/evaluation/v170/replay.json").read_text())
    results={}
    for i in [1,2,4,5,8,9,10,11,15,17,18,19,20,21,22,23,24,27,28]:
        r=rows[str(i)]
        path=Path(r["artifact"])
        if digest(path)!=r["sha256"]:
            raise ValueError(i)
        obj=json.loads(path.read_text()) if i in (20,21) else joblib.load(path)
        width=len(obj["features"]) if i in (20,21) else r["width"]
        target=np.random.default_rng(310+i).uniform(.1,.9,size=width)
        results[i]=explain(lambda batch:score(i,obj,batch)[:,-1],target)
    Path("ai/evaluation/v31/synthetic_shapley.json").write_text(json.dumps(results,indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    with threadpool_limits(1):
        run()
