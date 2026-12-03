#!/usr/bin/env python
"""
Evaluation script for MedTwinAI models.

Comprehensive evaluation with metrics, calibration, and explainability.
"""

import argparse
from pathlib import Path
import json

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import (
    roc_auc_score, f1_score, accuracy_score, precision_score, recall_score,
    confusion_matrix, classification_report, roc_curve, auc,
    calibration_curve, brier_score_loss
)
from sklearn.calibration import CalibratedClassifierCV
import matplotlib.pyplot as plt
import seaborn as sns

from ai.imaging.ecg.ecg_model import ECGModel, load_ptbxl_data
from ai.imaging.chest_xray.chest_xray_model import ChestXrayModel, load_chexpert_data
from ai.imaging.multimodal.fusion_model import MultimodalFusionModel
from ai.imaging.explainability.explainer import ModelExplainer
from ai.model_artifacts import load_verified_joblib


def evaluate_ecg_model(model_path: Path, data_dir: Path, output_dir: Path):
    """Evaluate ECG model on PTB-XL test set."""
    print("Evaluating ECG model...")
    
    records_path, labels = load_ptbxl_data(data_dir / "ptbxl")
    
    model = ECGModel(model_path=model_path)
    
    from torch.utils.data import DataLoader
    from ai.imaging.ecg.ecg_model import PTBXLDataset
    
    dataset = PTBXLDataset(records_path, labels)
    loader = DataLoader(dataset, batch_size=32, shuffle=False)
    
    all_preds = []
    all_labels = []
    
    model.model.eval()
    with torch.no_grad():
        for signals, lbls in loader:
            signals = signals.to(model.device)
            outputs = model.model(signals)
            all_preds.append(outputs.cpu().numpy())
            all_labels.append(lbls.numpy())
    
    all_preds = np.vstack(all_preds)
    all_labels = np.vstack(all_labels)
    
    results = {}
    for i, cls in enumerate(model.classes):
        y_true = all_labels[:, i]
        y_pred = all_preds[:, i]
        y_pred_binary = (y_pred > 0.5).astype(int)
        
        results[cls] = {
            "auc": float(roc_auc_score(y_true, y_pred)) if len(np.unique(y_true)) > 1 else 0.0,
            "f1": float(f1_score(y_true, y_pred_binary)),
            "precision": float(precision_score(y_true, y_pred_binary, zero_division=0)),
            "recall": float(recall_score(y_true, y_pred_binary, zero_division=0)),
            "accuracy": float(accuracy_score(y_true, y_pred_binary)),
            "brier_score": float(brier_score_loss(y_true, y_pred)),
        }
    
    macro_auc = np.mean([r["auc"] for r in results.values()])
    macro_f1 = np.mean([r["f1"] for r in results.values()])
    
    results["macro"] = {"auc": macro_auc, "f1": macro_f1}
    
    output_dir.mkdir(parents=True, exist_ok=True)
    with open(output_dir / "ecg_evaluation.json", "w") as f:
        json.dump(results, f, indent=2)
    
    plot_calibration_curves(all_labels, all_preds, model.classes, output_dir / "ecg_calibration.png")
    plot_roc_curves(all_labels, all_preds, model.classes, output_dir / "ecg_roc.png")
    plot_confusion_matrices(all_labels, (all_preds > 0.5).astype(int), model.classes, output_dir / "ecg_cm.png")
    
    print(f"ECG Evaluation - Macro AUC: {macro_auc:.4f}, Macro F1: {macro_f1:.4f}")
    return results


