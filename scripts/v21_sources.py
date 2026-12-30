"""Acquire UCI and OpenML data and compare against already exposed records."""

from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path
import csv, hashlib, json, zipfile, subprocess
from urllib.request import urlopen

ROOT = Path("D:/MedTwinAI-v21")
OUT = Path("ai/evaluation/v21")
SOURCES = {
    "45": "heart+disease",
    "225": "ilpd+indian+liver+patient+dataset",
    "336": "chronic+kidney+disease",
    "529": "early+stage+diabetes+risk+prediction+dataset",
}
URLS = {
    key + ".zip": f"https://archive.ics.uci.edu/static/public/{key}/{slug}.zip"
    for key, slug in SOURCES.items()
}
URLS.update(
    {
        "openml.json": "https://www.openml.org/api/v1/json/data/37",
        "pima.arff": "https://openml.org/data/v1/download/37/diabetes.arff",
    }
)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    token = value.strip().casefold()
    if token in ("", "?", "nan"):
        return None
    try:
        return Decimal(token)
    except InvalidOperation:
        return token


def compare(rows, archive, width):
    def parse(seq):
        return [tuple(map(canonical, r)) for r in seq if len(r) == width]

    clean = parse(rows)
    prior = parse(archive)
    overlap = sum((Counter(clean) & Counter(prior)).values())
    return dict(
        rows=len(rows),
        width=width,
        malformed=len(rows) - len(clean),
        missing_cells=sum(r.count(None) for r in clean),
        duplicates=len(clean) - len(set(clean)),
        matching_prior_rows=overlap,
        prior_rows=len(prior),
        patient_independence=False,
    )


def run():
    ROOT.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    pin = OUT / "acquisition.json"
    locked = json.loads(pin.read_text())["files"] if pin.exists() else {}
    files = {}
    for name, url in URLS.items():
        path = ROOT / name
        if not path.exists():
            with urlopen(url, timeout=45) as response:
                raw = response.read(5000001)
            if not raw or len(raw) > 5000000:
                raise ValueError(name)
            path.write_bytes(raw)
        raw = path.read_bytes()
        files[name] = dict(source=url, bytes=len(raw), sha256=sha(raw))
        if locked and locked[name] != files[name]:
            raise ValueError("source drift")
    prior = json.loads(Path("ai/evaluation/v170/replay.json").read_text())
    for key in SOURCES:
        with zipfile.ZipFile(ROOT / (key + ".zip")) as z:
            if sum(a.file_size for a in z.infolist()) > 5000000 or z.testzip():
                raise ValueError("archive")
    data = {}
    for key, old, width in [
        ("225", "phase19/data/ilpd.csv", 11),
        ("336", "phase19/data/ckd.csv", 25),
        ("529", "phase21/data/diabetes_early_stage.csv", 17),
    ]:
        with zipfile.ZipFile(ROOT / (key + ".zip")) as z:
            raw = z.read(z.namelist()[0])
        if key == "336":
            rar = ROOT / "Chronic_Kidney_Disease.rar"
            if not rar.exists():
                rar.write_bytes(raw)
            if rar.read_bytes() != raw:
                raise ValueError("rar")
            raw = subprocess.check_output(
                [
                    "tar",
                    "-xOf",
                    str(rar),
                    "Chronic_Kidney_Disease/chronic_kidney_disease.arff",
                ]
            )
            rows = list(
                csv.reader(
                    l
                    for l in raw.decode().splitlines()
                    if l.strip() and not l.startswith(("%", "@"))
                )
            )
        else:
            rows = list(csv.reader(raw.decode().splitlines()))[int(key == "529") :]
        prev = (ROOT.parent / ("MedTwinAI-" + old)).read_bytes()
        if (
            sha(prev)
            != prior[{"225": "24", "336": "2", "529": "23"}[key]]["dataset_sha256"]
        ):
            raise ValueError("reference drift")
        data[key] = dict(
            sha256=sha(raw),
            comparison=compare(
                rows, list(csv.reader(prev.decode().splitlines()))[1:], width
            ),
        )
    with zipfile.ZipFile(ROOT / "45.zip") as z:
        for site in ["cleveland", "hungarian", "switzerland", "va"]:
            name = f"processed.{site}.data"
            raw = z.read(name)
            import tempfile

            old = (
                Path(tempfile.gettempdir()) / "medtwin-eval-sources" / name
            ).read_bytes()
            data[site] = dict(
                sha256=sha(raw),
                exact_match=raw == old,
                comparison=compare(
                    list(csv.reader(raw.decode().splitlines())),
                    list(csv.reader(old.decode().splitlines())),
                    14,
                ),
            )
        data["heart_warning"] = "corrupt" in z.read("WARNING").decode().lower()
        for name in ["hungarian", "switzerland", "long-beach-va"]:
            a = z.read(name + ".data").split()
            if len(a) % 76:
                raise ValueError("record length")
            data[name + "_raw"] = dict(
                records=len(a) // 76,
                distinct_first_fields=len(set(a[::76])),
                verified_linkage=False,
            )
    meta = json.loads((ROOT / "openml.json").read_text())["data_set_description"]
    raw = (ROOT / "pima.arff").read_bytes()
    if hashlib.md5(raw, usedforsecurity=False).hexdigest() != meta["md5_checksum"]:
        raise ValueError("OpenML transfer")
    data["37"] = dict(
        version=meta["version"],
        license=meta["licence"],
        row_key=meta.get("row_id_attribute"),
        exact_match=sha(raw) == prior["5"]["dataset_sha256"],
    )
    result = dict(
        files=files,
        panels=data,
        confirmation_eligible=False,
        acquired="2026-12-19/20 IST",
    )
    if locked and json.loads(pin.read_text()) != result:
        raise ValueError("comparison drift")
    if not locked:
        pin.write_text(json.dumps(result, indent=2) + "\n")
    print(data)


if __name__ == "__main__":
    run()
