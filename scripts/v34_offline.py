"""Private offline transfer. No network, training or automatic reference discovery."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import warnings

import numpy as np
from scripts.v24_vindr import manifest
from scripts.v25_transfer import LOCK, evaluate, oriented, read_bundle
from scripts.v31_integrity import checked
from scripts.v34_batch import infer

REPO=Path(__file__).resolve().parents[1]
EXPECTED=(9130,7728,1397)
GATES=("authorization","linkage_verified","reference_verified","transform_verified",
       "duplicate_review","training_exclusion_verified","population_verified","scoring_contract_verified",
       "no_prior_attempt","exclusions_adjudicated")


def require(ok, category):
    if not ok:
        raise Gate(category)


class Gate(Exception):
    pass


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def image(path):
    import pydicom
    try:
        ds=pydicom.dcmread(path)
        if getattr(ds, "Modality", None) not in ("CR", "DX"):
            return "modality"
        if ds.BitsAllocated not in (8,16) or not 8<=ds.BitsStored<=ds.BitsAllocated or (
                ds.HighBit!=ds.BitsStored-1 or ds.PixelRepresentation not in (0,1)):
            return "encoding"
        if "WindowCenter" in ds or "WindowWidth" in ds or "VOILUTSequence" in ds:
            return "window_review"
        if ds.Rows!=ds.Columns:
            return "aspect_review"
        x=oriented(ds)
        return "accepted" if x.shape==(28,28) and np.ptp(x)>0 else "blank"
    except ValueError as exc:
        return {"dynamic range":"range","unverified orientation":"orientation",
                "unsupported image":"unsupported"}.get(str(exc),"decode")
    except Exception:
        return "decode"


def store(folder,name,value):
    with checked(folder,name).open("x",encoding="utf8") as stream:
        json.dump(value,stream,allow_nan=False,sort_keys=True,default=lambda x:x.tolist())


def read(folder,name):
    return read_bundle(checked(folder,name).read_text(encoding="utf8"))


def run(stage,root,out,models,protocol,evidence,open_outcomes=False,*,expected=EXPECTED,lock=LOCK):
    # PediCXR v1.0.0, published distribution. Do not consume the locked attempt for an
    # underpowered endpoint, even when all custodian flags are present.
    if stage in ("Eligibility", "Freeze", "Evaluate") and (expected == EXPECTED or lock == LOCK):
        raise Gate("specific pneumonia test positives 89 below required 139")
    for path in (root,out,protocol,evidence):
        require(path.is_absolute() and path.resolve()==path and ".." not in path.parts,"path")
    require(not out.is_relative_to(root) and not (root/"evaluation.started").exists(),"prior scope")
    if (root/"vindr-pcxr-1.0.0").is_dir():
        root=root/"vindr-pcxr-1.0.0"
    scopes = [root]
    if root.name.lower() == "vindr-pcxr-1.0.0":
        scopes.append(root.parent)
    for scope in scopes:
        marker = scope / "evaluation.started"
        require(not marker.exists() and not marker.is_symlink(), "prior scope")
    require(root.resolve()==root and root.is_dir() and out.is_dir() and not (
        out.is_relative_to(root) or root.is_relative_to(out) or out.is_relative_to(REPO)
        or root.is_relative_to(REPO)),"isolation")
    require(models=="16,25,cnn" and (not open_outcomes or stage=="Evaluate"),"protocol")
    require(protocol.is_relative_to(out) and evidence.is_relative_to(out)
            and protocol.name=="protocol.json" and evidence.name=="eligibility.json","private inputs")
    if stage=="Aggregate":
        require(digest(checked(out,"aggregates.json"))==read(out,"completed.json"),"aggregate")
        return {"decision":"REQUIRES_REVIEW","aggregate_verified":True}
    listing=checked(root,"SHA256SUMS.txt")
    entries=manifest(listing.read_text(encoding="utf8"))
    test=[n for n in entries if n.startswith("test/") and n.endswith((".dicom",".dcm"))]
    train=sum(n.startswith("train/") and n.endswith((".dicom",".dcm")) for n in entries)
    require((len(entries),train,len(test))==expected,"coverage")
    if stage=="Preflight":
        return {"entries":len(entries),"train":train,"test":len(test)}
    if stage=="Integrity":
        counts=Counter()
        for name,h in entries.values():
            p=checked(root,name)
            counts["missing" if not p.exists() else "verified" if digest(p)==h else "mismatch"]+=1
        require(counts["verified"]==len(entries),"integrity")
        store(out,"integrity.json",digest(listing))
        return dict(counts)
    require(read(out,"integrity.json")==digest(listing),"manifest changed")
    if stage=="Quality":
        counts=Counter()
        accepted=[]
        for key in test:
            name,h=entries[key]
            path=checked(root,name)
            require(digest(path)==h,"image changed")
            category=image(path)
            counts[category]+=1
            if category=="accepted":
                accepted.append(h)
        require(len(set(accepted))==len(accepted),"duplicate image")
        store(out,"quality.json",dict(counts=counts,accepted=accepted))
        return dict(counts)
    protocol_data=read(protocol.parent,protocol.name)
    ev=read(evidence.parent,evidence.name)
    require(protocol_data==lock and all(ev.get(k) is True for k in GATES),"eligibility")
    for key,value in lock.items():
        require(digest(checked(out,"artifact-"+key))==value["sha256"],"artifact")
    roster=ev["roster"]
    require(isinstance(roster,list) and 489<=len(roster)<=len(test),"roster")
    previous=ev["previous_subjects"]
    require(isinstance(previous,list) and previous and len(set(previous))==len(previous),"prior")
    ids=[r["subject"] for r in roster]
    images=[r["image"] for r in roster]
    require(all(type(x) is str and x.strip()==x and x for x in ids+previous+images)
            and len(set(ids))==len(ids) and len(set(images))==len(images)
            and not set(ids).intersection(previous),"overlap")
    require(all(set(r)=={"subject","image"} for r in roster) and not set(images).intersection(ids),"identity")
    quality=read(out,"quality.json")
    require(set(images)<=set(quality["accepted"]) and len(images)>=489,"quality")
    if stage=="Eligibility":
        return {"eligible":len(ids)}
    frozen={k:digest(checked(out,k)) for k in ("quality.json","integrity.json","protocol.json","eligibility.json")}
    frozen["code"]=[digest(Path(__file__).with_name(n+".py")) for n in
                    ("v34_offline","v34_batch","v25_transfer","v24_vindr","v170_stats","v167_policy",
                     "v170_cnn","phase19_imaging")]
    if stage=="Freeze":
        store(out,"freeze.json",frozen)
        return {"frozen":True}
    require(stage=="Evaluate" and open_outcomes and read(out,"freeze.json")==frozen,"explicit release")
    store(out,"attempt.json",frozen)
    predictions=infer(root,out,entries,test,images)
    require(len(predictions)==len(roster),"incomplete replay")
    reviews=read(out,"reviews.json")
    require(set(reviews)==set(images),"reference roster")
    rows=[dict(r,scores=s,review=reviews[r["image"]]["review"],reference=reviews[r["image"]]["reference"])
          for r,s in zip(roster,predictions,strict=True)]
    bundle=dict(lock=lock,eligible=rows,previous_subjects=previous,screened=len(test),
                **{k:True for k in GATES})
    result=evaluate(bundle)
    store(out,"aggregates.json",result)
    store(out,"completed.json",digest(out/"aggregates.json"))
    return {"decision":"REQUIRES_REVIEW"}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("stage")
    parser.add_argument("paths",nargs="*")
    parser.add_argument("--open-reviewed-outcomes",action="store_true")
    args=parser.parse_args()
    warnings.filterwarnings("ignore")
    try:
        if args.stage=="SelfTest":
            from scripts.v34_fixture import run_fixture
            run_fixture()
            print("PASS synthetic stages and rejection tests")
        else:
            root,out,models,protocol,ev=args.paths
            print(json.dumps(run(args.stage,Path(root),Path(out),models,Path(protocol),Path(ev),
                                 args.open_reviewed_outcomes)))
    except Gate as error:
        print("Blocked:",str(error))
        sys.exit(3)
    except FileExistsError:
        print("Existing result or attempt protected.")
        sys.exit(4)
    except Exception:
        print("Invalid or unavailable input. Preserve any attempt marker.")
        sys.exit(5)
