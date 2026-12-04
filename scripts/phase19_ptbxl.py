"""Checksum-verified 100 Hz PTB-XL benchmark subset, separate from patient workflows."""
import argparse
import ast
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
import json
from pathlib import Path
import random
import re
from urllib.request import urlopen

import numpy as np

BASE = "https://physionet-open.s3.amazonaws.com/ptb-xl/1.0.3/"
LIMITS = {"train": (range(1, 9), 64), "val": ((9,), 20), "test": ((10,), 24)}
PATH = re.compile(r"records100/[0-9]{5}/[0-9]{5}_lr")
LEADS = ("I", "II", "III", "AVR", "AVL", "AVF", "V1", "V2", "V3", "V4", "V5", "V6")


def payload(root, relative, limit, checksum):
    path = root / relative
    existing = path.exists()
    if existing:
        with path.open("rb") as stream:
            data = stream.read(limit + 1)
    else:
        with urlopen(BASE + relative, timeout=18) as stream:
            data = stream.read(limit + 1)
    if len(data) > limit or sha256(data).hexdigest() != checksum:
        raise ValueError(f"Invalid PTB-XL checksum or length for {relative}")
    if not existing:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(data)
    return data


def select(records, classes):
    splits = {}
    seen = set()
    for split, (folds, maximum) in LIMITS.items():
        choices = {0: [], 1: []}
        shuffled = list(records)
        random.Random(1907).shuffle(shuffled)
        patients = set()
        for row in shuffled:
            if int(row["strat_fold"]) not in folds or row["patient_id"] in patients:
                continue
            label_codes = ast.literal_eval(row["scp_codes"])
            stated = {classes[tag] for tag in label_codes if tag in classes}
            if not stated or ("NORM" in stated and len(stated) > 1):
                continue
            label = int("NORM" not in stated)
            if len(choices[label]) >= maximum:
                continue
            if not PATH.fullmatch(row["filename_lr"]):
                raise ValueError("Unexpected 100 Hz record name")
            if row["patient_id"] in seen:
                raise ValueError("Patient assigned to multiple partitions")
            patients.add(row["patient_id"])
            choices[label].append((row["filename_lr"], label))
        if any(len(items) != maximum for items in choices.values()):
            raise ValueError(f"Insufficient eligible {split} rows")
        seen.update(patients)
        splits[split] = choices[0] + choices[1]
    return splits


def decode(header, signal):
    lines = header.decode("ascii").splitlines()
    if len(lines) < 13 or lines[0].split()[1:4] != ["12", "100", "1000"] or len(signal) != 24000:
        raise ValueError("Expected a 12-lead, 100 Hz, ten-second ECG")
    gains, baselines = [], []
    for lead, line in zip(LEADS, lines[1:13]):
        fields = line.split()
        conversion = re.fullmatch(r"([0-9.]+)(?:\((-?[0-9]+)\))?/mV", fields[2])
        if fields[1] != "16" or fields[-1].upper() != lead or not conversion:
            raise ValueError("Unsupported ECG lead layout or calibration")
        gains.append(float(conversion[1]))
        baselines.append(int(conversion[2] or fields[4]))
    if not all(gain > 0 for gain in gains):
        raise ValueError("Invalid ECG calibration")
    raw = np.frombuffer(signal, dtype="<i2").reshape(1000, 12)
    if np.any(raw == -32768):
        raise ValueError("Missing ECG samples")
    return ((raw - np.asarray(baselines)) / np.asarray(gains)).T.astype(np.float32)


def prepare(root):
    manifest = {}
    with (root / "SHA256SUMS.txt").open(encoding="utf-8") as stream:
        for line in stream:
            checksum, relative = line.split(maxsplit=1)
            manifest[relative.strip()] = checksum
    records = list(csv.DictReader(payload(root, "ptbxl_database.csv", 7_000_000,
                                        manifest["ptbxl_database.csv"]).decode().splitlines()))
    labels = csv.DictReader(payload(root, "scp_statements.csv", 15_000,
                                    manifest["scp_statements.csv"]).decode().splitlines())
    classes = {next(iter(row.values())): row["diagnostic_class"] for row in labels if row["diagnostic_class"]}
    selected = select(records, classes)

    def waveform(record):
        path, label = record
        header, data = (payload(root, path + ext, size, manifest[path + ext])
                        for ext, size in ((".hea", 2048), (".dat", 24000)))
        return decode(header, data), label

    output = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        for split, chosen in selected.items():
            pairs = list(pool.map(waveform, chosen))
            output[f"{split}_x"] = np.stack([x for x, _ in pairs])
            output[f"{split}_y"] = np.array([y for _, y in pairs])
    destination = root / "benchmark-subset-v1.npz"
    np.savez_compressed(destination, **output)
    return {"path": str(destination), "sha256": sha256(destination.read_bytes()).hexdigest(),
            "bytes": destination.stat().st_size, "counts": {name: len(rows) for name, rows in selected.items()},
            "source_file_count": len(list(root.rglob("*.dat")))*2 + 3,
            "source_bytes": sum(file.stat().st_size for file in root.rglob("*")
                                if file.is_file() and file != destination)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    root = parser.parse_args().root
    if root.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
        parser.error("Dataset destination must be outside the repository.")
    print(json.dumps(prepare(root), indent=2))
