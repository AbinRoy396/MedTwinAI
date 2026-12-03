"""
ECG Analysis Model for MedTwinAI.

Uses PTB-XL dataset for multi-label ECG classification.
Supports 5 superclasses: NORM, MI, STTC, CD, HYP
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional
from pathlib import Path
import json

import numpy as np
from ai.model_artifacts import load_verified_weights
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
import wfdb
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, f1_score, classification_report
import joblib


PTBXL_SUPERCLASSES = ["NORM", "MI", "STTC", "CD", "HYP"]
PTBXL_SAMPLING_RATE = 100
ECG_LENGTH = 1000


@dataclass
class ECGAnalysisResult:
    """Result of ECG analysis."""
    predictions: Dict[str, float]
    top_predictions: List[Dict[str, float]]
    risk_level: str
    confidence: float
    explanation: str
    contributors: List[Dict[str, float]]
    recommendation: str
    model_version: str = "1.0"


class PTBXLDataset(Dataset):
    """PyTorch Dataset for PTB-XL ECG data."""
    
    def __init__(
        self,
        data_path: Path,
        labels: np.ndarray,
        sampling_rate: int = PTBXL_SAMPLING_RATE,
        transform=None,
    ):
        self.data_path = data_path
        self.labels = labels
        self.sampling_rate = sampling_rate
        self.transform = transform
        # Convert ecg_id to filename format: 1 -> '00000/00001_lr', 1820 -> '01000/01820_lr'
        self.record_names = [f"{(idx//1000)*1000:05d}/{idx:05d}_lr" for idx in labels.index]
    
    def __len__(self):
        return len(self.record_names)
    
    def __getitem__(self, idx):
        record_name = self.record_names[idx]
        record_path = self.data_path / record_name
        signal, _ = wfdb.rdsamp(str(record_path))
        
        if signal.shape[0] > ECG_LENGTH:
            signal = signal[:ECG_LENGTH]
        elif signal.shape[0] < ECG_LENGTH:
            pad_width = ECG_LENGTH - signal.shape[0]
            signal = np.pad(signal, ((0, pad_width), (0, 0)), mode='constant')
        
        signal = signal.T
        label = self.labels.iloc[idx].values.astype(np.float32)
        
        if self.transform:
            signal = self.transform(signal)
        
        return torch.FloatTensor(signal), torch.FloatTensor(label)


class ECGClassifier(nn.Module):
    """1D CNN for ECG classification."""
    
    def __init__(self, num_classes: int = 5, input_channels: int = 12):
        super().__init__()
        self.features = nn.Sequential(
            nn.Conv1d(input_channels, 64, kernel_size=15, stride=2, padding=7),
            nn.BatchNorm1d(64),
            nn.ReLU(),
            nn.MaxPool1d(kernel_size=3, stride=2, padding=1),
            
            nn.Conv1d(64, 128, kernel_size=15, stride=2, padding=7),
            nn.BatchNorm1d(128),
            nn.ReLU(),
            nn.MaxPool1d(kernel_size=3, stride=2, padding=1),
            
            nn.Conv1d(128, 256, kernel_size=15, stride=2, padding=7),
            nn.BatchNorm1d(256),
            nn.ReLU(),
            nn.AdaptiveAvgPool1d(1),
        )
        
        self.classifier = nn.Sequential(
            nn.Dropout(0.5),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(128, num_classes),
        )
    
    def forward(self, x):
        x = self.features(x)
        x = x.view(x.size(0), -1)
        x = self.classifier(x)
        return torch.sigmoid(x)
    
    def get_features(self, x):
        """Extract features before classifier for multimodal fusion."""
        x = self.features(x)
        x = x.view(x.size(0), -1)
        return x


class ECGModel:
    """ECG Analysis Model using PTB-XL."""
    
    def __init__(
        self,
        model_path: Optional[Path] = None,
        device: str = "cpu",
        threshold: float = 0.5,
    ):
        self.device = torch.device(device)
        self.threshold = threshold
        self.model = ECGClassifier(num_classes=len(PTBXL_SUPERCLASSES)).to(self.device)
        self.classes = PTBXL_SUPERCLASSES
        self.model_version = "1.0"
        
        if model_path is not None:
            self.load_model(model_path)
        else:
            self._init_weights()
    
    def _init_weights(self):
        for m in self.model.modules():
            if isinstance(m, (nn.Conv1d, nn.Linear)):
                nn.init.kaiming_normal_(m.weight, mode='fan_out', nonlinearity='relu')
                if m.bias is not None:
                    nn.init.constant_(m.bias, 0)
            elif isinstance(m, nn.BatchNorm1d):
                nn.init.constant_(m.weight, 1)
                nn.init.constant_(m.bias, 0)
    
    def load_model(self, path: Path):
        checkpoint = load_verified_weights(path, map_location=self.device)
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.threshold = checkpoint.get('threshold', self.threshold)
        self.model_version = checkpoint.get('version', self.model_version)
        self.model.eval()
    
    def save_model(self, path: Path, metadata: Dict = None):
        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save({
            'model_state_dict': self.model.state_dict(),
            'threshold': self.threshold,
            'version': self.model_version,
            'classes': self.classes,
            'metadata': metadata or {},
        }, path)
    
    def preprocess_ecg(self, ecg_data: np.ndarray) -> torch.Tensor:
        """Preprocess raw ECG signal."""
        if ecg_data.shape[1] > ECG_LENGTH:
            ecg_data = ecg_data[:, :ECG_LENGTH]
        elif ecg_data.shape[1] < ECG_LENGTH:
            pad_width = ECG_LENGTH - ecg_data.shape[1]
            ecg_data = np.pad(ecg_data, ((0, 0), (0, pad_width)), mode='constant')
        
        if ecg_data.shape[0] != 12:
            ecg_data = ecg_data.T
        
        ecg_tensor = torch.FloatTensor(ecg_data).unsqueeze(0).to(self.device)
        return ecg_tensor
    
    def predict(self, ecg_data: np.ndarray) -> ECGAnalysisResult:
        """Run inference on ECG data."""
        self.model.eval()
        with torch.no_grad():
            input_tensor = self.preprocess_ecg(ecg_data)
            outputs = self.model(input_tensor).squeeze().cpu().numpy()
        
        predictions = {cls: float(prob) for cls, prob in zip(self.classes, outputs)}
        
        sorted_preds = sorted(predictions.items(), key=lambda x: x[1], reverse=True)
        top_predictions = [{"condition": k, "probability": v} for k, v in sorted_preds[:3]]
        
        positive_preds = {k: v for k, v in predictions.items() if v > self.threshold}
        
        if not positive_preds:
            risk_level = "Low Risk"
            primary_finding = "Normal sinus rhythm"
        elif "MI" in positive_preds or "STTC" in positive_preds:
            risk_level = "High Risk"
            primary_finding = max(positive_preds, key=positive_preds.get)
        else:
            risk_level = "Moderate Risk"
            primary_finding = max(positive_preds, key=positive_preds.get)
        
        confidence = float(max(predictions.values()))
        
        contributors = [
            {"feature": k, "value": v} 
            for k, v in sorted_preds[:3]
        ]
        
        explanation = self._generate_explanation(predictions, primary_finding)
        recommendation = self._generate_recommendation(risk_level, primary_finding)
        
        return ECGAnalysisResult(
            predictions=predictions,
            top_predictions=top_predictions,
            risk_level=risk_level,
            confidence=confidence,
            explanation=explanation,
            contributors=contributors,
            recommendation=recommendation,
            model_version=self.model_version,
        )
    
    def _generate_explanation(self, predictions: Dict, primary: str) -> str:
        top_conditions = sorted(predictions.items(), key=lambda x: x[1], reverse=True)[:3]
        cond_str = ", ".join([f"{c} ({p:.1%})" for c, p in top_conditions])
        return (
            f"ECG analysis identified {primary} as the primary finding. "
            f"Top predictions: {cond_str}. "
            f"Threshold for positive detection: {self.threshold:.0%}."
        )
    
    def _generate_recommendation(self, risk_level: str, primary: str) -> str:
        recommendations = {
            "Low Risk": "Continue routine cardiac monitoring.",
            "Moderate Risk": "Recommend cardiology follow-up for further evaluation.",
            "High Risk": "Urgent cardiology consultation recommended. Consider additional testing.",
        }
        base = recommendations.get(risk_level, "Clinical correlation advised.")
        return f"{base} Primary ECG finding: {primary}."
    
    def train(
        self,
        data_path: Path,
        labels_df,
        epochs: int = 50,
        batch_size: int = 32,
        lr: float = 1e-3,
        val_split: float = 0.2,
        save_path: Optional[Path] = None,
    ) -> Dict:
        """Train the ECG model."""
        train_idx, val_idx = train_test_split(
            labels_df.index, test_size=val_split, random_state=42, stratify=labels_df
        )
        
        train_dataset = PTBXLDataset(data_path, labels_df.loc[train_idx])
        val_dataset = PTBXLDataset(data_path, labels_df.loc[val_idx])
        
        train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)
        val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False)
        
        criterion = nn.BCELoss()
        optimizer = torch.optim.AdamW(self.model.parameters(), lr=lr, weight_decay=1e-4)
        scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, patience=5, factor=0.5)
        
        history = {"train_loss": [], "val_loss": [], "val_auc": [], "val_f1": []}
        
        for epoch in range(epochs):
            self.model.train()
            train_loss = 0
            for signals, labels in train_loader:
                signals, labels = signals.to(self.device), labels.to(self.device)
                
                optimizer.zero_grad()
                outputs = self.model(signals)
                loss = criterion(outputs, labels)
                loss.backward()
                optimizer.step()
                train_loss += loss.item()
            
            val_loss, val_auc, val_f1 = self._validate(val_loader, criterion)
            
            history["train_loss"].append(train_loss / len(train_loader))
            history["val_loss"].append(val_loss)
            history["val_auc"].append(val_auc)
            history["val_f1"].append(val_f1)
            
            scheduler.step(val_loss)
            
            if epoch % 10 == 0:
                print(f"Epoch {epoch}: Train Loss={train_loss/len(train_loader):.4f}, "
                      f"Val AUC={val_auc:.4f}, Val F1={val_f1:.4f}")
        
        if save_path:
            self.save_model(save_path, {"history": history, "classes": self.classes})
        
        return history
    
    def _validate(self, loader, criterion):
        self.model.eval()
        val_loss = 0
        all_preds = []
        all_labels = []
        
        with torch.no_grad():
            for signals, labels in loader:
                signals, labels = signals.to(self.device), labels.to(self.device)
                outputs = self.model(signals)
                loss = criterion(outputs, labels)
                val_loss += loss.item()
                
                all_preds.append(outputs.cpu().numpy())
                all_labels.append(labels.cpu().numpy())
        
        all_preds = np.vstack(all_preds)
        all_labels = np.vstack(all_labels)
        
        auc_scores = []
        f1_scores = []
        for i in range(len(self.classes)):
            try:
                auc_scores.append(roc_auc_score(all_labels[:, i], all_preds[:, i]))
                f1_scores.append(f1_score(all_labels[:, i], (all_preds[:, i] > self.threshold).astype(int)))
            except ValueError:
                auc_scores.append(0.0)
                f1_scores.append(0.0)
        
        return val_loss / len(loader), np.mean(auc_scores), np.mean(f1_scores)


def load_ptbxl_data(data_path: Path) -> tuple:
    """Load PTB-XL dataset."""
    import pandas as pd
    
    labels_path = data_path / "ptbxl_database.csv"
    scp_path = data_path / "scp_statements.csv"
    
    labels_df = pd.read_csv(labels_path, index_col='ecg_id')
    scp_df = pd.read_csv(scp_path, index_col=0)
    
    def aggregate_labels(scp_codes):
        superclasses = set()
        for code in scp_codes:
            if code in scp_df.index:
                superclass = scp_df.loc[code, 'diagnostic_class']
                if pd.notna(superclass):
                    superclasses.add(superclass)
        return superclasses
    
    labels_df['scp_codes'] = labels_df['scp_codes'].apply(eval)
    labels_df['superclasses'] = labels_df['scp_codes'].apply(aggregate_labels)
    
    for cls in PTBXL_SUPERCLASSES:
        labels_df[cls] = labels_df['superclasses'].apply(lambda x: 1 if cls in x else 0)
    
    label_matrix = labels_df[PTBXL_SUPERCLASSES]
    
    # Use records100 (downloaded) instead of records500
    records100_path = data_path / "records100"
    if records100_path.exists():
        return records100_path, label_matrix
    else:
        return data_path / "records500", label_matrix