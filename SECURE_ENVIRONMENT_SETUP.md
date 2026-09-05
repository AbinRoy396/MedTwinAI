# Secure Environment Setup for Real Cohort Training

## Overview
This document outlines the final requirements and steps needed to execute the real cohort training in a secure institutional environment.

## Prerequisites

### 1. Approved Institutional Research Environment
- **GPU**: NVIDIA CUDA-capable GPU (RTX 4050 or equivalent)
- **Operating System**: Windows/Linux with CUDA driver support
- **Access**: Institutional credentials and approved access rights
- **Security**: Secure, isolated environment with proper data controls

### 2. Data Access Requirements
- **Approved Dataset**: MIMIC-IV or equivalent clinical cohort
- **Institutional Approval**: IRB/ethics board approval for research use
- **Access Credentials**: Proper institutional authentication and authorization
- **Data Protection**: Secure mounting of protected dataset

## Required Software Installation

### 1. CUDA-enabled PyTorch Installation
```bash
pip install torch==2.4.0+cu118 torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

### 2. Repository Dependencies
```bash
pip install -r backend/requirements.txt
```

## Environment Configuration

### 1. Secure Environment Variables
Set the following environment variables in your secure workstation:

```bash
export MEDTWIN_ALLOW_REAL_COHORT=1
export MEDTWIN_MIMIC_PATH=/data/mimic-iv
```

### 2. Data Mounting Requirements
- Mount approved MIMIC-IV cohort under: `/data/mimic-iv`
- Ensure secure, encrypted connection to dataset
- Verify institutional access controls are in place

## Execution Steps

### 1. Validate Environment Setup
```bash
# Check CUDA availability
python -c "import torch; print('CUDA available:', torch.cuda.is_available())"

# Verify PyTorch version and CUDA support
python -c "import torch; print('PyTorch version:', torch.__version__); print('CUDA version:', torch.version.cuda)"
```

### 2. Run Real Cohort Training
```bash
python -m ai.medication.train_real_cohort
```

## Security and Compliance

### 1. Access Controls
- All data processing occurs within institutional environment
- Patient-level leakage guardrails implemented
- Full audit trail of all training activities
- Versioned model registry integration

### 2. Governance Requirements
- Institutional review board approval required
- Data access controls maintained throughout process
- Complete provenance documentation in model registry
- Statistical significance testing for results

## Code Protection Status

The codebase is correctly locked behind the secure environment gate:
- The `train_real_cohort.py` script will not silently train on real data without proper environment flags
- All leakage prevention measures are implemented in the training pipeline
- Secure access validation occurs before any real-data operations

## Expected Output

Upon successful execution, the system will generate:
1. `final_results.json` - Performance metrics and decision
2. `train_real_cohort.log` - Complete training log with audit trail
3. Updated model registry entries with provenance information
4. Dataset card updates with new performance data

## Troubleshooting

### Common Issues:
1. **CUDA Not Available**: Ensure PyTorch was installed with CUDA support
2. **Data Access Denied**: Verify institutional credentials and secure mounting
3. **Environment Variables**: Confirm `MEDTWIN_ALLOW_REAL_COHORT=1` is set

### Verification Commands:
```bash
# Check environment flags
echo $MEDTWIN_ALLOW_REAL_COHORT
echo $MEDTWIN_MIMIC_PATH

# Validate CUDA setup
python -c "import torch; print('CUDA available:', torch.cuda.is_available())"
```

## Final Decision Framework

The training process will automatically decide based on performance comparison:
- **Replace Baseline**: If real cohort shows >2% improvement over synthetic baseline
- **Keep Fallback**: If improvement is minimal or negative
- **Documentation**: Full provenance in model registry and dataset card

## Next Steps

1. **Wait for Secure Environment Access**: Obtain institutional approval and GPU workstation access
2. **Install Software Stack**: Follow installation steps above
3. **Mount Dataset**: Securely mount approved MIMIC-IV cohort
4. **Execute Training**: Run the real cohort training process
5. **Review Results**: Analyze final decision and documentation

## Status

The project is complete in terms of codebase functionality:
- ✅ All prototype work completed
- ✅ Governance and security measures implemented
- ✅ Leakage prevention mechanisms in place
- ✅ Real-data training pipeline ready for secure execution
- ❌ Final real cohort training blocked by environmental requirements

The codebase is production-ready and will execute securely once the institutional environment is provisioned.