"""Standalone local preflight. Never run on real data in an AI-assisted session."""

from pathlib import Path
import hashlib, re, shutil, sys
from getpass import getpass
from http.client import HTTPSConnection
from base64 import b64encode
from itertools import combinations
import numpy as np
from PIL import Image

URL = "https://physionet.org/files/vindr-pcxr/1.0.0/"
ROOT = Path("D:/MedTwinAI-Restricted/VinDr-PCXR/1.0.0")


def manifest(text):
    entries = {}
    for line in text.splitlines():
        digest, name = line.split(maxsplit=1)
        name = name.removeprefix("*").removeprefix("./")
        if (
            not re.fullmatch("[0-9a-f]{64}", digest)
            or not re.fullmatch(r"[A-Za-z0-9._/-]+", name)
            or any(
                s in ("", ".", "..")
                or s.endswith(".")
                or re.fullmatch(
                    r"(?i)(con|prn|aux|nul|com[1-9]|lpt[1-9])", s.split(".")[0]
                )
                for s in name.split("/")
            )
        ):
            raise ValueError("invalid manifest")
        if name.lower() in entries:
            raise ValueError("duplicate path")
        entries[name.lower()] = (name, digest)
    if not entries:
        raise ValueError("empty manifest")
    return entries


def verified(path, digest):
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest() == digest


def acquire(root, mode):
    """Only request manifest or a named image partition. Never retrieve labels."""
    if root.resolve() != ROOT or not root.is_dir() or not sys.stdin.isatty():
        raise ValueError("local interactive session required")
    user = input("PhysioNet username (local only) ").strip()
    if not re.fullmatch("[a-zA-Z0-9_.-]+", user):
        raise ValueError("username")
    import warnings
    from getpass import GetPassWarning

    with warnings.catch_warnings():
        warnings.simplefilter("error", GetPassWarning)
        password = getpass("PhysioNet password (local only) ")
    auth = "Basic " + b64encode((user + ":" + password).encode()).decode()
    del password

    def get(name, digest=None):
        dst = root / name
        temp = dst.with_suffix(dst.suffix + ".part")
        for f in (dst, temp):
            if (
                not f.resolve().is_relative_to(root)
                or f.is_symlink()
                or (f.exists() and (not f.is_file() or f.stat().st_nlink != 1))
            ):
                raise ValueError("path")
        if dst.exists():
            if digest and not verified(dst, digest):
                raise ValueError("integrity")
            return
        dst.parent.mkdir(parents=True, exist_ok=True)
        offset = temp.stat().st_size if temp.exists() else 0
        if digest and offset and verified(temp, digest):
            temp.rename(dst)
            return
        conn = HTTPSConnection("physionet.org", timeout=90)
        try:
            headers = {"Authorization": auth}
            if offset and digest:
                headers["Range"] = f"bytes={offset}-"
            conn.request("GET", "/files/vindr-pcxr/1.0.0/" + name, headers=headers)
            response = conn.getresponse()
            if response.status not in (200, 206) or "html" in response.getheader(
                "Content-Type", ""
            ):
                raise ValueError("access")
            if response.status == 206 and not response.getheader(
                "Content-Range", ""
            ).startswith(f"bytes {offset}-"):
                raise ValueError("range")
            if response.status == 206 and not (offset and digest):
                raise ValueError("unexpected partial reply")
            with temp.open("ab" if response.status == 206 else "wb") as f:
                while block := response.read(262144):
                    if f.tell() + len(block) > 128 * 1024**2:
                        raise ValueError("unexpected size")
                    f.write(block)
        finally:
            conn.close()
        if digest and not verified(temp, digest):
            # Quarantine mismatches so another attempt starts at byte zero.
            from uuid import uuid4

            temp.rename(temp.with_name(uuid4().hex + ".bad.part"))
            raise ValueError("integrity")
        if not digest:
            manifest(temp.read_text(encoding="utf8"))
        temp.rename(dst)

    get("SHA256SUMS.txt")
    listing = manifest((root / "SHA256SUMS.txt").read_text(encoding="utf8"))
    if mode == "manifest":
        return
    items = [
        v
        for k, v in listing.items()
        if k.startswith(mode + "/") and k.endswith(".dicom")
    ]
    if not items:
        items = [
            v
            for k, v in listing.items()
            if k.startswith(mode + "/") and k.endswith(".dcm")
        ]
    if len(items) != {"train": 7728, "test": 1397}[mode]:
        raise ValueError("incomplete or unsupported partition")
    for name, digest in items:
        if shutil.disk_usage(root).free < 2**31:
            raise ValueError("disk reserve")
        get(name, digest)


