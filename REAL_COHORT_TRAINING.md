# Real Cohort Training Process for MIMIC-IV Research Project

This document outlines the final phase of the research project: training with real MIMIC-IV cohort data.

## Overview

The real cohort training process includes:
1. Secure mounting of institutional dataset
2. Implementation of patient-level leakage guardrails
3. Model training with calibration checks
4. Comparison against synthetic baseline
5. Results recording in model registry and dataset card

## Prerequisites

Before running the real cohort training:

1. **Ensure CUDA 11.8 support is installed** (already configured from previous steps)
2. **Verify institutional access to MIMIC-IV cohort**
3. **Mount the secure data directory** under `secure_data/mimic_iv_cohort/`
4. **Confirm all dependencies are installed**

## Running the Training

### Method 1: Using Batch Script (Windows)

```bash
# Navigate to project root
cd D:\New folder\MedTwinAI

# Run the training script
scripts\train_real_cohort_gpu.bat
```

### Method 2: Manual Execution

```bash
# Activate virtual environment
venv\Scripts\activate

# Set Python path
set PYTHONPATH=.%PYTHONPATH%

# Run training
python scripts/train_real_cohort_gpu.py
```

## Training Process Steps

1. **Environment Setup**: Verifies CUDA availability and GPU configuration
2. **Cohort Validation**: Checks institutional access to secure data
3. **Data Loading**: Loads real MIMIC-IV cohort from secure storage
4. **Leakage Guardrails**: Implements patient-level data protection measures
5. **Model Training**: Trains with calibration checks on real data
6. **Baseline Comparison**: Compares results against synthetic baseline model
7. **Results Recording**: Saves metrics and provenance information

## Expected Output

The training process will:
- Create `final_results.json` with performance metrics
- Generate `train_real_cohort.log` for detailed logging
- Show decision on whether to replace synthetic baseline or keep as fallback

## Security Considerations

1. **Data Protection**: All data processing occurs within secure institutional environment
2. **Access Control**: Only authorized personnel have access to real cohort
3. **Leakage Prevention**: Patient-level guardrails prevent temporal and identity leakage
4. **Audit Trail**: Full logging of all training activities

## Model Registry Integration

Results are automatically recorded in:
- Model registry with version tracking
- Dataset card with provenance information
- Performance metrics comparison

## Troubleshooting

### Common Issues:

1. **CUDA Not Available**: Ensure PyTorch was installed with CUDA 11.8 support
2. **Data Access Denied**: Verify institutional credentials and secure mounting
3. **Memory Errors**: Reduce batch sizes or use gradient accumulation for large datasets

### Verification Commands:

```bash
# Check CUDA availability
python -c "import torch; print('CUDA available:', torch.cuda.is_available())"

# Check PyTorch version
python -c "import torch; print('PyTorch version:', torch.__version__)"
```