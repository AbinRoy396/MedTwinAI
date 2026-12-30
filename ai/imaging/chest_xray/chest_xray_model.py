"""
Chest X-ray Analysis Model for MedTwinAI.

Uses CheXpert dataset for multi-label chest X-ray classification.
Supports 14 pathologies: Atelectasis, Cardiomegaly, Consolidation, Edema,
Enlarged Cardiomediastinum, Fracture, Lung Lesion, Lung Opacity,
No Finding, Pleural Effusion, Pleural Other, Pneumonia, Pneumothorax, Support Devices
"""

from dataclasses import dataclass
from typing import Dict, List, Optional
from pathlib import Path
import json

import numpy as np
from ai.model_artifacts import load_verified_weights
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from torchvision import models, transforms
from PIL import Image
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, f1_score, classification_report
import joblib


CHEXPERT_CLASSES = [
    "Atelectasis", "Cardiomegaly", "Consolidation", "Edema",
    "Enlarged Cardiomediastinum", "Fracture", "Lung Lesion", "Lung Opacity",
    "No Finding", "Pleural Effusion", "Pleural Other", "Pneumonia",
    "Pneumothorax", "Support Devices"
]

CHEXPERT_TARGET_CLASSES = [
    "Atelectasis", "Cardiomegaly", "Consolidation", "Edema",
    "Pleural Effusion", "Pneumonia", "Pneumothorax"
]

IMAGE_SIZE = 224


@dataclass
class ChestXrayAnalysisResult:
    """Result of Chest X-ray analysis."""
    predictions: Dict[str, float]
    top_predictions: List[Dict[str, float]]
    risk_level: str
    confidence: float
    explanation: str
    contributors: List[Dict[str, float]]
    recommendation: str
    model_version: str = "1.0"


class CheXpertDataset(Dataset):
    """PyTorch Dataset for CheXpert Chest X-ray data."""
    
    def __init__(
        self,
        data_path: Path,
        labels_df: pd.DataFrame,
        transform=None,
        target_classes: List[str] = None,
        policy: str = "ones",
    ):
        self.data_path = data_path
        self.labels_df = labels_df.reset_index(drop=True)
        self.transform = transform
        self.target_classes = target_classes or CHEXPERT_TARGET_CLASSES
        self.policy = policy
    
    def __len__(self):
        return len(self.labels_df)
    
    def __getitem__(self, idx):
        row = self.labels_df.iloc[idx]
        img_path = self.data_path / row['Path']
        
        image = Image.open(img_path).convert('RGB')
        
        if self.transform:
            image = self.transform(image)
        
        labels = row[self.target_classes].values.astype(np.float32)
        
        if self.policy == "ones":
            labels = np.nan_to_num(labels, nan=0.0)
            labels = np.where(labels == -1, 1.0, labels)
        elif self.policy == "zeros":
            labels = np.nan_to_num(labels, nan=0.0)
            labels = np.where(labels == -1, 0.0, labels)
        
        return image, torch.FloatTensor(labels)


class ChestXrayClassifier(nn.Module):
    """DenseNet121 for Chest X-ray classification."""
    
    def __init__(self, num_classes: int = 7, pretrained: bool = True):
        super().__init__()
        self.backbone = models.densenet121(pretrained=pretrained)
        
        num_features = self.backbone.classifier.in_features
        self.backbone.classifier = nn.Sequential(
            nn.Dropout(0.3),
            nn.Linear(num_features, 512),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(512, num_classes),
        )
    
    def forward(self, x):
        return torch.sigmoid(self.backbone(x))
    
    def get_features(self, x):
        """Extract features before final classifier."""
        features = self.backbone.features(x)
        out = torch.relu(features, inplace=True)
        out = torch.nn.functional.adaptive_avg_pool2d(out, (1, 1))
        out = torch.flatten(out, 1)
        return out


