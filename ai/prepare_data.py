#!/usr/bin/env python
"""
Dataset preparation script for MedTwinAI.

Downloads and prepares datasets for training:
- PTB-XL (ECG)
- CheXpert (Chest X-ray)
- UCI Heart Disease (tabular)
"""

import argparse
import os
from pathlib import Path
import requests
import zipfile
import tarfile
import shutil
import pandas as pd
import numpy as np
from sklearn.datasets import fetch_ucirepo


def download_ptbxl(data_dir: Path):
    """Download PTB-XL dataset."""
    print("Downloading PTB-XL dataset...")
    print("Note: PTB-XL requires manual download from PhysioNet")
    print("Visit: https://physionet.org/content/ptb-xl/1.0.3/")
    print("Download the following files to ai/data/raw/ptbxl/:")
    print("  - ptbxl_database.csv")
    print("  - scp_statements.csv")
    print("  - records500/ (or records100/) folder")
    
    ptbxl_dir = data_dir / "ptbxl"
    ptbxl_dir.mkdir(parents=True, exist_ok=True)
    
    records_dir = ptbxl_dir / "records500"
    if not records_dir.exists():
        print(f"Expected directory structure:")
        print(f"  {ptbxl_dir}/")
        print(f"    ptbxl_database.csv")
        print(f"    scp_statements.csv")
        print(f"    records500/")
        print(f"      00000/")
        print(f"        00001_hr.dat")
        print(f"        00001_hr.hea")
        print(f"        ...")
    
    return ptbxl_dir


def download_chexpert(data_dir: Path):
    """Download CheXpert dataset."""
    print("Downloading CheXpert dataset...")
    print("Note: CheXpert requires manual download from Stanford ML Group")
    print("Visit: https://stanfordmlgroup.github.io/competitions/chexpert/")
    print("Register and download the dataset, then place in ai/data/raw/chexpert/")
    
    chexpert_dir = data_dir / "chexpert"
    chexpert_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"Expected directory structure:")
    print(f"  {chexpert_dir}/")
    print(f"    train.csv")
    print(f"    valid.csv")
    print(f"    CheXpert-v1.0/")
    print(f"      train/")
    print(f"      valid/")
    
    return chexpert_dir


def prepare_uci_heart_disease(data_dir: Path):
    """Download and prepare UCI Heart Disease dataset."""
    print("Downloading UCI Heart Disease dataset...")
    
    try:
        heart_disease = fetch_ucirepo(id=45)
        
        X = heart_disease.data.features
        y = heart_disease.data.targets
        
        df = pd.concat([X, y], axis=1)
        
        if 'num' in df.columns:
            df['target'] = (df['num'] > 0).astype(int)
            df = df.drop('num', axis=1)
        
        tabular_dir = data_dir / "tabular"
        tabular_dir.mkdir(parents=True, exist_ok=True)
        
        df.to_csv(tabular_dir / "heart_disease.csv", index=False)
        
        print(f"Saved UCI Heart Disease dataset to {tabular_dir}/heart_disease.csv")
        print(f"Shape: {df.shape}, Features: {list(df.columns)}")
        print(f"Target distribution: {df['target'].value_counts().to_dict()}")
        
        return tabular_dir / "heart_disease.csv"
        
    except Exception as e:
        print(f"Error downloading UCI dataset: {e}")
        print("Creating synthetic heart disease dataset instead...")
        return create_synthetic_heart_disease(data_dir)


def create_synthetic_heart_disease(data_dir: Path):
    """Create synthetic heart disease dataset for development."""
    print("Creating synthetic heart disease dataset...")
    
    np.random.seed(42)
    n_samples = 1000
    
    data = {
        'age': np.random.normal(55, 10, n_samples).clip(30, 80).astype(int),
        'sex': np.random.binomial(1, 0.5, n_samples),
        'cp': np.random.choice([0, 1, 2, 3], n_samples, p=[0.5, 0.2, 0.2, 0.1]),
        'trestbps': np.random.normal(130, 20, n_samples).clip(90, 200).astype(int),
        'chol': np.random.normal(240, 50, n_samples).clip(120, 400).astype(int),
        'fbs': np.random.binomial(1, 0.15, n_samples),
        'restecg': np.random.choice([0, 1, 2], n_samples, p=[0.5, 0.3, 0.2]),
        'thalach': np.random.normal(150, 20, n_samples).clip(80, 220).astype(int),
        'exang': np.random.binomial(1, 0.3, n_samples),
        'oldpeak': np.random.exponential(1, n_samples).clip(0, 6),
        'slope': np.random.choice([0, 1, 2], n_samples, p=[0.4, 0.4, 0.2]),
        'ca': np.random.choice([0, 1, 2, 3], n_samples, p=[0.6, 0.2, 0.15, 0.05]),
        'thal': np.random.choice([1, 2, 3], n_samples, p=[0.05, 0.05, 0.9]),
    }
    
    risk_score = (
        (data['age'] - 30) / 50 * 0.2 +
        data['sex'] * 0.1 +
        data['cp'] / 3 * 0.15 +
        (data['trestbps'] - 90) / 110 * 0.1 +
        (data['chol'] - 120) / 280 * 0.1 +
        data['fbs'] * 0.05 +
        data['restecg'] / 2 * 0.05 +
        (220 - data['thalach']) / 140 * 0.1 +
        data['exang'] * 0.1 +
        data['oldpeak'] / 6 * 0.05 +
        data['slope'] / 2 * 0.05 +
        data['ca'] / 3 * 0.05
    )
    
    data['target'] = (risk_score + np.random.normal(0, 0.1, n_samples) > 0.5).astype(int)
    
    df = pd.DataFrame(data)
    
    tabular_dir = data_dir / "tabular"
    tabular_dir.mkdir(parents=True, exist_ok=True)
    
    df.to_csv(tabular_dir / "heart_disease.csv", index=False)
    
    print(f"Saved synthetic dataset to {tabular_dir}/heart_disease.csv")
    print(f"Shape: {df.shape}, Target distribution: {df['target'].value_counts().to_dict()}")
    
    return tabular_dir / "heart_disease.csv"


