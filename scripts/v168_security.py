"""Compare pinned research inference before and after dependency isolation."""
from pathlib import Path
import json
import numpy as np
from scripts.v168_fetch import ROOT


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def run():
    output={}
    for name in ("requirements","lock"):
        deps=read(ROOT/(name+".json"))["dependencies"]
        output[name]=dict(packages=len(deps),skipped=[x["name"] for x in deps if x.get("skip_reason")],
            entries=sum(len(d["vulns"]) for d in deps),
            advisories={d["name"]:sorted({x["id"] for x in d["vulns"]}) for d in deps if d["vulns"]})
    a,b=[read(p/"baseline/fresh_evaluation_results.json") for p in (ROOT,ROOT/"isolated")]
    if len(a)!=28 or len(b)!=28:
        raise ValueError("Incomplete")
    replay=output["comparison"]={}
    for k,row in a.items():
        if row["sha256"]!=b[k]["sha256"] or not b[k]["loaded"]:
            raise ValueError("Mismatch")
        replay[k]=dict(loaded=True,legacy_status_equal=row["status"]==b[k]["status"])
        if "metrics" in row:
            x,y=[np.load(p/(k+".npz")) for p in (ROOT,ROOT/"isolated")]
            np.testing.assert_array_equal(x["truth"],y["truth"])
            replay[k].update(max_score_change=float(abs(x["scores"]-y["scores"]).max()),
                changed_decisions=int((x["decision"]!=y["decision"]).sum()))
    Path("ai/evaluation/v168/security.json").write_text(json.dumps(output,indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    run()
