"""One subject per row. Private files never enter model packaging."""
from collections import Counter
from hashlib import sha256
import json
import numpy as np
import pandas as pd

from ai.v15_features import NAMES, supported, sufficient, window


def group(key):
    fraction=int(sha256(("v15/"+key).encode()).hexdigest()[:12],16)/16**12
    if key.startswith("B/"):
        return "test"
    if key.startswith("A/"):
        return "train" if fraction<.8 else "validation"
    return "train" if fraction<.6 else "validation" if fraction<.8 else "test"


def stroke(root,counts):
    frames=[]
    for part, fields in dict(DEMO=["RIDAGEYR","RIAGENDR","RIDSTATR"],MCQ=["MCQ160F"],
                             BMX=["BMXBMI"],BPQ=["BPQ020"]).items():
        f=pd.read_sas(root/(part+"_I.xpt"),format="xport").set_index("SEQN",verify_integrity=True)
        if f.index.hasnans:
            raise ValueError("Missing respondent key")
        frames.append(f[fields])
    records=frames[0].join(frames[1:],how="left")
    for r in records.itertuples():
        counts["source"]+=1
        if not 20<=r.RIDAGEYR<=80 or r.RIDSTATR!=2 or r.RIAGENDR not in (1,2):
            counts["not_examined_adult"]+=1
            continue
        if r.MCQ160F not in (1,2):
            counts["unknown_target"]+=1
            continue
        bmi=r.BMXBMI if supported("bmi",r.BMXBMI) else None
        counts["invalid_bmi"]+=int(bmi is None and pd.notna(r.BMXBMI))
        x=[r.RIDAGEYR,r.RIAGENDR,bmi, {1:1,2:0}.get(r.BPQ020)]
        key="survey/"+str(int(r.Index))
        yield key, x, int(r.MCQ160F==1), None, None


def landmark(table,names,counts):
    if len(set(names))!=len(names) or table.shape[1]!=len(names):
        raise ValueError("Invalid header")
    def col(k):
        return table[:,names.index(k)]
    t=col("ICULOS")
    y=col("SepsisLabel")
    if (not np.isin(y,[0,1]).all() or (np.diff(y)<0).any() or not np.isfinite(t).all()
            or t[0]<1 or t[0]%1 or (np.diff(t)!=1).any()):
        counts["clock_or_label"]+=1
        return
    if len(t)<18:
        counts["short"]+=1
        return
    if y[5]:
        counts["already_labelled"]+=1
        return
    age=float(col("Age")[0])
    if not supported("age",age) or not (col("Age")[:6]==age).all():
        counts["age"]+=1
        return
    hours=[{} for _ in range(6)]
    for name in NAMES["sepsis"][1:]:
        for i,z in enumerate(col(name)[:6]):
            if not np.isnan(z) and not supported(name,z):
                counts["invalid_"+name]+=1
                continue
            if np.isfinite(z):
                hours[i][name]=float(z)
    if not sufficient(hours):
        counts["sparse"]+=1
        return
    lead=int(np.flatnonzero(y)[0]+1) if y[17] else None
    return window(age,hours), int(y[17]), lead, window(age,hours,3)


def sepsis(root,manifest,counts):
    for key in sorted(manifest):
        if not key.endswith(".psv"):
            continue
        counts["source"]+=1
        path=root/key
        with path.open(encoding="ascii") as stream:
            header=stream.readline().strip().split("|")
            table=np.loadtxt(stream,delimiter="|",ndmin=2)
        result=landmark(table,header,counts)
        if result:
            yield key,*result


def cohort(root,task):
    raw=(root/"inputs.json").read_bytes()
    if sha256(raw).hexdigest()!="dbf7aa9397868bfd5c00ec435f7a791991068b84fd5a16cf379b0e3e3d0a207e":
        raise ValueError("Unrecognized v1.5 data manifest")
    manifest=json.loads(raw)
    if len(manifest)!=4004 or len(set(manifest.values()))!=4004:
        raise ValueError("Incomplete or duplicate source files")
    for name,expected in manifest.items():
        file=(root/name).resolve()
        if not file.is_relative_to(root) or sha256(file.read_bytes()).hexdigest()!=expected:
            raise ValueError("Data integrity failure")
    counts=Counter()
    rows=list(stroke(root,counts) if task=="stroke" else sepsis(root,manifest,counts))
    keys=[r[0] for r in rows]
    if len(set(keys))!=len(keys) or len({s.split("/")[-1] for s in keys})!=len(keys):
        raise ValueError("Patient overlap")
    return rows,dict(counts),sha256(raw).hexdigest()
