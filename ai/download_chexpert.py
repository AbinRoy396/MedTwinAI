#!/usr/bin/env python3
"""
CheXpert Dataset Downloader for MedTwinAI.

Requires registration at: https://stanfordmlgroup.github.io/competitions/chexpert/

After registration:
1. Get your download link (usually a Google Drive or direct download)
2. Or use the official PhysioNet mirror if available

This script handles the download and organization.
"""

import os
import zipfile
from pathlib import Path
import pandas as pd
import requests
from tqdm import tqdm


def download_chexpert_manual(data_dir: Path, zip_path: str = None):
    """
    Organize manually downloaded CheXpert dataset.
    
    Expected structure after manual download:
    data_dir/
      CheXpert-v1.0.zip  (or extracted folder)
    """
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    
    zip_file = data_dir / "CheXpert-v1.0.zip"
    
    if zip_path and Path(zip_path).exists():
        print(f"Copying from {zip_path}...")
        import shutil
        shutil.copy2(zip_path, zip_file)
    elif zip_file.exists():
        print(f"Found existing zip: {zip_file}")
    else:
        print("=" * 60)
        print("CheXpert requires manual download!")
        print("=" * 60)
        print("1. Register at: https://stanfordmlgroup.github.io/competitions/chexpert/")
        print("2. Download 'CheXpert-v1.0.zip' (~100GB)")
        print(f"3. Place it at: {zip_file}")
        print("4. Re-run this script")
        return False
    
    # Extract
    print("Extracting...")
    with zipfile.ZipFile(zip_file, 'r') as z:
        z.extractall(data_dir)
    
    # Verify structure
    expected = [
        data_dir / "CheXpert-v1.0" / "train.csv",
        data_dir / "CheXpert-v1.0" / "valid.csv",
        data_dir / "CheXpert-v1.0" / "train",
        data_dir / "CheXpert-v1.0" / "valid",
    ]
    
    for p in expected:
        if not p.exists():
            print(f"Missing: {p}")
            return False
    
    print("CheXpert dataset ready!")
    return True


def create_synthetic_chexpert(data_dir: Path, n_samples: int = 1000):
    """Create synthetic CheXpert-like dataset for development."""
    import numpy as np
    from PIL import Image
    
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    
    # Create directory structure
    (data_dir / "CheXpert-v1.0" / "train").mkdir(parents=True, exist_ok=True)
    (data_dir / "CheXpert-v1.0" / "valid").mkdir(parents=True, exist_ok=True)
    
    classes = [
        'Atelectasis', 'Cardiomegaly', 'Consolidation', 'Edema',
        'Pleural Effusion', 'Pneumonia', 'Pneumothorax'
    ]
    
    records = []
    for i in range(n_samples):
        split = 'train' if i < int(0.8 * n_samples) else 'valid'
        patient_id = i // 10
        study_id = i % 10
        img_name = f"{split}/patient{patient_id}/study{study_id}/image_{i}.png"
        img_path = data_dir / "CheXpert-v1.0" / img_name
        img_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Generate synthetic X-ray-like image
        img = np.random.randint(50, 200, (320, 320), dtype=np.uint8)
        # Add some structure
        for _ in range(5):
            x, y = np.random.randint(50, 270, 2)
            r = np.random.randint(10, 50)
            cv2 = None
            try:
                import cv2
                cv2.circle(img, (x, y), r, np.random.randint(200, 255), -1)
            except:
                img[y-r:y+r, x-r:x+r] = np.random.randint(200, 255)
        
        # Save as 3-channel
        img_3ch = np.stack([img, img, img], axis=-1)
        Image.fromarray(img_3ch).save(img_path)
        
        record = {
            'Path': img_name,
            'Sex': np.random.choice(['Male', 'Female']),
            'Age': np.random.randint(20, 90),
            'Frontal/Lateral': 'Frontal',
            'AP/PA': 'PA',
        }
        for cls in classes:
            # Realistic prevalence
            if cls in ['Atelectasis', 'Cardiomegaly', 'Pleural Effusion']:
                record[cls] = np.random.choice([0, 1, -1], p=[0.7, 0.2, 0.1])
            else:
                record[cls] = np.random.choice([0, 1, -1], p=[0.8, 0.15, 0.05])
        records.append(record)
    
    df = pd.DataFrame(records)
    df.to_csv(data_dir / "CheXpert-v1.0" / "train.csv", index=False)
    
    valid_df = df[df['Path'].str.startswith('valid/')].copy()
    valid_df.to_csv(data_dir / "CheXpert-v1.0" / "valid.csv", index=False)
    
    train_df = df[df['Path'].str.startswith('train/')].copy()
    train_df.to_csv(data_dir / "CheXpert-v1.0" / "train.csv", index=False)
    
    print(f"Created synthetic CheXpert: {len(train_df)} train, {len(valid_df)} valid")
    return True


def verify_chexpert(data_dir: Path):
    """Verify CheXpert dataset integrity."""
    data_dir = Path(data_dir)
    
    train_csv = data_dir / "CheXpert-v1.0" / "train.csv"
    valid_csv = data_dir / "CheXpert-v1.0" / "valid.csv"
    
    if not train_csv.exists() or not valid_csv.exists():
        print("CSV files missing")
        return False
    
    train_df = pd.read_csv(train_csv)
    valid_df = pd.read_csv(valid_csv)
    
    print(f"Train: {len(train_df)} samples")
    print(f"Valid: {len(valid_df)} samples")
    print(f"Columns: {list(train_df.columns)}")
    
    # Check image files exist
    missing = 0
    for _, row in train_df.head(100).iterrows():
        img_path = data_dir / "CheXpert-v1.0" / row['Path']
        if not img_path.exists():
            missing += 1
    
    if missing > 0:
        print(f"Warning: {missing}/100 sample images missing")
    
    return True


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default="ai/data/raw/chexpert")
    parser.add_argument("--zip-path", help="Path to downloaded CheXpert-v1.0.zip")
    parser.add_argument("--synthetic", action="store_true", help="Create synthetic data for development")
    parser.add_argument("--verify", action="store_true", help="Verify existing dataset")
    args = parser.parse_args()
    
    if args.verify:
        verify_chexpert(Path(args.data_dir))
    elif args.synthetic:
        create_synthetic_chexpert(Path(args.data_dir))
    else:
        download_chexpert_manual(Path(args.data_dir), args.zip_path)