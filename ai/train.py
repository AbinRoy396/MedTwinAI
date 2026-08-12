#!/usr/bin/env python
"""
Training script for MedTwinAI medical imaging models.

Uses MLflow for experiment tracking and model versioning.
"""

import argparse
import os
from pathlib import Path
import json

import mlflow
import mlflow.pytorch
import mlflow.sklearn
import numpy as np
import torch

from ai.imaging.ecg.ecg_model import ECGModel, load_ptbxl_data
from ai.imaging.chest_xray.chest_xray_model import ChestXrayModel, load_chexpert_data
from ai.imaging.multimodal.fusion_model import MultimodalFusionModel
from ai.diseases.heart_disease import HeartDiseaseModel


def train_ecg_model(args):
    """Train ECG model on PTB-XL dataset."""
    print("Training ECG model...")
    
    data_path = Path(args.data_dir) / "ptbxl"
    if not data_path.exists():
        print(f"PTB-XL data not found at {data_path}")
        print("Please download PTB-XL dataset from https://physionet.org/content/ptb-xl/1.0.3/")
        return
    
    records_path, labels = load_ptbxl_data(data_path)
    
    mlflow.set_experiment("medtwin-ecg")
    
    with mlflow.start_run(run_name=f"ecg-{args.model_version}"):
        mlflow.log_params({
            "model_type": "ECGClassifier",
            "num_classes": 5,
            "epochs": args.epochs,
            "batch_size": args.batch_size,
            "learning_rate": args.lr,
            "sampling_rate": 100,
            "ecg_length": 1000,
        })
        
        model = ECGModel(device=args.device)
        
        history = model.train(
            data_path=records_path,
            labels_df=labels,
            epochs=args.epochs,
            batch_size=args.batch_size,
            lr=args.lr,
            save_path=Path(args.output_dir) / "ecg_model.pt",
        )
        
        mlflow.log_metrics({
            "final_train_loss": history["train_loss"][-1],
            "final_val_loss": history["val_loss"][-1],
            "final_val_auc": history["val_auc"][-1],
            "final_val_f1": history["val_f1"][-1],
        })
        
        mlflow.pytorch.log_model(model.model, "ecg_model")
        
        print(f"ECG model saved to {args.output_dir}/ecg_model.pt")
        print(f"Validation AUC: {history['val_auc'][-1]:.4f}, F1: {history['val_f1'][-1]:.4f}")


def train_cxr_model(args):
    """Train Chest X-ray model on CheXpert dataset."""
    print("Training Chest X-ray model...")
    
    data_path = Path(args.data_dir) / "chexpert"
    csv_path = data_path / "train.csv"
    
    if not csv_path.exists():
        print(f"CheXpert data not found at {data_path}")
        print("Please download CheXpert dataset from https://stanfordmlgroup.github.io/competitions/chexpert/")
        return
    
    mlflow.set_experiment("medtwin-chest-xray")
    
    with mlflow.start_run(run_name=f"cxr-{args.model_version}"):
        mlflow.log_params({
            "model_type": "ChestXrayClassifier (DenseNet121)",
            "num_classes": 7,
            "epochs": args.epochs,
            "batch_size": args.batch_size,
            "learning_rate": args.lr,
            "image_size": 224,
            "policy": "ones",
        })
        
        model = ChestXrayModel(device=args.device)
        
        history = model.train(
            data_path=data_path,
            labels_csv=csv_path,
            epochs=args.epochs,
            batch_size=args.batch_size,
            lr=args.lr,
            save_path=Path(args.output_dir) / "cxr_model.pt",
        )
        
        mlflow.log_metrics({
            "final_train_loss": history["train_loss"][-1],
            "final_val_loss": history["val_loss"][-1],
            "final_val_auc": history["val_auc"][-1],
            "final_val_f1": history["val_f1"][-1],
        })
        
        mlflow.pytorch.log_model(model.model, "cxr_model")
        
        print(f"CXR model saved to {args.output_dir}/cxr_model.pt")
        print(f"Validation AUC: {history['val_auc'][-1]:.4f}, F1: {history['val_f1'][-1]:.4f}")


