"""Verify installed file hashes and exercise a cross-platform model loading smoke test."""
import base64
from hashlib import sha256
from importlib import metadata
import json
from pathlib import Path
import platform
import tempfile
from scripts import v163 as b


def integrity():
    packages={}
    for line in Path("backend/requirements-v168.txt").read_text().splitlines():
        name,pin=line.split("==")
        dist=metadata.distribution(name)
        b.require(dist.version.split("+")[0]==pin,name)
        count=0
        for file in dist.files:
            if not file.hash or file.hash.mode!="sha256":
                continue
            with file.locate().open("rb") as stream:
                h=sha256()
                while block:=stream.read(1048576):
                    h.update(block)
            b.require(base64.urlsafe_b64encode(h.digest()).decode().rstrip("=")==file.hash.value,name)
            count+=1
        b.require(count>0,name)
        packages[name]=dict(version=dist.version,checked=count,
            record_sha256=sha256(dist.read_text("RECORD").encode()).hexdigest())
    return packages


def run():
    system=platform.system()
    result=dict(system=system,python=platform.python_version(),packages=integrity())
    dest=Path("ai/evaluation/v169")
    with tempfile.TemporaryDirectory() as tmp:
        b.OUT=b.PRIVATE=Path(tmp)
        rows,models=b.inspect()
        expected=b.read(dest/"fresh_evaluation_results.json")
        b.require(all(r["sha256"]==expected[str(i)]["sha256"] for i,r in rows.items()),"weights")
        result["loaded"]=len(rows)
        result["smoke"]={}
        for i in (1,2,10,11):
            m=b.baseline(i,models[i],rows[i])["metrics"]
            b.require(m["confusion_tn_fp_fn_tp"]==expected[str(i)]["metrics"]["confusion_tn_fp_fn_tp"],"drift")
            result["smoke"][i]=m["confusion_tn_fp_fn_tp"]
    (dest/("integrity_"+system+".json")).write_text(json.dumps(result,indent=2)+"\n")


if __name__=="__main__":
    run()
