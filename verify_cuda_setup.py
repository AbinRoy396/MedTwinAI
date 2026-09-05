#!/usr/bin/env python3
"""
Verification script to confirm CUDA and PyTorch setup for MIMIC-IV research project.
"""

import torch
import sys

def verify_cuda_setup():
    """Verify that CUDA is properly configured."""
    
    print("=== CUDA Setup Verification ===")
    
    # Check Python version
    print(f"Python version: {sys.version}")
    
    # Check PyTorch installation
    print(f"PyTorch version: {torch.__version__}")
    
    # Check CUDA availability
    cuda_available = torch.cuda.is_available()
    print(f"CUDA available: {cuda_available}")
    
    if cuda_available:
        print(f"CUDA version: {torch.version.cuda}")
        print(f"Number of CUDA devices: {torch.cuda.device_count()}")
        
        # Get device information
        current_device = torch.cuda.current_device()
        print(f"Current CUDA device: {current_device}")
        
        device_name = torch.cuda.get_device_name(0)
        print(f"CUDA device name: {device_name}")
        
        # Test tensor operations
        print("\nTesting CUDA tensor operations...")
        x = torch.randn(3, 3).cuda()
        y = torch.randn(3, 3).cuda()
        z = x + y
        
        print("CUDA tensor addition successful!")
        print(f"Result shape: {z.shape}")
        print(f"Result device: {z.device}")
        
        return True
    else:
        print("ERROR: CUDA is not available!")
        return False

if __name__ == "__main__":
    success = verify_cuda_setup()
    if success:
        print("\n✓ CUDA setup is ready for real cohort training!")
    else:
        print("\n✗ CUDA setup needs attention before proceeding.")
        sys.exit(1)