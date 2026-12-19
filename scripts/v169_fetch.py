"""Cache public records outside Git. No score-dependent selection."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen
import random

ROOT = Path("D:/MedTwinAI-v169")
URL = "https://physionet.org/files/challenge-2021/1.0.3/training/cpsc_2018/g1/"
KEYS = ["A%04d" % i for i in random.Random(169).sample(range(1,901),160)]


def fetch(key):
    for ext in (".hea",".mat"):
        p = ROOT/"cpsc"/(key+ext)
        if p.exists():
            continue
        for _ in range(3):
            try:
                with urlopen(URL+p.name,timeout=22) as response:
                    data=response.read(2000001)
                if len(data)>2000000 or not data or data.startswith(b"<"):
                    raise ValueError("invalid payload")
                p.write_bytes(data)
                break
            except (OSError,ValueError):
                continue
        else:
            return False
    return True


if __name__=="__main__":
    (ROOT/"cpsc").mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(8) as pool:
        print(sum(pool.map(fetch,KEYS)))
