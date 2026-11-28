# Digital Twin Research Prototype

This component is complete as an end-to-end **research prototype**, not a
clinical digital twin. Its results are not diagnoses, treatment guidance, or
evidence of an intervention effect.

## What is included

- Canonical patient snapshot schema in `schema/patient_schema.yaml`
- Stable snapshot-to-feature extraction, including latest vital and laboratory values
- Dataset converter with aliases for common MIMIC/UCI-style tabular columns
- Patient-level held-out training split when `patient_id` is available
- Versioned model artifact with feature order, evaluation metrics and a research-use label
- Seeded, bounded exploratory simulations with explicit assumed changes
- A standalone FastAPI API (`/twin`, `/predict`, `/simulate`) and the richer timeline API in `backend/app/main.py`
- Unit coverage for deterministic simulation and feature ordering

## Run

```powershell
python -m digital_twin.train_twin --cohort-csv ai/data/real_cohort/train.csv
uvicorn backend.digital_twin_api:app --port 8100
pytest -q digital_twin/tests
```

To convert a tabular cohort into canonical JSONL snapshots:

```powershell
python -m digital_twin.data_mapping `
  --input-csv ai/data/raw/tabular/heart_disease.csv `
  --output-jsonl ai/data/processed/heart_disease_twins.jsonl `
  --label-required
```

The converter preserves original columns under `source_features`, maps supported
measurements into `vitals` and `labs`, and assigns `row-N` IDs when the source
does not contain a patient identifier. The bundled UCI heart-disease file is
research data only and is not a substitute for an approved clinical cohort.

The cohort must contain a binary `label` field and at least one supported
numeric feature: `age`, vital signs, or standard labs. If a `patient_id` column
is present, training uses it to prevent a patient's rows appearing in both the
training and validation splits.

## Before clinical use

An approved, de-identified cohort mapping, independent external validation,
calibrated longitudinal uncertainty, secure audited storage, access control,
privacy controls, clinical governance, and regulatory review are still
required. Do not place real patient-identifying data in the file-backed store.
