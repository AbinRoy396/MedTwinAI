@echo off
REM Real cohort training script for MIMIC-IV research project
REM This script sets up the environment and runs the training process

echo Starting real cohort training process...

REM Activate virtual environment
if exist ".venv\Scripts\activate.bat" (
    echo Activating virtual environment...
    call .venv\Scripts\activate.bat
) else (
    echo Virtual environment not found. Please ensure it's set up.
    exit /b 1
)

REM Set Python path
set PYTHONPATH=%PYTHONPATH%;.

REM Check CUDA availability
echo Checking CUDA availability...
python -c "import torch; print('CUDA available:', torch.cuda.is_available())"

if %ERRORLEVEL% NEQ 0 (
    echo CUDA is not available. Exiting.
    exit /b 1
)

REM Run the real cohort training
echo Starting real cohort training...
python scripts\train_real_cohort_gpu.py

REM Check if training completed successfully
if %ERRORLEVEL% EQU 0 (
    echo Real cohort training completed successfully!
    echo Results saved in final_results.json
) else (
    echo Real cohort training failed.
    exit /b 1
)

echo Training process finished.