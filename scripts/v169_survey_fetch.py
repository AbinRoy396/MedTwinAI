from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen
from scripts.v169_fetch import ROOT as PRIVATE

ROOT = PRIVATE / "nhanes2005"
URL = "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2005/DataFiles/"

def acquire(name):
    path = ROOT / (name + "_D.xpt")
    if not path.exists():
        with urlopen(URL + path.name, timeout=60) as response:
            data = response.read(16000000)
        if not data.startswith(b"HEADER RECORD") or len(data) >= 16000000:
            raise ValueError("Expected XPORT")
        path.write_bytes(data)
    print(name, path.stat().st_size)

if __name__ == "__main__":
    ROOT.mkdir(exist_ok=True, parents=True)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(acquire, ["MCQ", "DEMO", "BPQ", "BMX"]))
