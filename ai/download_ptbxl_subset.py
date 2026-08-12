#!/usr/bin/env python3
"""
Download PTB-XL records100 subset (100Hz, smaller files).
Downloads ~2000 records for quick training.
"""

import pandas as pd
import os
from pathlib import Path
import subprocess
import concurrent.futures
from tqdm import tqdm

# Configuration
BASE_URL = "https://physionet.org/files/ptb-xl/1.0.3"
DATA_DIR = Path("ai/data/raw/ptbxl")
RECORDS_DIR = DATA_DIR / "records100"
MAX_RECORDS = 2000  # Download this many records
MAX_WORKERS = 8     # Parallel downloads

def get_record_list(limit=MAX_RECORDS):
    """Get list of record filenames from PTB-XL database."""
    df = pd.read_csv(DATA_DIR / "ptbxl_database.csv")
    
    # Use records100 version (lower sampling rate, smaller)
    # Convert records500 paths to records100, and _hr to _lr
    df['filename_100'] = df['filename_hr'].str.replace('records500', 'records100').str.replace('_hr', '_lr')
    
    # Take first N records (balanced across folds)
    folds = df['strat_fold'].unique()
    records_per_fold = limit // len(folds)
    
    selected = []
    for fold in sorted(folds):
        fold_df = df[df['strat_fold'] == fold].head(records_per_fold)
        selected.extend(fold_df['filename_100'].tolist())
    
    return selected[:limit]

def download_record(record_path):
    """Download a single record (both .dat and .hea files)."""
    RECORDS_DIR.mkdir(parents=True, exist_ok=True)
    
    # Extract the subdirectory and filename
    # e.g., "records100/00000/00001_lr" -> subdir="00000", base="00001_lr"
    parts = record_path.split('/')
    if len(parts) != 3:
        return False, f"Invalid path format: {record_path}"
    
    subdir = parts[1]
    base_name = parts[2]
    
    local_subdir = RECORDS_DIR / subdir
    local_subdir.mkdir(parents=True, exist_ok=True)
    
    success = True
    errors = []
    
    for ext in ['.dat', '.hea']:
        url = f"{BASE_URL}/{record_path}{ext}"
        local_file = local_subdir / f"{base_name}{ext}"
        
        if local_file.exists() and local_file.stat().st_size > 0:
            continue  # Already downloaded
        
        try:
            result = subprocess.run(
                ['wget', '-q', '-O', str(local_file), url],
                timeout=30,
                capture_output=True
            )
            if result.returncode != 0 or not local_file.exists() or local_file.stat().st_size == 0:
                success = False
                errors.append(f"{ext}: wget failed")
                if local_file.exists():
                    local_file.unlink()
        except subprocess.TimeoutExpired:
            success = False
            errors.append(f"{ext}: timeout")
            if local_file.exists():
                local_file.unlink()
        except Exception as e:
            success = False
            errors.append(f"{ext}: {e}")
    
    return success, "; ".join(errors) if errors else "OK"

def main():
    print(f"PTB-XL Subset Downloader")
    print(f"Target: {MAX_RECORDS} records from {BASE_URL}")
    print(f"Output: {RECORDS_DIR}")
    print()
    
    records = get_record_list(MAX_RECORDS)
    print(f"Selected {len(records)} records")
    
    # Download with progress bar
    downloaded = 0
    failed = 0
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(download_record, r): r for r in records}
        
        for future in tqdm(concurrent.futures.as_completed(futures), total=len(records), desc="Downloading"):
            record = futures[future]
            try:
                success, msg = future.result()
                if success:
                    downloaded += 1
                else:
                    failed += 1
                    tqdm.write(f"Failed: {record} - {msg}")
            except Exception as e:
                failed += 1
                tqdm.write(f"Error: {record} - {e}")
    
    print(f"\nDone! Downloaded: {downloaded}, Failed: {failed}")
    
    # Verify
    dat_files = list(RECORDS_DIR.rglob("*.dat"))
    hea_files = list(RECORDS_DIR.rglob("*.hea"))
    print(f"Total .dat files: {len(dat_files)}")
    print(f"Total .hea files: {len(hea_files)}")

if __name__ == "__main__":
    main()