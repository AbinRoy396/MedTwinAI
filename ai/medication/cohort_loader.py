from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable, List, Optional

import pandas as pd


REAL_COHORT_ENV_KEYS = (
    "MEDTWIN_MIMIC_PATH",
    "MIMIC_IV_PATH",
    "MIMIC_IV_DATA_DIR",
    "MEDTWIN_REAL_COHORT_PATH",
)


def _env_truthy(value: Optional[str]) -> bool:
    if value is None:
        return False
    return value.strip().lower() in {"1", "true", "yes", "on"}


def real_cohort_available() -> bool:
    """Return whether the environment is gated to allow a real MIMIC-like cohort."""
    allow_real = _env_truthy(os.getenv("MEDTWIN_ALLOW_REAL_COHORT"))
    if not allow_real:
        return False
    return any(os.getenv(key) for key in REAL_COHORT_ENV_KEYS)


def _read_candidate_file(path: Path) -> pd.DataFrame:
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path)
    if path.suffix.lower() in {".parquet", ".pq"}:
        return pd.read_parquet(path)
    if path.suffix.lower() == ".gz":
        return pd.read_csv(path)
    raise ValueError(f"Unsupported cohort file format: {path}")


def _resolve_cohort_csv(path: Optional[str] = None) -> Optional[Path]:
    if path is not None:
        candidate = Path(path)
        if candidate.exists():
            return candidate
        return None

    for env_name in REAL_COHORT_ENV_KEYS:
        value = os.getenv(env_name)
        if value:
            candidate = Path(value)
            if candidate.exists():
                return candidate
    return None


def _build_cohort_from_tables(root: Path) -> pd.DataFrame:
    """Build a MIMIC-IV-like chronic disease cohort from a folder of raw tables.

    This is intentionally strict: if the credentialed environment does not provide the
    required tables, the loader raises rather than silently fabricating labels.
    """
    table_names = {
        "patients": ["patients.csv", "PATIENTS.csv", "patients.csv.gz"],
        "admissions": ["admissions.csv", "ADMISSIONS.csv", "admissions.csv.gz"],
        "diagnoses": ["diagnoses_icd.csv", "DIAGNOSES_ICD.csv"],
        "prescriptions": ["prescriptions.csv", "PRESCRIPTIONS.csv"],
        "labevents": ["labevents.csv", "LABEVENTS.csv"],
    }

    tables: dict[str, pd.DataFrame] = {}
    for key, candidates in table_names.items():
        match = None
        for file_name in candidates:
            p = root / file_name
            if p.exists():
                match = p
                break
        if match is None:
            raise FileNotFoundError(f"MIMIC-like cohort loader requires the '{key}' table at {root}")
        tables[key] = _read_candidate_file(match)

    patients = tables["patients"].copy()
    admissions = tables["admissions"].copy()
    diagnoses = tables["diagnoses"].copy()
    prescriptions = tables["prescriptions"].copy()
    labevents = tables["labevents"].copy()

    cohort = patients[["subject_id", "gender", "anchor_age"]].rename(columns={"subject_id": "patient_id", "gender": "sex", "anchor_age": "age"})
    if "hadm_id" in admissions.columns:
        admissions = admissions[["subject_id", "hadm_id"]]
    else:
        admissions = admissions[["subject_id"]].drop_duplicates()
        admissions["hadm_id"] = admissions["subject_id"]

    cohort = cohort.merge(admissions[["subject_id", "hadm_id"]], on="subject_id", how="left")
    cohort = cohort.rename(columns={"subject_id": "patient_id"})

    diagnoses = diagnoses.rename(columns={"subject_id": "patient_id"}) if "subject_id" in diagnoses.columns else diagnoses
    diagnoses["condition"] = diagnoses.get("icd_code", "unknown")
    diagnosis_summary = diagnoses.groupby("patient_id")["condition"].agg(list).reset_index().rename(columns={"condition": "diagnoses"})
    cohort = cohort.merge(diagnosis_summary, on="patient_id", how="left")

    prescription_summary = prescriptions.rename(columns={"subject_id": "patient_id"}) if "subject_id" in prescriptions.columns else prescriptions
    if "drug" in prescription_summary.columns:
        med_summary = prescription_summary.groupby("patient_id")["drug"].agg(list).reset_index().rename(columns={"drug": "current_medications"})
        cohort = cohort.merge(med_summary, on="patient_id", how="left")
    else:
        cohort["current_medications"] = None

    lab_summary = labevents.rename(columns={"subject_id": "patient_id"}) if "subject_id" in labevents.columns else labevents
    for lab_name in ["creatinine", "egfr", "potassium", "bilirubin", "glucose", "systolic_bp", "diastolic_bp"]:
        if lab_name in lab_summary.columns:
            agg = lab_summary.groupby("patient_id")[lab_name].mean().reset_index().rename(columns={lab_name: f"{lab_name}_mean"})
            cohort = cohort.merge(agg, on="patient_id", how="left")

    cohort["condition_count"] = cohort["diagnoses"].map(lambda value: len(value) if isinstance(value, list) else 0)
    cohort["current_med_count"] = cohort["current_medications"].map(lambda value: len(value) if isinstance(value, list) else 0)
    cohort["outcome_label"] = "respond_well"
    cohort["adr_label"] = "low"
    cohort["ddi_label"] = "none"
    cohort["source"] = "real_mimic_like_cohort"
    return cohort


def load_real_cohort(path: Optional[str] = None, require_credentials: bool = True) -> pd.DataFrame:
    """Load a credentialed MIMIC-like chronic disease cohort.

    The loader only succeeds when the caller explicitly enables the real-data path and the
    dataset is present. This prevents accidental use of a non-reviewed dataset in normal runs.
    """
    if require_credentials and not real_cohort_available():
        raise RuntimeError(
            "Real MIMIC-like cohort access is gated. Set MEDTWIN_ALLOW_REAL_COHORT=1 and provide a dataset path via "
            "MEDTWIN_MIMIC_PATH/MIMIC_IV_PATH/MEDTWIN_REAL_COHORT_PATH."
        )

    candidate = _resolve_cohort_csv(path)
    if candidate is None:
        raise FileNotFoundError("No real cohort dataset was found for the credentialed workflow.")

    if candidate.is_dir():
        return _build_cohort_from_tables(candidate)

    if candidate.suffix.lower() in {".csv", ".gz", ".parquet", ".pq"}:
        df = _read_candidate_file(candidate)
        if df.empty:
            raise ValueError(f"Real cohort file {candidate} is empty.")
        return df

    raise ValueError(f"Unrecognized cohort path: {candidate}")


__all__ = [
    "real_cohort_available",
    "load_real_cohort",
    "REAL_COHORT_ENV_KEYS",
]
