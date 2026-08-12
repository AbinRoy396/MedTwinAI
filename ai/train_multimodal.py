#!/usr/bin/env python3
"""
Multimodal Fusion Training for MedTwinAI.

Trains the fusion model combining:
- Tabular clinical features (from UCI Heart Disease)
- ECG features (from PTB-XL trained model)
- Chest X-ray features (from CheXpert trained model)

Uses pre-trained unimodal models as feature extractors.
"""

import argparse
from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.ensemble import GradientBoostingClassifier, HistGradientBoostingClassifier
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score, classification_report
import mlflow
import warnings
warnings.filterwarnings('ignore')

from ai.imaging.ecg.ecg_model import ECGModel, load_ptbxl_data, PTBXLDataset
from ai.imaging.chest_xray.chest_xray_model import ChestXrayModel, CheXpertDataset
from ai.imaging.multimodal.fusion_model import MultimodalFusionModel, MultimodalFusionNN
from ai.diseases.heart_disease import HeartDiseaseModel


def load_tabular_data(data_dir: Path):
    """Load and preprocess tabular heart disease data."""
    df = pd.read_csv(data_dir / "tabular" / "heart_disease.csv")
    X = df.drop('target', axis=1)
    y = df['target']
    
    # Impute missing values
    imputer = SimpleImputer(strategy='median')
    X_imputed = imputer.fit_transform(X)
    
    # Scale
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_imputed)
    
    return X_scaled, y.values, list(X.columns), imputer, scaler


def extract_ecg_features(ecg_model: ECGModel, records_path: Path, labels_df, indices: list, device: str, batch_size: int = 32):
    """Extract ECG features using pre-trained model."""
    ecg_model.model.eval()
    ecg_model.model.to(device)
    
    # Create dataset for selected indices
    subset_labels = labels_df.iloc[indices]
    dataset = PTBXLDataset(records_path, subset_labels)
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=False, num_workers=0)
    
    all_features = []
    with torch.no_grad():
        for signals, _ in loader:
            signals = signals.to(device)
            features = ecg_model.model.get_features(signals).cpu().numpy()
            all_features.append(features)
    
    if all_features:
        return np.vstack(all_features)
    else:
        return np.zeros((len(indices), 256))


def extract_cxr_features(cxr_model: ChestXrayModel, data_dir: Path, labels_df, indices: list, device: str, batch_size: int = 16):
    """Extract CXR features using pre-trained model."""
    cxr_model.model.eval()
    cxr_model.model.to(device)
    
    from torchvision import transforms
    transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    
    subset_df = labels_df.iloc[indices].reset_index(drop=True)
    dataset = CheXpertDataset(data_dir, subset_df, transform, cxr_model.target_classes, policy='ones')
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=False, num_workers=0)
    
    all_features = []
    with torch.no_grad():
        for images, _ in loader:
            images = images.to(device)
            features = cxr_model.model.get_features(images).cpu().numpy()
            all_features.append(features)
    
    if all_features:
        return np.vstack(all_features)
    else:
        return np.zeros((len(indices), 1024))


