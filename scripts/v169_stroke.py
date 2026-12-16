"""Independent survey-cycle test, unweighted, prior stroke only."""
import json
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
from scripts import v164 as v
from scripts.v169_survey_fetch import ROOT, URL
from scripts.v169_recovery import OUT, ROOT as PRIVATE

PINS = {'BMX': 'a52909be94cf825ba8a65477a9528603576fd5fbf3abadd72549a3f15c88566e', 'BPQ': '089b29fdfbc3d46a93c63e74cfc29376b3168556813d206119d471ee48991bac', 'DEMO': 'bf9cc79cce501b2fbe5aa8d5b403b618548d02d4aefeb528335cdd9f4c40a3af', 'MCQ': '12bf5f557c97284e096a8cd8aefbc8e3ab9f12a410c2f50474c4dfddd2ebf6f4'}

def run():
    old = v.read("ai/v15/stroke.json")
    v.require(v.sha("ai/v15/stroke.json") == v.ROWS["21"]["sha256"], "original")
    model = v.original(28)
    result=v.read(OUT.parent/"v168/stroke_selection.json")
    candidate=v.verified(PRIVATE.parent/"MedTwinAI-v168"/result["artifact"],result["sha256"])
    data = {}
    for key, pin in PINS.items():
        path = ROOT / (key + "_D.xpt")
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
        ("candidate", v.positive(candidate,pd.DataFrame(x,columns=old["features"])), candidate["threshold"])]:
        result["panels"][key] = {name:v.score(y[idx],p[idx],threshold)
            for name,idx in [("all",x[:,0]>=20),("under60",x[:,0]<60),("60plus",x[:,0]>=60)]}
    (OUT/"prior_stroke.json").write_text(json.dumps(result,indent=2,allow_nan=False,
                                                   default=lambda x:x.tolist())+"\n")


if __name__ == "__main__":
    with threadpool_limits(1):
        run()
