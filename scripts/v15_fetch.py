"""Public research files only. Never write subject files to the checkout."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import random
import sys

from scripts.phase25_fetch_sepsis import BASE, PREFIX, LICENSE, SEED, listing, read

CDC = "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2015/DataFiles/"


def outside(value):
    root = Path(value).resolve()
    if root.is_relative_to(Path(__file__).resolve().parents[1]):
        raise ValueError("Use a private directory outside the repository")
    return root


def fetch(root):
    root.mkdir(parents=True,exist_ok=True)
    if sha256(read(BASE+PREFIX+"LICENSE.txt",100000)).hexdigest()!=LICENSE:
        raise ValueError("Recheck source license")
    jobs = []
    for name in ("MCQ","DEMO","BMX","BPQ"):
        path = name+"_I.xpt"
        jobs.append((path, CDC+path, None))
    with ThreadPoolExecutor(2) as pool:
        for i, catalog in enumerate(pool.map(listing,"AB")):
            if len(catalog) != (20336,20000)[i]:
                raise ValueError("Source listing changed")
            used = set(random.Random(SEED+i).sample(catalog,1200))
            remaining = [entry for entry in catalog if entry not in used]
            for key,size in random.Random(1500+i).sample(remaining,(2400,1600)[i]):
                jobs.append((key.split("/")[-2][-1]+"/"+key.split("/")[-1],BASE+key,size))

    def download(job):
        path,url,size = job
        dest=root/path
        if dest.resolve().parent.parent != root and dest.resolve().parent != root:
            raise ValueError("Unsafe destination")
        if dest.is_symlink():
            raise ValueError("No symlinks")
        raw=dest.read_bytes() if dest.is_file() else read(url,size or 10000000)
        if (size and (len(raw)!=size or not raw.startswith(b"HR|"))) or (
                not size and not raw.startswith(b"HEADER RECORD")):
            raise ValueError("Unexpected source format")
        if not dest.exists():
            dest.parent.mkdir(exist_ok=True)
            dest.write_bytes(raw)
        return path,sha256(raw).hexdigest()

    with ThreadPoolExecutor(12) as pool:
        entries=dict(pool.map(download,jobs))
    text=json.dumps(entries,sort_keys=True)
    manifest=root/"inputs.json"
    if manifest.exists() and manifest.read_text()!=text:
        raise ValueError("Source changed")
    manifest.write_text(text)
    print(len(entries),sha256(text.encode()).hexdigest())


if __name__=="__main__":
    fetch(outside(sys.argv[1]))