def train_fusion_gbdt(
    tabular_X, tabular_y,
    ecg_features=None, cxr_features=None,
    feature_names=None,
    val_split=0.2,
    save_path=None
):
    """Train Gradient Boosting fusion model."""
    
    n_samples = tabular_X.shape[0]
    
    if ecg_features is None:
        ecg_features = np.zeros((n_samples, 256))
    if cxr_features is None:
        cxr_features = np.zeros((n_samples, 1024))
    
    # Ensure all have same number of samples
    min_samples = min(len(tabular_X), len(ecg_features), len(cxr_features))
    tabular_X = tabular_X[:min_samples]
    tabular_y = tabular_y[:min_samples]
    ecg_features = ecg_features[:min_samples]
    cxr_features = cxr_features[:min_samples]
    
    X_combined = np.hstack([tabular_X, ecg_features, cxr_features])
    
    # Split
    X_train, X_val, y_train, y_val = train_test_split(
        X_combined, tabular_y, test_size=val_split, random_state=42, stratify=tabular_y
    )
    
    # Train HistGradientBoosting (handles missing values natively)
    model = HistGradientBoostingClassifier(
        max_depth=6,
        learning_rate=0.05,
        max_iter=300,
        early_stopping=True,
        validation_fraction=0.1,
        n_iter_no_change=20,
        random_state=42,
    )
    
    model.fit(X_train, y_train)
    
    # Evaluate
    y_pred = model.predict(X_val)
    y_proba = model.predict_proba(X_val)[:, 1]
    
    metrics = {
        "accuracy": float(accuracy_score(y_val, y_pred)),
        "f1": float(f1_score(y_val, y_pred)),
        "auc": float(roc_auc_score(y_val, y_proba)),
    }
    
    print(f"Fusion GBDT Metrics: {metrics}")
    print(classification_report(y_val, y_pred))
    
    if save_path:
        save_path = Path(save_path)
        save_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({
            'model': model,
            'tabular_feature_names': feature_names or [],
            'ecg_feature_dim': ecg_features.shape[1] if ecg_features is not None else 256,
            'cxr_feature_dim': cxr_features.shape[1] if cxr_features is not None else 1024,
            'version': '1.0-multimodal',
        }, save_path)
        print(f"Saved fusion model to {save_path}")
    
    return model, metrics


def train_fusion_nn(
    tabular_X, tabular_y,
    ecg_features=None, cxr_features=None,
    feature_names=None,
    val_split=0.2,
    epochs=50,
    batch_size=32,
    lr=1e-3,
    save_path=None
):
    """Train Neural Network fusion model."""
    
    n_samples = tabular_X.shape[0]
    tabular_dim = tabular_X.shape[1]
    ecg_dim = ecg_features.shape[1] if ecg_features is not None else 256
    cxr_dim = cxr_features.shape[1] if cxr_features is not None else 1024
    
    if ecg_features is None:
        ecg_features = np.zeros((n_samples, ecg_dim))
    if cxr_features is None:
        cxr_features = np.zeros((n_samples, cxr_dim))
    
    min_samples = min(len(tabular_X), len(ecg_features), len(cxr_features))
    tabular_X = tabular_X[:min_samples]
    tabular_y = tabular_y[:min_samples]
    ecg_features = ecg_features[:min_samples]
    cxr_features = cxr_features[:min_samples]
    
    # Split
    indices = np.arange(min_samples)
    train_idx, val_idx = train_test_split(indices, test_size=val_split, random_state=42, stratify=tabular_y)
    
    X_tab_train, X_tab_val = tabular_X[train_idx], tabular_X[val_idx]
    X_ecg_train, X_ecg_val = ecg_features[train_idx], ecg_features[val_idx]
    X_cxr_train, X_cxr_val = cxr_features[train_idx], cxr_features[val_idx]
    y_train, y_val = tabular_y[train_idx], tabular_y[val_idx]
    
    # Create model
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    model = MultimodalFusionNN(
        tabular_dim=tabular_dim,
        ecg_dim=ecg_dim,
        cxr_dim=cxr_dim,
        hidden_dims=[512, 256, 128],
        num_classes=1,
        dropout=0.3,
    ).to(device)
    
    criterion = nn.BCELoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, patience=10, factor=0.5)
    
    # Data loaders
    train_ds = TensorDataset(
        torch.FloatTensor(X_tab_train),
        torch.FloatTensor(X_ecg_train),
        torch.FloatTensor(X_cxr_train),
        torch.FloatTensor(y_train).unsqueeze(1)
    )
    val_ds = TensorDataset(
        torch.FloatTensor(X_tab_val),
        torch.FloatTensor(X_ecg_val),
        torch.FloatTensor(X_cxr_val),
        torch.FloatTensor(y_val).unsqueeze(1)
    )
    
    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False)
    
    best_auc = 0
    for epoch in range(epochs):
        model.train()
        train_loss = 0
        for tab, ecg, cxr, y in train_loader:
            tab, ecg, cxr, y = tab.to(device), ecg.to(device), cxr.to(device), y.to(device)
            optimizer.zero_grad()
            outputs = model(tab, ecg, cxr)
            loss = criterion(outputs, y)
            loss.backward()
            optimizer.step()
            train_loss += loss.item()
        
        model.eval()
        val_loss = 0
        all_preds = []
        all_labels = []
        with torch.no_grad():
            for tab, ecg, cxr, y in val_loader:
                tab, ecg, cxr, y = tab.to(device), ecg.to(device), cxr.to(device), y.to(device)
                outputs = model(tab, ecg, cxr)
                val_loss += criterion(outputs, y).item()
                all_preds.append(outputs.cpu().numpy())
                all_labels.append(y.cpu().numpy())
        
        all_preds = np.vstack(all_preds).flatten()
        all_labels = np.vstack(all_labels).flatten()
        
        val_auc = roc_auc_score(all_labels, all_preds)
        scheduler.step(val_loss)
        
        if val_auc > best_auc:
            best_auc = val_auc
            if save_path:
                torch.save({
                    'model_state_dict': model.state_dict(),
                    'tabular_dim': tabular_dim,
                    'ecg_dim': ecg_dim,
                    'cxr_dim': cxr_dim,
                    'feature_names': feature_names,
                    'version': '1.0-multimodal-nn',
                }, save_path)
        
        if epoch % 10 == 0:
            print(f"Epoch {epoch}: Train Loss={train_loss/len(train_loader):.4f}, Val Loss={val_loss/len(val_loader):.4f}, Val AUC={val_auc:.4f}")
    
    metrics = {"auc": float(best_auc)}
    print(f"Best Val AUC: {best_auc:.4f}")
    return model, metrics