def create_synthetic_ecg_data(data_dir: Path):
    """Create synthetic ECG data for development/testing."""
    print("Creating synthetic ECG data...")
    
    ecg_dir = data_dir / "ptbxl"
    ecg_dir.mkdir(parents=True, exist_ok=True)
    
    records_dir = ecg_dir / "records500"
    records_dir.mkdir(parents=True, exist_ok=True)
    
    n_records = 100
    record_ids = []
    
    for i in range(n_records):
        record_id = f"{i:05d}"
        record_ids.append(int(record_id))
        
        signal = np.random.randn(12, 1000).astype(np.float32)
        
        t = np.linspace(0, 10, 1000)
        for lead in range(12):
            signal[lead] += 0.5 * np.sin(2 * np.pi * 1.2 * t)
            signal[lead] += 0.1 * np.sin(2 * np.pi * 12 * t)
        
        np.save(records_dir / f"{record_id}_hr.npy", signal)
    
    labels_df = pd.DataFrame({
        'ecg_id': record_ids,
        'scp_codes': [{'NORM': 100}] * n_records,
        'NORM': [1] * n_records,
        'MI': [0] * n_records,
        'STTC': [0] * n_records,
        'CD': [0] * n_records,
        'HYP': [0] * n_records,
    })
    labels_df.set_index('ecg_id', inplace=True)
    labels_df.to_csv(ecg_dir / "ptbxl_database.csv")
    
    scp_df = pd.DataFrame({
        'diagnostic_superclass': ['NORM', 'MI', 'STTC', 'CD', 'HYP']
    }, index=['NORM', 'IMI', 'ASMI', 'ILMI', 'AMI'])
    scp_df.to_csv(ecg_dir / "scp_statements.csv")
    
    print(f"Created {n_records} synthetic ECG records")
    return ecg_dir


def create_synthetic_cxr_data(data_dir: Path):
    """Create synthetic Chest X-ray data for development/testing."""
    print("Creating synthetic Chest X-ray data...")
    
    cxr_dir = data_dir / "chexpert"
    cxr_dir.mkdir(parents=True, exist_ok=True)
    
    img_dir = cxr_dir / "CheXpert-v1.0" / "train"
    img_dir.mkdir(parents=True, exist_ok=True)
    
    n_images = 100
    
    records = []
    for i in range(n_images):
        img_name = f"train/patient{i//10}/study{i%10}/image_{i}.png"
        img_path = cxr_dir / "CheXpert-v1.0" / img_name
        img_path.parent.mkdir(parents=True, exist_ok=True)
        
        img = np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8)
        from PIL import Image
        Image.fromarray(img).save(img_path)
        
        record = {
            'Path': img_name,
            'Sex': np.random.choice(['Male', 'Female']),
            'Age': np.random.randint(20, 90),
            'Frontal/Lateral': 'Frontal',
            'AP/PA': 'PA',
        }
        
        for cls in ['Atelectasis', 'Cardiomegaly', 'Consolidation', 'Edema',
                    'Pleural Effusion', 'Pneumonia', 'Pneumothorax']:
            record[cls] = np.random.choice([0, 1, -1], p=[0.7, 0.2, 0.1])
        
        records.append(record)
    
    df = pd.DataFrame(records)
    df.to_csv(cxr_dir / "train.csv", index=False)
    
    valid_df = df.sample(20, random_state=42).copy()
    valid_df['Path'] = valid_df['Path'].str.replace('train/', 'valid/')
    valid_df.to_csv(cxr_dir / "valid.csv", index=False)
    
    print(f"Created {n_images} synthetic CXR images")
    return cxr_dir


def main():
    parser = argparse.ArgumentParser(description="Prepare MedTwinAI datasets")
    parser.add_argument("--dataset", choices=["ptbxl", "chexpert", "uci", "synthetic", "all"], default="synthetic")
    parser.add_argument("--data-dir", default="ai/data/raw", help="Data directory")
    
    args = parser.parse_args()
    
    data_dir = Path(args.data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    
    if args.dataset in ["ptbxl", "all"]:
        download_ptbxl(data_dir)
    
    if args.dataset in ["chexpert", "all"]:
        download_chexpert(data_dir)
    
    if args.dataset in ["uci", "all"]:
        prepare_uci_heart_disease(data_dir)
    
    if args.dataset in ["synthetic", "all"]:
        create_synthetic_heart_disease(data_dir)
        create_synthetic_ecg_data(data_dir)
        create_synthetic_cxr_data(data_dir)
        print("\nSynthetic datasets created for development!")
        print("For production, replace with real datasets using --dataset ptbxl/chexpert/uci")


if __name__ == "__main__":
    main()