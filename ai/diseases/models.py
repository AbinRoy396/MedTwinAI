from dataclasses import dataclass
from typing import Dict, List, Optional
from pathlib import Path

import joblib
import numpy as np


@dataclass
class DiseasePredictionResult:
    prediction: str
    confidence: int
    explanation: str
    top_contributors: List[Dict[str, float]]
    recommendation: str


class BaseDiseaseModel:
    """Base class for loading pre-trained disease models."""
    
    def __init__(self, model_name: str, feature_names: List[str], 
                 positive_label: str = "High Risk", negative_label: str = "Low Risk",
                 positive_rec: str = "", negative_rec: str = ""):
        self.model_name = model_name
        self.feature_names = feature_names
        self.positive_label = positive_label
        self.negative_label = negative_label
        self.positive_rec = positive_rec
        self.negative_rec = negative_rec
        
        self.model = None
        self.imputer = None
        self.scaler = None
        self._load_model()
    
    def _load_model(self):
        model_path = Path(__file__).resolve().parents[1] / 'models' / f'{self.model_name}_model.joblib'
        if model_path.exists():
            data = joblib.load(model_path)
            self.model = data['model']
            self.imputer = data.get('imputer')
            self.scaler = data.get('scaler')
            if 'feature_names' in data:
                self.feature_names = data['feature_names']
        else:
            raise FileNotFoundError(f"Model not found: {model_path}")
    
    def predict(self, payload: Dict[str, float]) -> DiseasePredictionResult:
        # Validate all required features are present - NO DEFAULTS
        missing = [name for name in self.feature_names if name not in payload or payload[name] is None]
        if missing:
            raise ValueError(f"Missing required features for {self.model_name}: {missing}")
        
        features = np.array([[payload[name] for name in self.feature_names]], dtype=float)
        
        if self.imputer:
            features = self.imputer.transform(features)
        if self.scaler:
            features = self.scaler.transform(features)
        
        label = int(self.model.predict(features)[0])
        probs = self.model.predict_proba(features)[0]
        confidence = int(round(max(probs) * 100))
        
        if label == 1:
            prediction = self.positive_label
            recommendation = self.positive_rec
        else:
            prediction = self.negative_label
            recommendation = self.negative_rec
        
        contributors = []
        for index, name in enumerate(self.feature_names):
            value = float(features[0][index])
            if value != 0:
                contributors.append({"feature": name, "value": value})
        
        explanation = (
            f"The model emphasized {', '.join([item['feature'] for item in contributors[:4]])} "
            f"when forming this prediction."
        )
        
        return DiseasePredictionResult(
            prediction=prediction,
            confidence=confidence,
            explanation=explanation,
            top_contributors=contributors[:4],
            recommendation=recommendation,
        )


class HeartDiseaseModel(BaseDiseaseModel):
    def __init__(self):
        super().__init__(
            model_name='heart_disease',
            feature_names=['age', 'sex', 'cp', 'trestbps', 'chol', 'fbs', 
                          'restecg', 'thalach', 'exang', 'oldpeak', 'slope', 'ca', 'thal'],
            positive_label="High Risk",
            negative_label="Low Risk",
            positive_rec="Recommend cardiologist consultation and follow-up screening.",
            negative_rec="Maintain routine cardiovascular preventive care."
        )


class DiabetesModel(BaseDiseaseModel):
    def __init__(self):
        super().__init__(
            model_name='diabetes',
            feature_names=['pregnancies', 'glucose', 'blood_pressure', 'skin_thickness',
                          'insulin', 'bmi', 'diabetes_pedigree', 'age'],
            positive_label="High Risk",
            negative_label="Low Risk",
            positive_rec="Recommend endocrinology consultation and HbA1c testing.",
            negative_rec="Maintain routine glucose monitoring and healthy lifestyle."
        )


class CKDModel(BaseDiseaseModel):
    def __init__(self):
        super().__init__(
            model_name='ckd',
            feature_names=['age', 'bp', 'sg', 'al', 'su', 'rbc', 'pc', 'pcc', 'ba',
                          'bgr', 'bu', 'sc', 'sod', 'pot', 'hemo', 'pcv', 'wc', 'rc',
                          'htn', 'dm', 'cad', 'appet', 'pe', 'ane'],
            positive_label="High Risk",
            negative_label="Low Risk",
            positive_rec="Recommend nephrology consultation and renal function monitoring.",
            negative_rec="Maintain routine kidney health monitoring."
        )


class LiverDiseaseModel(BaseDiseaseModel):
    def __init__(self):
        super().__init__(
            model_name='liver_disease',
            feature_names=['age', 'gender', 'total_bilirubin', 'direct_bilirubin',
                          'alkaline_phosphotase', 'sgpt', 'sgot', 'total_proteins',
                          'albumin', 'ag_ratio'],
            positive_label="High Risk",
            negative_label="Low Risk",
            positive_rec="Recommend hepatology consultation and liver function monitoring.",
            negative_rec="Maintain routine liver health monitoring."
        )


class PneumoniaModel(BaseDiseaseModel):
    def __init__(self):
        super().__init__(
            model_name='pneumonia',
            feature_names=['age', 'fever', 'cough', 'shortness_of_breath', 'oxygen_saturation',
                          'chest_pain', 'smoking', 'immunocompromised', 'wbc', 'crp'],
            positive_label="High Risk",
            negative_label="Low Risk",
            positive_rec="Recommend chest X-ray and pulmonology consultation.",
            negative_rec="Monitor respiratory symptoms and maintain hygiene."
        )


class StrokeRiskModel(BaseDiseaseModel):
    def __init__(self):
        super().__init__(
            model_name='stroke',
            feature_names=['age', 'bmi', 'systolic_bp', 'smoking', 'diabetes',
                          'heart_disease', 'exercise', 'family_history',
                          'atrial_fib', 'cholesterol'],
            positive_label="High Risk",
            negative_label="Low Risk",
            positive_rec="Recommend neurology consultation and stroke prevention workup.",
            negative_rec="Maintain cardiovascular health and regular check-ups."
        )


class SepsisModel(BaseDiseaseModel):
    def __init__(self):
        super().__init__(
            model_name='sepsis',
            feature_names=['age', 'temperature', 'heart_rate', 'respiratory_rate',
                          'wbc_count', 'oxygen_saturation', 'map', 'lactate',
                          'sepsis_history', 'immunocompromised'],
            positive_label="High Risk",
            negative_label="Low Risk",
            positive_rec="URGENT: Recommend immediate sepsis protocol activation and ICU evaluation.",
            negative_rec="Monitor vital signs and infection markers."
        )