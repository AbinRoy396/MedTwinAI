#!/usr/bin/env python3
"""
Test script to verify CUDA and PyTorch installation for MIMIC-IV research project.
"""

import torch
print(f"PyTorch version: {torch.__version__}")
print(f"CUDA available: {torch.cuda.is_available()}")
if torch.cuda.is_available():
    print(f"CUDA version: {torch.version.cuda}")
    print(f"Number of CUDA devices: {torch.cuda.device_count()}")
    print(f"Current CUDA device: {torch.cuda.current_device()}")
    print(f"CUDA device name: {torch.cuda.get_device_name(0)}")
else:
    print("CUDA is not available")

# Test basic tensor operations
if torch.cuda.is_available():
    x = torch.randn(3, 3).cuda()
    y = torch.randn(3, 3).cuda()
    z = x + y
    print(f"Basic CUDA tensor operation successful: {z}")
else:
    x = torch.randn(3, 3)
    y = torch.randn(3, 3)
    z = x + y
    print(f"Basic CPU tensor operation successful: {z}")