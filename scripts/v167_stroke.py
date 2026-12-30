"""Independent survey-cycle test, unweighted, prior stroke only."""
import json
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
from scripts import v164 as v
from scripts.v167_fetch import ROOT, URL
from scripts.v167_replay import OUT

PINS = {
    "BMX": "1fa42e07764037674c3f56e1e76f990e10c32245897597de3d731c57b91d869a",
    "BPQ": "e592c987f07002eb309a63dc7ebf6a7eaa83d740a4fd6ae69af15da40c65a21a",
    "DEMO": "78c4d4a6e5eafa9da3bbb24a90d140fef5d8c0cda932a7ff8ee609288d4fae07",
    "MCQ": "c2f0f9223c6a9e38e5bf6d26501c4b11d3cfd97b82db46e1c9c266f24761c457",
}


def run():
    old = v.read("ai/v15/stroke.json")
    v.require(v.sha("ai/v15/stroke.json") == v.ROWS["21"]["sha256"], "original")
    model = v.original(28)
    candidate = v.previous("stroke")
    prior = v.read("ai/evaluation/v164/stroke.json")
    v.require(prior["candidate_sha256"] == v.OLD["stroke"]["sha256"], "candidate")
    data = {}
    for key, pin in PINS.items():
        path = ROOT / (key + "_F.xpt")
        v.require(v.sha(path) == pin, key)
        data[key] = pd.read_sas(path, format="xport").set_index("SEQN", verify_integrity=True)
        v.require(not data[key].index.hasnans, "missing key")
    f = data["DEMO"].join([data["MCQ"][["MCQ160F"]], data["BPQ"][["BPQ020"]],
                           data["BMX"][["BMXBMI"]]])
    f = f[f.RIDAGEYR.between(20,80) & (f.RIDSTATR == 2) &
          f.RIAGENDR.isin([1,2]) & f.MCQ160F.isin([1,2])].copy()
    for path in [v.BASE/"MedTwinAI-v15/DEMO_I.xpt", v.BASE/"MedTwinAI-phase25/data/stroke/DEMO_J.xpt"]:
        v.require(not set(pd.read_sas(path, format="xport").SEQN).intersection(f.index), "SEQN overlap")
    f["BPQ020"] = f.BPQ020.where(f.BPQ020.isin([1,2]))
    x = np.array([f.RIDAGEYR, f.RIAGENDR, f.BMXBMI.where(f.BMXBMI.between(10,100)),
                  f.BPQ020.map({1:1,2:0})]).T
    y = (f.MCQ160F == 1).to_numpy(int)
    z = np.c_[np.where(np.isnan(x), old["median"], x), np.isnan(x)]
    prob = 1/(1+np.exp(-((z-old["center"])/old["scale"] @ old["weights"]+old["intercept"])))
    result = dict(source=URL, files=PINS, respondent_key_overlap=0, person_linkage=None,
                  candidate_sha256=prior["candidate_sha256"], panels={})
    for key, p, threshold in [
        ("21", prob, old["threshold"]),
        ("28", v.positive(model, f[list(model["feature_order"])]), model["threshold"]),
        ("candidate", v.positive(candidate,x), prior["development"]["threshold"])]:
        result["panels"][key] = {name:v.score(y[idx],p[idx],threshold)
            for name,idx in [("all",x[:,0]>=20),("under60",x[:,0]<60),("60plus",x[:,0]>=60)]}
    (OUT/"prior_stroke.json").write_text(json.dumps(result,indent=2,allow_nan=False,
                                                   default=lambda x:x.tolist())+"\n")


if __name__ == "__main__":
    with threadpool_limits(1):
        run()