def main():
    parser = argparse.ArgumentParser(description="Train Multimodal Fusion Model")
    parser.add_argument("--data-dir", default="ai/data/raw", help="Data directory")
    parser.add_argument("--models-dir", default="ai/models", help="Pre-trained models directory")
    parser.add_argument("--output-dir", default="ai/models", help="Output directory")
    parser.add_argument("--fusion-type", choices=["gbdt", "nn", "both"], default="gbdt")
    parser.add_argument("--mlflow-uri", default="file:./mlruns")
    parser.add_argument("--max-ecg-samples", type=int, default=1000)
    parser.add_argument("--max-cxr-samples", type=int, default=1000)
    args = parser.parse_args()
    
    mlflow.set_tracking_uri(args.mlflow_uri)
    mlflow.set_experiment("medtwin-multimodal-fusion")
    
    data_dir = Path(args.data_dir)
    models_dir = Path(args.models_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print("=" * 60)
    print("MedTwinAI Multimodal Fusion Training")
    print("=" * 60)
    
    # 1. Load tabular data
    print("\n1. Loading tabular data...")
    tabular_X, tabular_y, feature_names, imputer, scaler = load_tabular_data(data_dir)
    print(f"   Tabular: {tabular_X.shape}, Features: {len(feature_names)}")
    
    # 2. Load pre-trained ECG model
    print("\n2. Loading ECG model...")
    ecg_model_path = models_dir / "ecg_model_ptbxl.pt"
    if ecg_model_path.exists():
        ecg_model = ECGModel(model_path=ecg_model_path)
        print(f"   ECG model loaded: {ecg_model.model_version}")
        
        # Load PTB-XL data for feature extraction
        records_path, ecg_labels = load_ptbxl_data(data_dir / "ptbxl")
        
        # Filter to valid records
        import json
        with open(data_dir / "ptbxl" / "valid_ids.json", 'r') as f:
            valid_ids = json.load(f)
        ecg_labels = ecg_labels[ecg_labels.index.isin(valid_ids)]
        
        # Sample for feature extraction
        n_ecg = min(args.max_ecg_samples, len(ecg_labels))
        ecg_indices = np.random.choice(len(ecg_labels), n_ecg, replace=False)
        
        device = 'cuda' if torch.cuda.is_available() else 'cpu'
        print(f"   Extracting ECG features for {n_ecg} samples...")
        ecg_features = extract_ecg_features(ecg_model, records_path, ecg_labels, ecg_indices, device)
        print(f"   ECG features: {ecg_features.shape}")
    else:
        print("   ECG model not found, using zeros")
        ecg_features = None
        ecg_indices = None
    
    # 3. Load pre-trained CXR model
    print("\n3. Loading CXR model...")
    cxr_model_path = models_dir / "cxr_model_chexpert.pt"
    cxr_features = None
    if cxr_model_path.exists():
        try:
            cxr_model = ChestXrayModel(model_path=cxr_model_path)
            print(f"   CXR model loaded: {cxr_model.model_version}")
            
            # Load CheXpert data
            cxr_data_dir = data_dir / "chexpert" / "CheXpert-v1.0"
            if cxr_data_dir.exists():
                train_df = pd.read_csv(cxr_data_dir / "train.csv")
                train_df['Path'] = train_df['Path'].str.replace('CheXpert-v1.0/', '', regex=False)
                
                n_cxr = min(args.max_cxr_samples, len(train_df))
                cxr_indices = np.random.choice(len(train_df), n_cxr, replace=False)
                
                device = 'cuda' if torch.cuda.is_available() else 'cpu'
                print(f"   Extracting CXR features for {n_cxr} samples...")
                cxr_features = extract_cxr_features(cxr_model, cxr_data_dir, train_df, cxr_indices, device)
                print(f"   CXR features: {cxr_features.shape}")
            else:
                print("   CheXpert data not found, using zeros")
        except Exception as e:
            print(f"   Failed to load CXR model: {e}")
            print("   Continuing without CXR features...")
    else:
        print("   CXR model not found, using zeros")
    
    # 4. Align sample counts
    print("\n4. Aligning multimodal data...")
    n_samples = len(tabular_X)
    if ecg_features is not None:
        n_samples = min(n_samples, len(ecg_features))
    if cxr_features is not None:
        n_samples = min(n_samples, len(cxr_features))
    
    tabular_X = tabular_X[:n_samples]
    tabular_y = tabular_y[:n_samples]
    if ecg_features is not None:
        ecg_features = ecg_features[:n_samples]
    if cxr_features is not None:
        cxr_features = cxr_features[:n_samples]
    
    print(f"   Final samples: {n_samples}")
    print(f"   Tabular: {tabular_X.shape}, ECG: {ecg_features.shape if ecg_features is not None else 'None'}, CXR: {cxr_features.shape if cxr_features is not None else 'None'}")
    
    # 5. Train fusion model
    print("\n5. Training fusion model...")
    
    with mlflow.start_run(run_name=f"fusion-{args.fusion_type}"):
        mlflow.log_params({
            "fusion_type": args.fusion_type,
            "n_samples": n_samples,
            "tabular_features": len(feature_names),
            "ecg_features": ecg_features.shape[1] if ecg_features is not None else 0,
            "cxr_features": cxr_features.shape[1] if cxr_features is not None else 0,
            "has_ecg": ecg_features is not None,
            "has_cxr": cxr_features is not None,
        })
        
        if args.fusion_type in ["gbdt", "both"]:
            print("\n   Training GBDT fusion...")
            gbdt_model, gbdt_metrics = train_fusion_gbdt(
                tabular_X, tabular_y,
                ecg_features=ecg_features,
                cxr_features=cxr_features,
                feature_names=feature_names,
                save_path=output_dir / "fusion_model_gbdt.joblib",
            )
            mlflow.log_metrics({f"gbdt_{k}": v for k, v in gbdt_metrics.items()})
            mlflow.sklearn.log_model(gbdt_model, "fusion_gbdt")
        
        if args.fusion_type in ["nn", "both"]:
            print("\n   Training NN fusion...")
            nn_model, nn_metrics = train_fusion_nn(
                tabular_X, tabular_y,
                ecg_features=ecg_features,
                cxr_features=cxr_features,
                feature_names=feature_names,
                save_path=output_dir / "fusion_model_nn.pt",
            )
            mlflow.log_metrics({f"nn_{k}": v for k, v in nn_metrics.items()})
            mlflow.pytorch.log_model(nn_model, "fusion_nn")
    
    print("\n" + "=" * 60)
    print("Multimodal fusion training complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()