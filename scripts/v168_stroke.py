"""Independent survey-cycle test, unweighted, prior stroke only."""
import json
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
from scripts import v164 as v
from scripts.v168_survey_fetch import ROOT, URL
from scripts.v168_recovery import OUT, ROOT as PRIVATE, fit, save

PINS = {'BMX': 'b67b50dbd12c9510b49b6348b595b9fd073c422c0c6eac182f90ac57b491a97d', 'BPQ': 'b802b5855d48fc230c734083ea1e4d4a9d84e1b36bf5e78fcd725c17d6ce77df', 'DEMO': '02b8e97703d04bc99769c751881bece51ac9ba68cf18a2992a45d3bdfb856147', 'MCQ': 'dfbe11c6b036ec4e79aeba7805833fc4951c74662a9510066c3a93932f6990e6'}

def run():
    old = v.read("ai/v15/stroke.json")
    v.require(v.sha("ai/v15/stroke.json") == v.ROWS["21"]["sha256"], "original")
    model = v.original(28)
    train = [r for r in v.training_stroke(v.BASE/"MedTwinAI-v15",v.Counter()) if v.group(r[0])=="train"]
    features = pd.DataFrame([r[1] for r in train], columns=old["features"],dtype=float)
    result = fit(21,features,np.array([r[2] for r in train]),np.array([r[0] for r in train]),"stroke")
    save("stroke_selection",result)
    candidate = v.verified(PRIVATE/result["artifact"], result["sha256"])
    data = {}
    for key, pin in PINS.items():
        path = ROOT / (key + "_E.xpt")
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
                  candidate_sha256=result["sha256"], panels={})
    for key, p, threshold in [
        ("21", prob, old["threshold"]),
        ("28", v.positive(model, f[list(model["feature_order"])]), model["threshold"]),
        ("candidate", v.positive(candidate,pd.DataFrame(x,columns=features.columns)), candidate["threshold"])]:
        result["panels"][key] = {name:v.score(y[idx],p[idx],threshold)
            for name,idx in [("all",x[:,0]>=20),("under60",x[:,0]<60),("60plus",x[:,0]>=60)]}
    (OUT/"prior_stroke.json").write_text(json.dumps(result,indent=2,allow_nan=False,
                                                   default=lambda x:x.tolist())+"\n")


if __name__ == "__main__":
    with threadpool_limits(1):
        run()
