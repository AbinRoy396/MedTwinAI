"""Convert tabular cohort rows into canonical digital-twin snapshots.

The converter is intentionally schema-first and dataset-agnostic.  It supports
common aliases used by the bundled UCI heart-disease data and by MIMIC-style
exports, while retaining unmapped columns in ``source_features`` for auditability.
"""
from __future__ import annotations

import argparse
import json
import os
from collections.abc import Mapping
from typing import Any

import pandas as pd


ALIASES = {
    "patient_id": ("patient_id", "subject_id", "hadm_id", "id"),
    "age": ("age",),
    "sex": ("sex", "gender"),
    "heart_rate": ("heart_rate", "hr", "thalach"),
    "systolic_bp": ("systolic_bp", "sbp", "trestbps"),
    "diastolic_bp": ("diastolic_bp", "dbp"),
    "respiratory_rate": ("respiratory_rate", "resp_rate", "rr"),
    "spo2": ("spo2", "oxygen_saturation", "o2sat"),
    "sodium": ("sodium", "na"),
    "potassium": ("potassium", "k"),
    "creatinine": ("creatinine", "creatin"),
    "hemoglobin": ("hemoglobin", "hgb"),
    "label": ("label", "target", "outcome", "mortality", "readmission_30d"),
    "timestamp": ("timestamp", "charttime", "admission_timestamp"),
}

VITAL_FIELDS = ("heart_rate", "systolic_bp", "diastolic_bp", "respiratory_rate", "spo2")
LAB_FIELDS = ("sodium", "potassium", "creatinine", "hemoglobin")


def _column_lookup(row: Mapping[str, Any]) -> dict[str, str]:
    return {str(key).strip().lower(): str(key) for key in row}


def _find_value(row: Mapping[str, Any], canonical: str) -> Any:
    lookup = _column_lookup(row)
    for alias in ALIASES[canonical]:
        source = lookup.get(alias.lower())
        if source is not None:
            value = row[source]
            if pd.notna(value):
                return value
    return None


def _number(value: Any) -> float | int | None:
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if number.is_integer():
        return int(number)
    return number


def row_to_snapshot(row: Mapping[str, Any], row_number: int) -> tuple[dict[str, Any], Any | None]:
    """Return a canonical snapshot and the optional supervised label."""
    patient_id = _find_value(row, "patient_id")
    patient_id = str(patient_id) if patient_id is not None else f"row-{row_number}"
    timestamp = _find_value(row, "timestamp")
    timestamp = str(timestamp) if timestamp is not None else None

    snapshot: dict[str, Any] = {
        "patient_id": patient_id,
        "source_features": {str(k): v for k, v in row.items() if pd.notna(v)},
        "vitals": [],
        "labs": [],
    }
    for field in ("age", "sex"):
        value = _find_value(row, field)
        if value is not None:
            snapshot[field] = _number(value) if field == "age" else str(value)

    vitals = {field: _number(_find_value(row, field)) for field in VITAL_FIELDS}
    vitals = {key: value for key, value in vitals.items() if value is not None}
    if vitals:
        vitals["timestamp"] = timestamp
        snapshot["vitals"].append(vitals)

    labs = {field: _number(_find_value(row, field)) for field in LAB_FIELDS}
    labs = {key: value for key, value in labs.items() if value is not None}
    if labs:
        labs["timestamp"] = timestamp
        snapshot["labs"].append(labs)

    return snapshot, _find_value(row, "label")


def convert_csv(input_csv: str, output_jsonl: str, label_required: bool = False) -> dict[str, int]:
    """Convert a CSV to JSONL snapshots and return conversion counts."""
    dataframe = pd.read_csv(input_csv)
    if dataframe.empty:
        raise ValueError(f"Input CSV is empty: {input_csv}")
    os.makedirs(os.path.dirname(output_jsonl) or ".", exist_ok=True)

    converted = 0
    labeled = 0
    with open(output_jsonl, "w", encoding="utf-8") as output:
        for row_number, (_, row) in enumerate(dataframe.iterrows(), start=1):
            snapshot, label = row_to_snapshot(row.to_dict(), row_number)
            if not snapshot["vitals"] and not snapshot["labs"] and "age" not in snapshot:
                raise ValueError(
                    f"Row {row_number} has no supported numeric patient measurements; "
                    "map the source columns before conversion."
                )
            if label is not None:
                snapshot["outcomes"] = {"label": _number(label) if _number(label) is not None else str(label)}
                labeled += 1
            elif label_required:
                raise ValueError(f"Row {row_number} has no label column/value.")
            output.write(json.dumps(snapshot, default=str) + "\n")
            converted += 1
    return {"rows": converted, "labeled_rows": labeled}


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert a tabular cohort into digital-twin JSONL.")
    parser.add_argument("--input-csv", required=True)
    parser.add_argument("--output-jsonl", required=True)
    parser.add_argument("--label-required", action="store_true")
    args = parser.parse_args()
    counts = convert_csv(args.input_csv, args.output_jsonl, args.label_required)
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