def evaluate_cxr_model(model_path: Path, data_dir: Path, output_dir: Path):
    """Evaluate Chest X-ray model on CheXpert test set."""
    print("Evaluating Chest X-ray model...")
    
    csv_path = data_dir / "chexpert" / "valid.csv"
    if not csv_path.exists():
        csv_path = data_dir / "chexpert" / "train.csv"
    
    labels_df = pd.read_csv(csv_path)
    labels_df['Path'] = labels_df['Path'].str.replace('CheXpert-v1.0/', '', regex=False)
    
    from ai.imaging.chest_xray.chest_xray_model import CheXpertDataset
    from torch.utils.data import DataLoader
    from torchvision import transforms
    
    transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    
    dataset = CheXpertDataset(data_dir / "chexpert", labels_df, transform)
    loader = DataLoader(dataset, batch_size=16, shuffle=False)
    
    model = ChestXrayModel(model_path=model_path)
    
    all_preds = []
    all_labels = []
    
    model.model.eval()
    with torch.no_grad():
        for images, lbls in loader:
            images = images.to(model.device)
            outputs = model.model(images)
            all_preds.append(outputs.cpu().numpy())
            all_labels.append(lbls.numpy())
    
    all_preds = np.vstack(all_preds)
    all_labels = np.vstack(all_labels)
    
    results = {}
    for i, cls in enumerate(model.target_classes):
        y_true = all_labels[:, i]
        y_pred = all_preds[:, i]
        y_pred_binary = (y_pred > 0.5).astype(int)
        
        results[cls] = {
            "auc": float(roc_auc_score(y_true, y_pred)) if len(np.unique(y_true)) > 1 else 0.0,
            "f1": float(f1_score(y_true, y_pred_binary)),
            "precision": float(precision_score(y_true, y_pred_binary, zero_division=0)),
            "recall": float(recall_score(y_true, y_pred_binary, zero_division=0)),
            "accuracy": float(accuracy_score(y_true, y_pred_binary)),
            "brier_score": float(brier_score_loss(y_true, y_pred)),
        }
    
    macro_auc = np.mean([r["auc"] for r in results.values()])
    macro_f1 = np.mean([r["f1"] for r in results.values()])
    
    results["macro"] = {"auc": macro_auc, "f1": macro_f1}
    
    output_dir.mkdir(parents=True, exist_ok=True)
    with open(output_dir / "cxr_evaluation.json", "w") as f:
        json.dump(results, f, indent=2)
    
    plot_calibration_curves(all_labels, all_preds, model.target_classes, output_dir / "cxr_calibration.png")
    plot_roc_curves(all_labels, all_preds, model.target_classes, output_dir / "cxr_roc.png")
    plot_confusion_matrices(all_labels, (all_preds > 0.5).astype(int), model.target_classes, output_dir / "cxr_cm.png")
    
    print(f"CXR Evaluation - Macro AUC: {macro_auc:.4f}, Macro F1: {macro_f1:.4f}")
    return results


def evaluate_fusion_model(model_path: Path, data_dir: Path, output_dir: Path):
    """Evaluate multimodal fusion model."""
    print("Evaluating multimodal fusion model...")
    
    tabular_path = data_dir / "tabular" / "heart_disease_test.csv"
    if not tabular_path.exists():
        tabular_path = data_dir / "tabular" / "heart_disease.csv"
    
    df = pd.read_csv(tabular_path)
    feature_cols = [c for c in df.columns if c != 'target']
    X = df[feature_cols].values
    y = df['target'].values
    
    model_data = load_verified_joblib(model_path)
    model = model_data['model']
    scaler = model_data.get('scaler')
    
    if scaler:
        X = scaler.transform(X)
    
    y_pred = model.predict(X)
    y_proba = model.predict_proba(X)[:, 1]
    
    results = {
        "accuracy": float(accuracy_score(y, y_pred)),
        "f1": float(f1_score(y, y_pred)),
        "precision": float(precision_score(y, y_pred)),
        "recall": float(recall_score(y, y_pred)),
        "auc": float(roc_auc_score(y, y_proba)),
        "brier_score": float(brier_score_loss(y, y_proba)),
    }
    
    output_dir.mkdir(parents=True, exist_ok=True)
    with open(output_dir / "fusion_evaluation.json", "w") as f:
        json.dump(results, f, indent=2)
    
    plot_calibration_curves(y.reshape(-1, 1), y_proba.reshape(-1, 1), ["risk"], output_dir / "fusion_calibration.png")
    plot_roc_curves(y.reshape(-1, 1), y_proba.reshape(-1, 1), ["risk"], output_dir / "fusion_roc.png")
    plot_confusion_matrices(y.reshape(-1, 1), y_pred.reshape(-1, 1), ["risk"], output_dir / "fusion_cm.png")
    
    print(f"Fusion Evaluation - AUC: {results['auc']:.4f}, F1: {results['f1']:.4f}")
    return results


def plot_calibration_curves(y_true, y_pred, class_names, save_path):
    """Plot calibration curves for all classes."""
    n_classes = len(class_names)
    fig, axes = plt.subplots(1, min(n_classes, 5), figsize=(5*min(n_classes, 5), 4))
    if n_classes == 1:
        axes = [axes]
    
    for i, (ax, cls) in enumerate(zip(axes, class_names[:5])):
        if len(np.unique(y_true[:, i])) > 1:
            prob_true, prob_pred = calibration_curve(y_true[:, i], y_pred[:, i], n_bins=10)
            ax.plot(prob_pred, prob_true, 's-', label=cls)
            ax.plot([0, 1], [0, 1], 'k--', label='Perfectly calibrated')
            ax.set_xlabel('Mean Predicted Probability')
            ax.set_ylabel('Fraction of Positives')
            ax.set_title(f'Calibration: {cls}')
            ax.legend()
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=150)
    plt.close()


