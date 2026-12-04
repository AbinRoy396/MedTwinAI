"""Bounded deterministic acquisition of PhysioNet's public challenge subset."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import random
import re
from urllib.parse import urlencode
from urllib.request import urlopen
from xml.etree import ElementTree

BASE = "https://physionet-open.s3.amazonaws.com/"
PREFIX = "challenge-2019/1.0.0/"
ROOT = Path("D:/MedTwinAI-phase25")
SEED = 2507
MAX_BYTES = 1_000_000
LICENSE = "bcdfcd4f31c790e30fb645dc36414907172405897adff329ad379eed85d12017"


def read(url, limit):
    for attempt in range(3):
        try:
            with urlopen(url, timeout=18) as stream:
                data = stream.read(limit + 1)
            if len(data) > limit:
                raise ValueError("Download exceeds configured limit")
            return data
        except OSError:
            if attempt == 2:
                raise


def listing(site):
    prefix = PREFIX + f"training/training_set{site}/"
    query = {"list-type": "2", "prefix": prefix}
    rows = []
    while True:
        xml = ElementTree.fromstring(read(BASE + "?" + urlencode(query), 700_000))
        for element in xml.findall("{*}Contents"):
            key = element.findtext("{*}Key")
            size = int(element.findtext("{*}Size"))
            if re.fullmatch(re.escape(prefix) + r"p[0-9]+\.psv", key) and 0 < size <= MAX_BYTES:
                rows.append((key, size))
        token = xml.findtext("{*}NextContinuationToken")
        if not token:
            break
        query["continuation-token"] = token
    return sorted(rows)


def acquire(root):
    destination = root / "data/sepsis"
    license_bytes = read(BASE + PREFIX + "LICENSE.txt", 100_000)
    if sha256(license_bytes).hexdigest() != LICENSE:
        raise ValueError("Release license hash mismatch")
    (destination / "LICENSE.txt").write_bytes(license_bytes)
    with ThreadPoolExecutor(2) as executor:
        catalogues = list(executor.map(listing, ("A", "B")))
    selection = [item for i, catalogue in enumerate(catalogues)
                 for item in random.Random(SEED + i).sample(catalogue, 1200)]

    def fetch(item):
        key, size = item
        site, name = key.split("/")[-2:]
        path = destination / site / name
        if not path.exists():
            data = read(BASE + key, size)
            if len(data) != size:
                raise ValueError("Truncated dataset record")
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(data)
        data = path.read_bytes()
        if len(data) != size:
            raise ValueError("Unexpected local file size")
        return {"file": f"{site}/{name}", "url": BASE + key, "bytes": size,
                "sha256": sha256(data).hexdigest()}

    with ThreadPoolExecutor(16) as executor:
        records = list(executor.map(fetch, selection))
    report = {"version": "1.0.0", "seed": SEED, "records": records,
              "licence_sha256": LICENSE, "available_counts": list(map(len, catalogues)),
              "download_bytes": sum(row["bytes"] for row in records) + len(license_bytes)}
    (root / "manifests/sepsis-files.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return {key: value for key, value in report.items() if key != "records"} | {"records": len(records)}


if __name__ == "__main__":
    print(json.dumps(acquire(ROOT), indent=2))
