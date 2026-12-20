"""PhysioNet ECG Arrhythmia v1.0.0, engineering only, CC BY 4.0."""

import hashlib, io, json, re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen, Request
import numpy as np
from scipy.io import loadmat
from scipy.signal import resample_poly
from scripts import v166_ecg as e
from scripts.v164 import verified

BASE = "https://physionet.org/files/ecg-arrhythmia/1.0.0/"
ROOT = Path("D:/MedTwinAI-v25")


def run():
    ROOT.mkdir(exist_ok=True)
    prefix = ROOT / "prefix"
    if prefix.exists():
        raw = prefix.read_bytes()
    else:
        with urlopen(
            Request(BASE + "SHA256SUMS.txt", headers={"Range": "bytes=0-65535"}),
            timeout=30,
        ) as r:
            raw = r.read(65536)
    if (
        hashlib.sha256(raw).hexdigest()
        != "ccceb5f2c51a7970157d38a05d229b2613a0ec1525518c8d4bb3d7eba8926a4e"
    ):
        raise ValueError("manifest drift")
    manifest = {
        p: h for h, p in (line.split() for line in raw.decode().splitlines()[:-1])
    }

    def fetch(p):
        h = manifest[p]
        if not re.fullmatch("[a-f0-9]{64}", h):
            raise ValueError()
        f = ROOT / h
        if not f.exists():
            from urllib.error import HTTPError

            try:
                with urlopen(BASE + p, timeout=18) as r:
                    b = r.read(500000)
            except HTTPError as exc:
                if exc.code not in (502, 503, 504):
                    raise
                with urlopen(
                    Request(BASE + p, headers={"Range": "bytes=0-499999"}), timeout=18
                ) as r:
                    b = r.read(500000)
            if hashlib.sha256(b).hexdigest() != h:
                raise ValueError()
            f.write_bytes(b)
        b = f.read_bytes()
        if hashlib.sha256(b).hexdigest() != h:
            raise ValueError()
        return b

    def sample(p):
        try:
            head = fetch(p).decode().splitlines()
            target = "I II III AVR AVL AVF V1 V2 V3 V4 V5 V6".split()
            leads = [l.split() for l in head[1:13]]
            names = [l[-1].upper() for l in leads]
            if sorted(names) != sorted(target) or head[0].split()[1:4] != [
                "12",
                "500",
                "5000",
            ]:
                return "schema"
            if not all(
                re.fullmatch(r"[0-9.]+(\(0\))?/mV", l[2]) and l[4] == "0" for l in leads
            ):
                return "gain"
            x = loadmat(io.BytesIO(fetch(p[:-3] + "mat")))["val"]
            if x.shape != (12, 5000) or (x == -32768).any():
                return "invalid"
            x = (
                x
                / np.array([float(l[2].split("/")[0].split("(")[0]) for l in leads])[
                    :, None
                ]
            )
            x = resample_poly(x[[names.index(t) for t in target]], 1, 5, axis=1)
            if np.isfinite(x).all() and e.accept(x):
                return x
            return "abstain"
        except (OSError, ValueError, KeyError, IndexError):
            return "unavailable"

    paths = [p for p in manifest if re.fullmatch(r"WFDBRecords/\d+/\d+/JS\d+\.hea", p)][
        :24
    ]
    from collections import Counter

    with ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(sample, paths))
    ok = [x for x in rows if isinstance(x, np.ndarray)]
    if ok:
        lock = json.loads(Path("ai/evaluation/v168/ecg_lock.json").read_text())
        model = verified(e.ROOT / "v166_ecg.joblib", lock["weights"])["model"]
        assert np.isfinite(model.predict_proba(e.summary(e.clean(np.stack(ok))))).all()
    report = dict(
        requested=len(paths),
        passed=len(ok),
        other=Counter(x for x in rows if isinstance(x, str)),
        manifest_prefix=hashlib.sha256(raw).hexdigest(),
    )
    Path("ai/evaluation/v25/transport.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )


if __name__ == "__main__":
    run()