class ChestXrayModel:
    """Chest X-ray Analysis Model using CheXpert."""
    
    def __init__(
        self,
        model_path: Optional[Path] = None,
        device: str = "cpu",
        threshold: float = 0.5,
        target_classes: List[str] = None,
    ):
        self.device = torch.device(device)
        self.threshold = threshold
        self.target_classes = target_classes or CHEXPERT_TARGET_CLASSES
        self.model = ChestXrayClassifier(num_classes=len(self.target_classes), pretrained=model_path is None).to(self.device)
        self.model_version = "1.0"
        
        self.transform = transforms.Compose([
            transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ])
        
        if model_path is not None:
            self.load_model(model_path)
        else:
            self._init_weights()
    
    def _init_weights(self):
        for m in self.model.modules():
            if isinstance(m, nn.Linear):
                nn.init.xavier_uniform_(m.weight)
                if m.bias is not None:
                    nn.init.constant_(m.bias, 0)
    
    def load_model(self, path: Path):
        checkpoint = load_verified_weights(path, map_location=self.device)
        state = checkpoint['model_state_dict']
        # Some released DenseNet checkpoints serialize the torchvision model
        # directly (`features.*`, `classifier.*`), while this runtime wraps it
        # under `backbone`. Remap only that exact namespace form and still use
        # a strict state-dict load so shape/key mismatches fail closed.
        if (state and any(key.startswith('features.') for key in state)
                and not any(key.startswith('backbone.') for key in state)):
            state = {f'backbone.{key}': value for key, value in state.items()}
        self.model.load_state_dict(state, strict=True)
        self.threshold = checkpoint.get('threshold', self.threshold)
        self.target_classes = checkpoint.get('target_classes', self.target_classes)
        self.model_version = checkpoint.get('version', self.model_version)
        self.model.eval()
    
    def save_model(self, path: Path, metadata: Dict = None):
        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save({
            'model_state_dict': self.model.state_dict(),
            'threshold': self.threshold,
            'version': self.model_version,
            'target_classes': self.target_classes,
            'metadata': metadata or {},
        }, path)
    
    def preprocess_image(self, image: Image.Image) -> torch.Tensor:
        """Preprocess chest X-ray image."""
        return self.transform(image).unsqueeze(0).to(self.device)
    
    def predict(self, image: Image.Image) -> ChestXrayAnalysisResult:
        """Run inference on chest X-ray image."""
        self.model.eval()
        with torch.no_grad():
            input_tensor = self.preprocess_image(image)
            outputs = self.model(input_tensor).squeeze().cpu().numpy()
        
        predictions = {cls: float(prob) for cls, prob in zip(self.target_classes, outputs)}
        
        sorted_preds = sorted(predictions.items(), key=lambda x: x[1], reverse=True)
        top_predictions = [{"condition": k, "probability": v} for k, v in sorted_preds[:3]]
        
        positive_preds = {k: v for k, v in predictions.items() if v > self.threshold}
        
        if not positive_preds:
            risk_level = "Low Risk"
            primary_finding = "No significant findings"
        elif any(c in positive_preds for c in ["Pneumonia", "Pneumothorax", "Edema"]):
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
        
        return ChestXrayAnalysisResult(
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
            f"Chest X-ray analysis identified {primary} as the primary finding. "
            f"Top predictions: {cond_str}. "
            f"Threshold for positive detection: {self.threshold:.0%}."
        )
    
    def _generate_recommendation(self, risk_level: str, primary: str) -> str:
        recommendations = {
            "Low Risk": "Continue routine monitoring. No acute radiographic findings.",
            "Moderate Risk": "Recommend clinical correlation and follow-up imaging as indicated.",
            "High Risk": "Urgent clinical evaluation recommended. Consider immediate intervention.",
        }
        base = recommendations.get(risk_level, "Clinical correlation advised.")
        return f"{base} Primary radiographic finding: {primary}."
    
    def train(
        self,
        data_path: Path,
        labels_csv: Path,
        epochs: int = 30,
        batch_size: int = 16,
        lr: float = 1e-4,
        val_split: float = 0.2,
        save_path: Optional[Path] = None,
        policy: str = "ones",
    ) -> Dict:
        """Train the Chest X-ray model."""
        labels_df = pd.read_csv(labels_csv)
        
        train_df, val_df = train_test_split(labels_df, test_size=val_split, random_state=42)
        
        train_dataset = CheXpertDataset(data_path, train_df, self.transform, self.target_classes, policy)
        val_dataset = CheXpertDataset(data_path, val_df, self.transform, self.target_classes, policy)
        
        train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True, num_workers=4)
        val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False, num_workers=4)
        
        criterion = nn.BCELoss()
        optimizer = torch.optim.AdamW(self.model.parameters(), lr=lr, weight_decay=1e-4)
        scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, patience=5, factor=0.5)
        
        history = {"train_loss": [], "val_loss": [], "val_auc": [], "val_f1": []}
        
        for epoch in range(epochs):
            self.model.train()
            train_loss = 0
            for images, labels in train_loader:
                images, labels = images.to(self.device), labels.to(self.device)
                
                optimizer.zero_grad()
                outputs = self.model(images)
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
            
            if epoch % 5 == 0:
                print(f"Epoch {epoch}: Train Loss={train_loss/len(train_loader):.4f}, "
                      f"Val AUC={val_auc:.4f}, Val F1={val_f1:.4f}")
        
        if save_path:
            self.save_model(save_path, {"history": history, "target_classes": self.target_classes})
        
        return history
    
    def _validate(self, loader, criterion):
        self.model.eval()
        val_loss = 0
        all_preds = []
        all_labels = []
        
        with torch.no_grad():
            for images, labels in loader:
                images, labels = images.to(self.device), labels.to(self.device)
                outputs = self.model(images)
                loss = criterion(outputs, labels)
                val_loss += loss.item()
                
                all_preds.append(outputs.cpu().numpy())
                all_labels.append(labels.cpu().numpy())
        
        all_preds = np.vstack(all_preds)
        all_labels = np.vstack(all_labels)
        
        auc_scores = []
        f1_scores = []
        for i in range(len(self.target_classes)):
            try:
                auc_scores.append(roc_auc_score(all_labels[:, i], all_preds[:, i]))
                f1_scores.append(f1_score(all_labels[:, i], (all_preds[:, i] > self.threshold).astype(int)))
            except ValueError:
                auc_scores.append(0.0)
                f1_scores.append(0.0)
        
        return val_loss / len(loader), np.mean(auc_scores), np.mean(f1_scores)


def load_chexpert_data(data_path: Path, csv_path: Path) -> pd.DataFrame:
    """Load and preprocess CheXpert dataset."""
    df = pd.read_csv(csv_path)
    
    df['Path'] = df['Path'].str.replace('CheXpert-v1.0/', '', regex=False)
    
    return df
