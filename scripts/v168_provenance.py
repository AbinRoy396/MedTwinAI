"""Reconstruct feature membership without publishing row identifiers."""
from hashlib import sha256
from itertools import combinations
import numpy as np
import pandas as pd
from scripts import v163 as b
from scripts.v168_recovery import ROOT, save


def membership(i, parts):
    sets = {}
    evidence = dict(patient_ids=False, previously_examined=True, partitions={}, intersections={})
    for name, values in parts.items():
        keys = [sha256(row.tobytes()).hexdigest() for row in values] if isinstance(
            values,np.ndarray) else pd.util.hash_pandas_object(values,index=False).astype(str).tolist()
        sets[name] = set(keys)
        data = "\n".join(keys).encode()
        (ROOT/f"profiles_{i}_{name}.txt").write_bytes(data)
        evidence["partitions"][name] = dict(n=len(keys),duplicates=len(keys)-len(sets[name]),
                                            ordered_profile_digest=sha256(data).hexdigest())
    for a,c in combinations(sets,2):
        evidence["intersections"][a+"_"+c] = len(sets[a]&sets[c])
    return evidence


def run():
    rows = b.read(ROOT/"baseline/fresh_evaluation_results.json")
    old = b.read("ai/evaluation/v167/fresh_evaluation_results.json")
    for k,r in rows.items():
        b.require(r["sha256"]==old[k]["sha256"]==b.sha(r["artifact"]) and
                  r["status"]==old[k]["legacy_screen"] and
                  r.get("metrics",{}).get("accuracy")==old[k].get("metrics",{}).get("accuracy"), k)
        r["legacy_screen"]=r.pop("status")
    save("fresh_evaluation_results",rows)
    for key in ("artifact_checksums","reproducibility_manifest"):
        save(key,b.read(ROOT/f"baseline/{key}.json"))
    evidence = {}
    for i in (2,5):
        f,_,c,a,t=b.public(i-1)
        evidence[i]=membership(i,dict(train=a[c],test=t[c]))
        evidence[i]["source_duplicates"]=int(f.duplicated(c).sum())
    for i,task in [(22,"ckd"),(23,"diabetes_529"),(24,"liver")]:
        f,c,s,g=b.load_task(task,b.BASE/"MedTwinAI-phase21/data" if i==23 else b.D)
        parts=b.split_task(task,f,c,g)
        evidence[i]=membership(i,{key:f.iloc[idx][c] for key,idx in zip(("train","val","test"),parts)})
    a,_=b.load_site("cleveland",local=b.CACHE/"processed.cleveland.data")
    t,_=b.load_site("hungarian",local=b.CACHE/"processed.hungarian.data")
    t,excluded=b.exclude_training_matches(t,a)
    evidence[8]=membership(8,dict(train=a[b.FEATURES],test=t[b.FEATURES]))
    evidence[8]["excluded"]=excluded
    z=np.load(b.D/"pneumoniamnist.npz")
    evidence[16]=membership(16,{key:z[key+"_images"] for key in ("train","val","test")})
    for i,item in evidence.items():
        item.update(dataset=rows[str(i)]["dataset"],sha256=rows[str(i)]["dataset_sha256"])
    save("dataset_provenance",evidence)


if __name__=="__main__":
    run()
