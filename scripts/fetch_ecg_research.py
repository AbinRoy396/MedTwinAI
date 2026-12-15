"""Download verified public MIT-BIH v1.0.0 files to an ignored research cache."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import re
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1] / "tmp/safety13-mitdb"
URL = "https://physionet.org/files/mitdb/1.0.0/"


def fetch(entry: tuple[str, str]) -> None:
    digest, name = entry
    path = ROOT / name
    if path.exists() and sha256(path.read_bytes()).hexdigest() == digest:
        return
    for attempt in range(4):
        try:
            with urlopen(URL + name, timeout=40) as src:
                data = src.read(3_000_000)
            if sha256(data).hexdigest() != digest:
                raise ValueError("Checksum mismatch")
            path.write_bytes(data)
            return
        except (OSError, ValueError):
            if attempt == 3:
                print("Unavailable", name)


if __name__ == "__main__":
    ROOT.mkdir(parents=True, exist_ok=True)
    with urlopen(URL + "SHA256SUMS.txt", timeout=45) as src:
        entries = re.findall(r"^([0-9a-f]{64})\s+(\d{3}\.(?:hea|atr|dat))\s*$",
                             src.read().decode(), re.M)
    if len(entries) != 144:
        raise RuntimeError("Unexpected manifest")
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(fetch, entries))
    if not all((ROOT / name).exists() and sha256((ROOT / name).read_bytes()).hexdigest() == digest
               for digest, name in entries):
        raise RuntimeError("Incomplete research cache. Retry before evaluation.")
    print("Verified 48 waveform records and annotations")
