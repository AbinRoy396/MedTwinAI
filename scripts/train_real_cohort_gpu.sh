#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

if ! command -v python >/dev/null 2>&1; then
  echo "Python is required. Install Python 3.10+ before running this script."
  exit 1
fi

if [ ! -d .venv ]; then
  python -m venv .venv
fi

source .venv/bin/activate

python -m pip install --upgrade pip
python -m pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121
python -m pip install -r backend/requirements.txt

export MEDTWIN_ALLOW_REAL_COHORT=1
export MEDTWIN_MIMIC_PATH="${MEDTWIN_MIMIC_PATH:-/data/mimic-iv}"
if [ -n "${MEDTWIN_REAL_COHORT_PATH:-}" ]; then
  export MEDTWIN_REAL_COHORT_PATH
fi

if [ -n "${MIMIC_IV_PATH:-}" ]; then
  export MIMIC_IV_PATH
fi

if [ -n "${MIMIC_IV_DATA_DIR:-}" ]; then
  export MIMIC_IV_DATA_DIR
fi

if [ ! -d "$MEDTWIN_MIMIC_PATH" ] && [ -z "${MEDTWIN_REAL_COHORT_PATH:-}" ] && [ -z "${MIMIC_IV_PATH:-}" ] && [ -z "${MIMIC_IV_DATA_DIR:-}" ]; then
  echo "No real cohort path was provided."
  echo "Set MEDTWIN_MIMIC_PATH=/data/mimic-iv or MEDTWIN_REAL_COHORT_PATH=/path/to/cohort.csv before running this script."
  exit 1
fi

python -m ai.medication.train_real_cohort
