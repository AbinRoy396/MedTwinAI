"""Replay and verify original records, private outputs and installed distribution hashes."""
import argparse
from importlib import metadata
from hashlib import sha256
import platform
import numpy as np
from scripts import v163 as b, v163_run as runner, v168_provenance as provenance
from scripts.v168_report import build, ecg_status
from scripts.v169_recovery import ROOT, OUT, save, v


def verify():
    prior=OUT.parent/"v168"
    b.require(build()==b.read(prior/"decisions.json"),"decision drift")
    b.require(ecg_status(b.read(prior/"confirmation.json"))=="PASS","lock drift")
    lock=b.read(prior/"ecg_lock.json")
    b.require(b.sha(ROOT.parent/"MedTwinAI-v166/v166_ecg.joblib")==lock["weights"],"weights")
    b.require(v.waves(False)[2]==lock["training"],"training")
    provenance.ROOT,provenance.save=ROOT,save
    provenance.run()
    b.require(b.read(OUT/"dataset_provenance.json")==b.read(prior/"dataset_provenance.json"),"membership")
    rows=b.read(OUT/"fresh_evaluation_results.json")
    comparison={}
    for k,row in rows.items():
        b.require(row["sha256"]==row["expected"] and row["loaded"],"artifact")
        if "metrics" not in row:
            continue
        a,c=[np.load(folder/(k+".npz")) for folder in (ROOT.parent/"MedTwinAI-v168"/"isolated",ROOT)]
        np.testing.assert_array_equal(a["truth"],c["truth"])
        comparison[k]=dict(changes=int((a["decision"]!=c["decision"]).sum()),
                           max_delta=float(abs(a["scores"]-c["scores"]).max()))
    evidence=dict(system=platform.system(),python=platform.python_version(),comparison=comparison,
                  pins={},audits={},lock=b.sha("backend/requirements-v168.txt"))
    for line in open("backend/requirements-v168.txt"):
        name,version=line.strip().split("==")
        dist=metadata.distribution(name)
        b.require(version==dist.version,name)
        record=dist.read_text("RECORD")
        evidence["pins"][name]=dict(version=version,record_sha256=sha256(record.encode()).hexdigest())
    for key in ("requirements","requirements-v168"):
        deps=b.read(ROOT/(key+".json"))["dependencies"]
        evidence["audits"][key]=dict(packages=len(deps),skips=[d["name"] for d in deps if d.get("skip_reason")],
            entries=sum(len(d["vulns"]) for d in deps),
            ids={d["name"]:sorted(set(a["id"] for a in d["vulns"])) for d in deps if d["vulns"]})
    save("environment",evidence)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--replay",action="store_true")
    if parser.parse_args().replay:
        b.PRIVATE=runner.PRIVATE=ROOT
        b.OUT=runner.OUT=ROOT/"baseline"
        runner.run()
    verify()