def plot_roc_curves(y_true, y_pred, class_names, save_path):
    """Plot ROC curves for all classes."""
    plt.figure(figsize=(8, 6))
    
    for i, cls in enumerate(class_names):
        if len(np.unique(y_true[:, i])) > 1:
            fpr, tpr, _ = roc_curve(y_true[:, i], y_pred[:, i])
            roc_auc = auc(fpr, tpr)
            plt.plot(fpr, tpr, label=f'{cls} (AUC = {roc_auc:.2f})')
    
    plt.plot([0, 1], [0, 1], 'k--')
    plt.xlim([0.0, 1.0])
    plt.ylim([0.0, 1.05])
    plt.xlabel('False Positive Rate')
    plt.ylabel('True Positive Rate')
    plt.title('ROC Curves')
    plt.legend(loc="lower right")
    plt.tight_layout()
    plt.savefig(save_path, dpi=150)
    plt.close()


def plot_confusion_matrices(y_true, y_pred, class_names, save_path):
    """Plot confusion matrices for all classes."""
    n_classes = min(len(class_names), 6)
    fig, axes = plt.subplots(2, 3, figsize=(12, 8))
    axes = axes.flatten()
    
    for i, (ax, cls) in enumerate(zip(axes, class_names[:6])):
        cm = confusion_matrix(y_true[:, i], y_pred[:, i])
        sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', ax=ax)
        ax.set_title(f'{cls}')
        ax.set_xlabel('Predicted')
        ax.set_ylabel('True')
    
    for j in range(i+1, 6):
        axes[j].set_visible(False)
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=150)
    plt.close()


def generate_explanations(model_path: Path, data_dir: Path, output_dir: Path, n_samples: int = 10):
    """Generate SHAP explanations for model predictions."""
    print("Generating explanations...")
    
    tabular_path = data_dir / "tabular" / "heart_disease.csv"
    if not tabular_path.exists():
        return
    
    df = pd.read_csv(tabular_path)
    feature_cols = [c for c in df.columns if c != 'target']
    X = df[feature_cols].values[:n_samples]
    
    model_data = load_verified_joblib(model_path)
    model = model_data['model']
    
    explainer = ModelExplainer(
        model=model,
        feature_names=feature_cols,
        model_type="tabular",
        background_data=X,
    )
    
    explanations = []
    for i in range(min(n_samples, len(X))):
        result = explainer.explain_instance(X[i], method="shap")
        explanations.append({
            "sample_index": i,
            "feature_importance": result.feature_importance,
            "method": result.method,
        })
    
    output_dir.mkdir(parents=True, exist_ok=True)
    with open(output_dir / "explanations.json", "w") as f:
        json.dump(explanations, f, indent=2)
    
    print(f"Generated {len(explanations)} explanations")


def main():
    parser = argparse.ArgumentParser(description="Evaluate MedTwinAI models")
    parser.add_argument("--model", choices=["ecg", "cxr", "fusion", "all"], default="all")
    parser.add_argument("--model-dir", default="ai/models", help="Directory containing trained models")
    parser.add_argument("--data-dir", default="ai/data/raw", help="Directory containing test data")
    parser.add_argument("--output-dir", default="ai/evaluation", help="Output directory for results")
    parser.add_argument("--explain", action="store_true", help="Generate SHAP explanations")
    
    args = parser.parse_args()
    
    Path(args.output_dir).mkdir(parents=True, exist_ok=True)
    
    all_results = {}
    
    if args.model in ["ecg", "all"]:
        ecg_model_path = Path(args.model_dir) / "ecg_model.pt"
        if ecg_model_path.exists():
            all_results["ecg"] = evaluate_ecg_model(ecg_model_path, Path(args.data_dir), Path(args.output_dir))
        else:
            print(f"ECG model not found at {ecg_model_path}")
    
    if args.model in ["cxr", "all"]:
        cxr_model_path = Path(args.model_dir) / "cxr_model.pt"
        if cxr_model_path.exists():
            all_results["cxr"] = evaluate_cxr_model(cxr_model_path, Path(args.data_dir), Path(args.output_dir))
        else:
            print(f"CXR model not found at {cxr_model_path}")
    
    if args.model in ["fusion", "all"]:
        fusion_model_path = Path(args.model_dir) / "fusion_model.joblib"
        if fusion_model_path.exists():
            all_results["fusion"] = evaluate_fusion_model(fusion_model_path, Path(args.data_dir), Path(args.output_dir))
        else:
            print(f"Fusion model not found at {fusion_model_path}")
    
    if args.explain:
        fusion_model_path = Path(args.model_dir) / "fusion_model.joblib"
        if fusion_model_path.exists():
            generate_explanations(fusion_model_path, Path(args.data_dir), Path(args.output_dir))
    
    with open(Path(args.output_dir) / "all_results.json", "w") as f:
        json.dump(all_results, f, indent=2)
    
    print(f"All results saved to {args.output_dir}/")


if __name__ == "__main__":
    main()