def train_fusion_model(args):
    """Train multimodal fusion model."""
    print("Training multimodal fusion model...")
    
    tabular_data_path = Path(args.data_dir) / "tabular" / "heart_disease.csv"
    if not tabular_data_path.exists():
        print(f"Tabular data not found at {tabular_data_path}")
        return
    
    import pandas as pd
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler
    
    df = pd.read_csv(tabular_data_path)
    feature_cols = [c for c in df.columns if c != 'target']
    X = df[feature_cols].values
    y = df['target'].values
    
    scaler = StandardScaler()
    X = scaler.fit_transform(X)
    
    mlflow.set_experiment("medtwin-multimodal")
    
    with mlflow.start_run(run_name=f"fusion-{args.model_version}"):
        mlflow.log_params({
            "model_type": "GradientBoostingClassifier",
            "tabular_features": len(feature_cols),
            "ecg_feature_dim": 256,
            "cxr_feature_dim": 1024,
        })
        
        model = MultimodalFusionModel(
            tabular_feature_names=feature_cols.tolist(),
        )
        
        metrics = model.train(
            tabular_X=X,
            tabular_y=y,
            save_path=Path(args.output_dir) / "fusion_model.joblib",
        )
        
        mlflow.log_metrics(metrics)
        mlflow.sklearn.log_model(model.fusion_model, "fusion_model")
        
        print(f"Fusion model saved to {args.output_dir}/fusion_model.joblib")
        print(f"Metrics: {metrics}")


def train_tabular_model(args):
    """Train tabular heart disease model."""
    print("Training tabular heart disease model...")
    
    data_path = Path(args.data_dir) / "tabular" / "heart_disease.csv"
    if not data_path.exists():
        print(f"Data not found at {data_path}")
        return
    
    import pandas as pd
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
    
    df = pd.read_csv(data_path)
    feature_cols = [c for c in df.columns if c != 'target']
    X = df[feature_cols].values
    y = df['target'].values
    
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    
    scaler = StandardScaler()
    X_train = scaler.fit_transform(X_train)
    X_test = scaler.transform(X_test)
    
    mlflow.set_experiment("medtwin-tabular")
    
    with mlflow.start_run(run_name=f"tabular-{args.model_version}"):
        mlflow.log_params({
            "model_type": "RandomForestClassifier",
            "n_estimators": 100,
            "features": len(feature_cols),
        })
        
        model = RandomForestClassifier(n_estimators=100, random_state=42)
        model.fit(X_train, y_train)
        
        y_pred = model.predict(X_test)
        y_proba = model.predict_proba(X_test)[:, 1]
        
        metrics = {
            "accuracy": accuracy_score(y_test, y_pred),
            "f1": f1_score(y_test, y_pred),
            "auc": roc_auc_score(y_test, y_proba),
        }
        
        mlflow.log_metrics(metrics)
        mlflow.sklearn.log_model(model, "tabular_model")
        
        joblib.dump({
            'model': model,
            'scaler': scaler,
            'feature_names': feature_cols,
        }, Path(args.output_dir) / "tabular_model.joblib")
        
        print(f"Tabular model saved to {args.output_dir}/tabular_model.joblib")
        print(f"Metrics: {metrics}")


def main():
    parser = argparse.ArgumentParser(description="Train MedTwinAI models")
    parser.add_argument("--model", choices=["ecg", "cxr", "fusion", "tabular", "all"], default="all")
    parser.add_argument("--data-dir", default="ai/data/raw", help="Directory containing datasets")
    parser.add_argument("--output-dir", default="ai/models", help="Output directory for models")
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    parser.add_argument("--model-version", default="1.0")
    parser.add_argument("--mlflow-uri", default="file:./mlruns")
    
    args = parser.parse_args()
    
    mlflow.set_tracking_uri(args.mlflow_uri)
    
    Path(args.output_dir).mkdir(parents=True, exist_ok=True)
    
    if args.model in ["ecg", "all"]:
        train_ecg_model(args)
    
    if args.model in ["cxr", "all"]:
        train_cxr_model(args)
    
    if args.model in ["fusion", "all"]:
        train_fusion_model(args)
    
    if args.model in ["tabular", "all"]:
        train_tabular_model(args)


if __name__ == "__main__":
    main()