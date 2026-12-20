"""Bounded local-only sample. PhysioNet MIMIC-IV-ECG 1.0, ODbL."""

import hashlib, re, json
from pathlib import Path
from urllib.request import Request, urlopen
import numpy as np
from scipy.signal import resample_poly
from scripts import v166_ecg as e
from scripts.v164 import verified

ROOT = Path("D:/MedTwinAI-v23")
URL = "https://physionet.org/files/mimic-iv-ecg/1.0/"


def fetch(name, digest):
    if not re.fullmatch(
        r"files/p\d+?/p\d+/s\d+/\d+\.(hea|dat)", name
    ) or not re.fullmatch("[a-f0-9]{64}", digest):
        raise ValueError("manifest")
    path = ROOT / digest
    if not path.exists():
        with urlopen(URL + name, timeout=30) as r:
            data = r.read(120001)
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("checksum")
        path.write_bytes(data)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("cache")
    return data


def run():
    ROOT.mkdir(exist_ok=True)
    with urlopen(
        Request(URL + "SHA256SUMS.txt", headers={"Range": "bytes=0-65535"}), timeout=30
    ) as r:
        raw = r.read(65537)
        if r.status != 206 or len(raw) != 65536:
            raise ValueError("range")
    manifest = {
        p: h for h, p in (line.split() for line in raw.decode().splitlines()[:-1])
    }
    people = set()
    kept = []
    missing = 0
    for p in manifest:
        if not p.endswith(".hea"):
            continue
        person = p.split("/")[2]
        if person in people:
            continue
        lines = fetch(p, manifest[p]).decode().splitlines()
        leads = [l.split() for l in lines[1:13]]
        if lines[0].split()[1:4] != ["12", "500", "5000"]:
            continue
        names = [l[-1].upper() for l in leads]
        target = "I II III AVR AVL AVF V1 V2 V3 V4 V5 V6".split()
        if sorted(names) != sorted(target):
            continue
        if not all(
            l[1] == "16" and re.fullmatch(r"[0-9.]+\(0\)/mV", l[2]) for l in leads
        ):
            continue
        k = p[:-3] + "dat"
        x = np.frombuffer(fetch(k, manifest[k]), dtype="<i2").reshape(5000, 12).T
        people.add(person)
        if (x == -32768).any():
            missing += 1
        else:
            z = resample_poly(
                x / np.array([float(l[2].split("(")[0]) for l in leads])[:, None],
                1,
                5,
                axis=1,
            )
            z = z[[names.index(name) for name in target]]
            if np.isfinite(z).all() and e.accept(z):
                kept.append(z)
        if len(people) == 12:
            break
    lock = json.loads(Path("ai/evaluation/v168/ecg_lock.json").read_text())
    model = verified(e.ROOT / "v166_ecg.joblib", lock["weights"])["model"]
    if kept:
        scores = model.predict_proba(e.summary(e.clean(np.stack(kept))))
        assert np.isfinite(scores).all()
    Path("ai/evaluation/v23/intake.json").write_text(
        json.dumps(
            dict(
                prefix_sha256=hashlib.sha256(raw).hexdigest(),
                subjects=len(people),
                missing=missing,
                quality_pass=len(kept),
                weights=lock["weights"],
                adjudicated=0,
            ),
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    run()
