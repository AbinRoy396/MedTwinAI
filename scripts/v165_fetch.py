"""Acquire additional PTB-XL subjects outside all earlier local studies."""

import ast
import csv
import os
import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from scripts import phase19_ptbxl as pt
from scripts.v164_fetch import ROOT as PRIOR
from scripts.v164_fetch import eligible

ROOT = Path(os.getenv("V165_PRIVATE", "D:/MedTwinAI-v165")).resolve()
if ROOT.is_relative_to(Path.cwd()) or ROOT == PRIOR:
    raise ValueError("Use separate private storage")


def cohort():
    src = Path(os.getenv("V163_PARENT", "D:/")) / "MedTwinAI-phase19/data/ptbxl"
    manifest = {
        k: h
        for h, k in (
            s.split() for s in (src / "SHA256SUMS.txt").read_text().splitlines()
        )
    }

    def rows(name):
        return list(
            csv.DictReader(
                pt.payload(src, name, 7000000, manifest[name]).decode().splitlines()
            )
        )

    records = rows("ptbxl_database.csv")
    codes = {
        next(iter(r.values())): r["diagnostic_class"]
        for r in rows("scp_statements.csv")
        if r["diagnostic_class"]
    }
    old = {k for part in pt.select(records, codes).values() for k, _ in part}
    old.update(r["filename_lr"] for r in eligible(records, codes, manifest))
    for directory in (Path("ai/data/raw/ptbxl"), PRIOR):
        old.update(
            p.relative_to(directory).with_suffix("").as_posix()
            for p in (directory / "records100").rglob("*.dat")
        )
    people = {r["patient_id"] for r in records if r["filename_lr"] in old}
    seen = {manifest[k + ".dat"] for k in old}
    random.Random(165).shuffle(records)
    picked = []
    for r in records:
        k = r["filename_lr"]
        if r["strat_fold"] != "10" or not pt.PATH.fullmatch(k):
            continue
        labels = {codes[s] for s in ast.literal_eval(r["scp_codes"]) if s in codes}
        h = manifest[k + ".dat"]
        if (
            not labels
            or ("NORM" in labels and len(labels) > 1)
            or h in seen
            or r["patient_id"] in people
        ):
            continue
        people.add(r["patient_id"])
        seen.add(h)
        picked.append((r, labels))
        if len(picked) == 320:
            return picked, manifest
    raise ValueError("Insufficient unique subjects")


def main():
    picked, manifest = cohort()

    def acquire(item):
        k = item[0]["filename_lr"]
        for _ in range(4):
            try:
                pt.decode(
                    *(
                        pt.payload(ROOT, k + e, 30000, manifest[k + e])
                        for e in (".hea", ".dat")
                    )
                )
                return 1
            except OSError:
                continue
        return 0

    with ThreadPoolExecutor(6) as pool:
        count = sum(pool.map(acquire, picked))
    print("Verified", count, "of", len(picked))
    if count != len(picked):
        raise ValueError("Incomplete frozen cohort")


if __name__ == "__main__":
    main()
