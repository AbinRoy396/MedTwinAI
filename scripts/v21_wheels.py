"""Stream exact publisher wheels for verification without installing a second copy."""

from pathlib import Path
from urllib.request import urlopen
import re, json, hashlib


def run():
    out = {}
    for name, version in [("torchvision", "0.29.1"), ("torch", "2.14.1")]:
        index = f"https://download.pytorch.org/whl/cu130/{name}/"
        with urlopen(index, timeout=60) as response:
            html = response.read().decode()
        wheel = f"{name}-{version}%2Bcu130-cp312-cp312-win_amd64.whl"
        match = re.search(
            r'href="(https://download(?:-r2)?\.pytorch\.org/whl/cu130/'
            + re.escape(wheel)
            + r")#sha256=([a-f0-9]{64})",
            html,
        )
        if not match:
            raise ValueError(name)
        url, pin = match.groups()
        h = hashlib.sha256()
        n = 0
        with urlopen(url, timeout=120) as response:
            while chunk := response.read(1024 * 1024):
                h.update(chunk)
                n += len(chunk)
        if h.hexdigest() != pin:
            raise ValueError("digest mismatch")
        out[name] = dict(url=url, sha256=pin, bytes=n)
        print(name, n, pin, flush=True)
    Path("ai/evaluation/v21/wheels.json").write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    run()
