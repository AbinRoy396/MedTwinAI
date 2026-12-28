"""Original estimator interface and synthetic local perturbation checks only."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import torch
import numpy as np
import pandas as pd
from scripts import v163
from scripts.v21_probe import probe
from threadpoolctl import threadpool_limits


def score(i, obj, x):
    if isinstance(obj, torch.nn.Module):
        with torch.no_grad():
            z = obj(torch.as_tensor(x, dtype=torch.float32))
            if isinstance(z, tuple):
                z = z[0]
            return torch.sigmoid(z).numpy().reshape(len(x), -1)
    if i in (20, 21):
        z = np.c_[x, np.zeros_like(x)]
        return (1 / (1 + np.exp(-((z - obj["center"]) / obj["scale"]
                                  @ obj["weights"] + obj["intercept"]))))[:, None]
    m = obj.get("model", obj.get("estimator"))
    if hasattr(m, "feature_names_in_"):
        x = pd.DataFrame(x, columns=m.feature_names_in_)
    return m.predict_proba(x)


def audit(output):
    if output.exists():
        raise FileExistsError(output)
    torch.set_num_threads(2)
    out = {}
    rows = json.loads(Path("ai/evaluation/v170/replay.json").read_text())
    with TemporaryDirectory() as d:
        old = v163.OUT
        try:
            v163.OUT = Path(d)
            _, models = v163.inspect()
        finally:
            v163.OUT = old
    for i, obj in models.items():
        r = rows[str(i)]
        if i in (7,12,13,14,15,17,18):
            probe(i,r)
        shape = {3:(3,224,224),6:(12,1000),25:(1,28,28),26:(12,1000),16:(784,)}.get(i)
        if shape is None:
            shape = (len(obj["features"]) if i in (20,21) else r["width"],)
        unit = "estimator column"
        a = np.random.default_rng(310+i).uniform(.1,.9,size=shape)
        if i in (3,16,25):
            unit = "image quadrant"
            size = 224 if i==3 else 28
            masks = np.arange(4).reshape(2,2).repeat(size//2,0).repeat(size//2,1)
            masks = np.broadcast_to(masks,(shape[0],size,size) if i!=16 else (size,size)).reshape(shape)
        elif i in (6,26):
            unit = "lead"
            masks = np.broadcast_to(np.arange(12)[:,None],shape)
        else:
            masks = np.arange(shape[0])
            if i==7:
                unit = "contiguous embedding block"
                masks = masks // 64
        x = np.stack([a]+[np.where(masks==j,0,a) for j in np.unique(masks)])
        p = score(i,obj,x)
        if not np.isfinite(p).all() or p.min()<0 or p.max()>1:
            raise ValueError(i)
        np.testing.assert_allclose(p,score(i,obj,x),atol=1e-10,rtol=0)
        effects = abs(p[1:]-p[0]).max(axis=1)
        out[i] = dict(synthetic_only=True, repeated=True, unit=unit, max_absolute_output_change=effects.tolist())
        print(i,unit,flush=True)
    if len(out)!=28:
        raise ValueError("partial probes")
    with output.open("x", encoding="utf8") as stream:
        json.dump(out, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with threadpool_limits(1):
        audit(args.out)