def decode(ds):
    """Proposed transfer transform, PA only. No labels or identifying tags accessed."""
    if (
        ds.PhotometricInterpretation not in ("MONOCHROME1", "MONOCHROME2")
        or getattr(ds, "ViewPosition", None) != "PA"
        or ds.SamplesPerPixel != 1
        or int(getattr(ds, "NumberOfFrames", 1)) != 1
        or min(ds.Rows, ds.Columns) < 28
        or max(ds.Rows, ds.Columns) > 8192
        or "PixelPaddingValue" in ds
        or "ModalityLUTSequence" in ds
        or getattr(ds, "BurnedInAnnotation", "") != "NO"
    ):
        raise ValueError("unsupported image")
    x = ds.pixel_array.astype(np.float32)
    if x.shape != (ds.Rows, ds.Columns):
        raise ValueError("dimensions")
    x = x * float(getattr(ds, "RescaleSlope", 1)) + float(
        getattr(ds, "RescaleIntercept", 0)
    )
    lo, hi = np.percentile(x, [0.5, 99.5])
    if not np.isfinite(x).all() or hi <= lo:
        raise ValueError("dynamic range")
    x = np.clip((x - lo) / (hi - lo), 0, 1)
    if ds.PhotometricInterpretation == "MONOCHROME1":
        x = 1 - x
    image = Image.fromarray(np.rint(x * 255).astype(np.uint8))
    return (
        np.asarray(image.resize((28, 28), Image.Resampling.LANCZOS), dtype=np.float32)
        / 255
    )


def features(x, model):
    if x.shape != (28, 28) or not np.isfinite(x).all() or x.min() < 0 or x.max() > 1:
        raise ValueError("input")
    if model == 16:
        return x.reshape(1, 784)
    if model == 25:
        return x.reshape(1, 1, 28, 28)
    raise ValueError("unregistered")


def screen(images):
    """Flag duplicates for adjudication. Never infer subject identity."""
    hashes = []
    exact = set()
    for x in images:
        features(x, 16)
        tiny = np.asarray(Image.fromarray(x).resize((9, 8)))
        hashes.append(
            int.from_bytes(np.packbits(tiny[:, 1:] > tiny[:, :-1]).tobytes(), "big")
        )
        exact.add(hashlib.sha256(x.tobytes()).digest())
    return len(hashes) - len(exact), sum(
        (a ^ b).bit_count() <= 2 for a, b in combinations(hashes, 2)
    )


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2 or sys.argv[1] not in ("manifest", "train", "test"):
            raise ValueError()
        acquire(ROOT, sys.argv[1])
        print(
            "Requested intake verified against available manifest structure or hashes."
        )
    except Exception:
        sys.exit("Intake stopped. Inspect locally. Do not share private logs.")


def check_artifact(path, threshold, model_key):
    import json

    lock = json.loads(
        (
            Path(__file__).resolve().parents[1] / "ai/evaluation/v24/transfer_lock.json"
        ).read_text()
    )
    expected = lock[model_key]
    if threshold != expected["threshold"] or not verified(path, expected["sha256"]):
        raise ValueError("Frozen artifact mismatch")
