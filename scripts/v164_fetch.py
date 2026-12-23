"""Acquire a fixed additional fold-10 sample and the CDC cycle G examination files."""

import ast
import csv
import os
import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from scripts import phase19_ptbxl as pt
from scripts.phase25_fetch_sepsis import read

ROOT = Path(os.getenv("V164_PRIVATE", "D:/MedTwinAI-v164")).resolve()
if ROOT.is_relative_to(Path.cwd()):
    raise ValueError("Use a private directory outside the checkout")


def eligible(records, classes, manifest):
    # Exclude every prior local file, including invalid files, at patient level.
    prior = {k for part in pt.select(records, classes).values() for k, _ in part}
    prior.update(
        r["filename_lr"]
        for r in records
        if (Path("ai/data/raw/ptbxl") / (r["filename_lr"] + ".dat")).exists()
    )
    people = {r["patient_id"] for r in records if r["filename_lr"] in prior}
    seen = {manifest[k + ".dat"] for k in prior}
    pool = [r for r in records if r["strat_fold"] == "10"]
    random.Random(164).shuffle(pool)
    selected = []
    for r in pool:
        k = r["filename_lr"]
        h = manifest[k + ".dat"]
        labs = {
            classes[tag] for tag in ast.literal_eval(r["scp_codes"]) if tag in classes
        }
        if (
            not labs
            or ("NORM" in labs and len(labs) > 1)
            or r["patient_id"] in people
            or h in seen
        ):
            continue
        if not pt.PATH.fullmatch(k):
            raise ValueError("Unexpected path")
        selected.append(r)
        seen.add(h)
        people.add(r["patient_id"])
        if len(selected) == 256:
            break
    return selected


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    source = Path(os.getenv("V163_PARENT", "D:/")) / "MedTwinAI-phase19/data/ptbxl"
    manifest = {
        name: h
        for h, name in (
            line.split()
            for line in (source / "SHA256SUMS.txt").read_text().splitlines()
        )
    }

    def table(k):
        return list(
            csv.DictReader(
                pt.payload(source, k, 7000000, manifest[k]).decode().splitlines()
            )
        )

    classes = {
        next(iter(r.values())): r["diagnostic_class"]
        for r in table("scp_statements.csv")
        if r["diagnostic_class"]
    }
    cohort = eligible(table("ptbxl_database.csv"), classes, manifest)

    def download(r):
        k = r["filename_lr"]
        try:
            pt.decode(
                *(
                    pt.payload(ROOT, k + ext, 30000, manifest[k + ext])
                    for ext in [".hea", ".dat"]
                )
            )
            return 1
        except (OSError, ValueError):
            return 0

    with ThreadPoolExecutor(6) as pool:
        print("verified ECG", sum(pool.map(download, cohort)), len(cohort), flush=True)
    for part in ["DEMO", "MCQ", "BMX", "BPQ"]:
        p = ROOT / (part + "_G.xpt")
        if not p.exists():
            data = read(
                "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2011/DataFiles/" + p.name,
                12000000,
            )
            if not data.startswith(b"HEADER"):
                raise ValueError("Expected CDC XPT")
            p.write_bytes(data)


if __name__ == "__main__":
    main()
