from dataclasses import dataclass
from typing import Dict, List, Optional
from pathlib import Path

from ai.model_artifacts import load_verified_joblib
from ai.research_binary_contract import checked_threshold, binary_score
import numpy as np
import pandas as pd

from ai.model_registry import get_model_metadata
from ai.served_contracts import contract, validate_adapter


@dataclass
class DiseasePredictionResult:
    prediction: str
    confidence: int
    explanation: str
    top_contributors: List[Dict[str, float]]
    recommendation: str
    decision_threshold: float | None = None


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
        validate_adapter(self.condition_id, self)

    @property
    def condition_id(self):
        return {"ckd": "chronic-kidney-disease", "stroke": "stroke-risk"}.get(
            self.model_name, self.model_name.replace("_", "-"))

    def _artifact(self):
        row = contract(self.condition_id)
        path = Path(__file__).resolve().parents[1] / "models" / get_model_metadata(self.condition_id)["artifact"]
        return load_verified_joblib(path, deployment_digest=row["sha256"])
    
    def _load_model(self):
        data = self._artifact()
        self.model = data['model']
        self.imputer = data.get('imputer')
        self.scaler = data.get('scaler')
        if data.get('feature_names') != self.feature_names:
            raise ValueError("Model feature order mismatch.")
        if any(getattr(transform, 'n_features_in_', None) != len(self.feature_names)
               for transform in (self.imputer, self.scaler) if transform is not None):
            raise ValueError("Model preprocessing width mismatch.")
    
    def _features(self, payload: Dict[str, float]):
        return self._feature_rows([payload])

    def _feature_rows(self, payloads):
        if type(payloads) is not list or not 1 <= len(payloads) <= 64:
            raise ValueError("Unsupported batch size.")
        for payload in payloads:
            if not isinstance(payload, dict) or any(
                type(payload.get(name)) not in (int, float) for name in self.feature_names
            ):
                raise ValueError("Missing or invalid model features.")
        features = np.array([[payload[name] for name in self.feature_names] for payload in payloads], dtype=float)
        if not np.isfinite(features).all():
            raise ValueError("Model inputs must be finite.")
        
        if self.imputer:
            features = self.imputer.transform(features)
        if self.scaler:
            features = self.scaler.transform(features)
        if features.shape != (len(payloads), len(self.feature_names)) or not np.isfinite(features).all():
            raise ValueError("Invalid preprocessed feature matrix.")
        return features

    def predict(self, payload: Dict[str, float]) -> DiseasePredictionResult:
        return self.predict_batch([payload])[0]

    def _probabilities(self, features):
        checked_threshold(self.model.classes_, .5)
        scores = np.asarray(self.model.predict_proba(features))
        if scores.shape != (len(features), 2):
            raise ValueError("Invalid batch output.")
        return [binary_score(scores[i:i+1]) for i in range(len(features))]

    def predict_batch(self, payloads):
        features = self._feature_rows(payloads)
        probabilities = self._probabilities(features)
        labels = np.asarray(self.model.predict(features))
        if labels.shape != (len(payloads),):
            raise ValueError("Invalid batch labels.")
        return [self._result(label, p) for label, p in zip(labels, probabilities, strict=True)]

    def explain_reference(self, payload, reference):
        """Describe the synthetic estimator's positive-class score under substitutions."""
        rows = [payload, reference] + [{**payload, name: reference[name]} for name in self.feature_names]
        p = self._probabilities(self._feature_rows(rows))
        return dict(method="single-feature reference substitution", units="positive-class score difference",
                    score=p[0], reference_score=p[1], reference=reference,
                    feature_importance={name: p[0]-value for name, value in
                                        zip(self.feature_names, p[2:], strict=True)})

    def _result(self, label, probability):
        if label not in (0, 1) or label != int(probability > .5) and probability != .5:
            raise ValueError("Inconsistent model decision.")
        confidence = int(round(max(probability, 1-probability) * 100))
        
        if label == 1:
            prediction = self.positive_label
            recommendation = self.positive_rec
        else:
            prediction = self.negative_label
            recommendation = self.negative_rec
        
        return DiseasePredictionResult(
            prediction=prediction,
            confidence=confidence,
            explanation="Feature attribution is unavailable for this demonstration model.",
            top_contributors=[],
            recommendation=recommendation,
        )


class PublicTabularModel(BaseDiseaseModel):
    def _load_model(self):
        condition = "chronic-kidney-disease" if self.model_name == "ckd" else self.model_name.replace("_", "-")
        artifact = self._artifact()
        self.model = artifact["model"]
        self.feature_names = artifact["feature_names"]
        self.reference = artifact["reference"]
        self.threshold = checked_threshold(self.model.classes_, artifact["threshold"])
        if list(self.model.feature_names_in_) != self.feature_names:
            raise ValueError(f"{condition} benchmark metadata does not match the fitted input columns.")
        if set(self.reference) != set(self.feature_names) or not all(np.isfinite(v) for v in self.reference.values()):
            raise ValueError("Invalid frozen model reference.")

    def _frame(self, rows: List[Dict[str, float]]) -> pd.DataFrame:
        if any(not isinstance(row, dict) or any(type(row.get(name)) not in (int, float) or
                not np.isfinite(row[name]) for name in self.feature_names) for row in rows):
            raise ValueError("Missing or invalid benchmark inputs.")
        frame = pd.DataFrame(rows, columns=self.feature_names)
        if self.model_name == "diabetes":
            zero_as_missing = ["glucose", "blood_pressure", "skin_thickness", "insulin", "bmi"]
            frame[zero_as_missing] = frame[zero_as_missing].replace(0, np.nan)
        return frame

    def contributions(self, payload: Dict[str, float]) -> List[Dict[str, float]]:
        # Each preprocessing branch operates on one input at a time, so changing
        # one feature to its reference isolates that feature's log-odds effect.
        rows = [payload] + [{**payload, name: self.reference[name]} for name in self.feature_names]
        scores = self.model.decision_function(self._frame(rows))
        if np.shape(scores) != (len(rows),) or not np.isfinite(scores).all():
            raise ValueError("Invalid model explanation.")
        values = [{"feature": name, "value": float(scores[0] - score)}
                  for name, score in zip(self.feature_names, scores[1:])]
        return sorted(values, key=lambda item: abs(item["value"]), reverse=True)

    def explain_reference(self, payload, reference=None):
        if reference is not None:
            raise ValueError("Only the frozen model reference is supported.")
        checked_threshold(self.model.classes_, self.threshold)
        score = binary_score(self.model.predict_proba(self._frame([payload])))
        return dict(score=score, threshold=self.threshold, reference=dict(self.reference),
                    feature_importance={item["feature"]: item["value"] for item in self.contributions(payload)})

    def predict(self, payload: Dict[str, float]) -> DiseasePredictionResult:
        if any(payload.get(name) is None for name in self.feature_names):
            raise ValueError("Required benchmark inputs are missing.")
        if not np.isfinite([float(payload[name]) for name in self.feature_names]).all():
            raise ValueError("Model inputs must be finite.")
        checked_threshold(self.model.classes_, self.threshold)
        probability = binary_score(self.model.predict_proba(self._frame([payload])))
        positive = probability >= self.threshold
        return DiseasePredictionResult(
            prediction=self.positive_label if positive else self.negative_label,
            confidence=round(100 * (probability if positive else 1 - probability)),
            explanation="Contributors show changes in model log-odds relative to training reference values.",
            top_contributors=self.contributions(payload)[:4],
            recommendation="Review the benchmark result in the demo workflow.",
            decision_threshold=self.threshold,
        )

    def predict_batch(self, payloads: List[Dict[str, float]]) -> List[DiseasePredictionResult]:
        """Bounded, in-memory research batch with one frame and model call per operation."""
        if type(payloads) is not list or not 1 <= len(payloads) <= 64:
            raise ValueError("Unsupported batch size.")
        for payload in payloads:
            if not isinstance(payload, dict) or any(
                type(payload.get(name)) not in (int, float) or not np.isfinite(payload[name])
                for name in self.feature_names
            ):
                raise ValueError("Missing or invalid benchmark inputs.")
        checked_threshold(self.model.classes_, self.threshold)
        scores = np.asarray(self.model.predict_proba(self._frame(payloads)))
        if scores.shape != (len(payloads), 2):
            raise ValueError("Invalid batch output.")
        probabilities = [binary_score(scores[i:i+1]) for i in range(len(payloads))]
        perturbations = [row for payload in payloads
                         for row in ([payload] + [{**payload, name: self.reference[name]}
                                                 for name in self.feature_names])]
        logits = np.asarray(self.model.decision_function(self._frame(perturbations)))
        width = len(self.feature_names)+1
        if logits.shape != (len(payloads)*width,) or not np.isfinite(logits).all():
            raise ValueError("Invalid batch explanations.")
        results = []
        for p, values in zip(probabilities, logits.reshape(len(payloads), width), strict=True):
            positive = p >= self.threshold
            contributions = [{"feature": name, "value": float(values[0]-value)}
                             for name, value in zip(self.feature_names, values[1:], strict=True)]
            results.append(DiseasePredictionResult(
                prediction=self.positive_label if positive else self.negative_label,
                confidence=round(100 * (p if positive else 1-p)),
                explanation="Contributors show changes in model log-odds relative to training reference values.",
                top_contributors=sorted(contributions, key=lambda x: abs(x["value"]), reverse=True)[:4],
                recommendation="Review the benchmark result in the demo workflow.",
                decision_threshold=self.threshold))
        return results


class HeartDiseaseModel(PublicTabularModel):
    def __init__(self):
        super().__init__("heart_disease", [])


class DiabetesModel(PublicTabularModel):
    def __init__(self):
        super().__init__("diabetes", [])


class CKDModel(PublicTabularModel):
    def __init__(self):
        super().__init__("ckd", [])


class LiverDiseaseModel(PublicTabularModel):
    def __init__(self):
        super().__init__("liver_disease", [])


class PneumoniaModel(BaseDiseaseModel):
    def __init__(self):
        super().__init__("pneumonia", ["pixels"])

    def _load_model(self):
        artifact = self._artifact()
        self.model = artifact["model"]
        self.threshold = checked_threshold(self.model.classes_, artifact["threshold"])
        if self.model.n_features_in_ != 784:
            raise ValueError("Model feature width mismatch.")

    @staticmethod
    def _pixels(payload):
        if not isinstance(payload, dict) or not isinstance(payload.get("pixels"), (list, tuple)) or any(
                type(value) not in (int, float) for value in payload["pixels"]):
            raise ValueError("Invalid image input.")
        values = np.asarray(payload["pixels"])
        if values.shape != (784,) or values.dtype.kind not in "iuf" or not np.all((values >= 0) & (values <= 255)):
            raise ValueError("Invalid image input.")
        return values.astype(float).reshape(1, 784) / 255

    def predict(self, payload):
        return self.predict_batch([payload])[0]

    def predict_batch(self, payloads):
        if type(payloads) is not list or not 1 <= len(payloads) <= 64:
            raise ValueError("Unsupported batch size.")
        checked_threshold(self.model.classes_, self.threshold)
        scores = np.asarray(self.model.predict_proba(np.vstack([self._pixels(row) for row in payloads])))
        if scores.shape != (len(payloads), 2):
            raise ValueError("Invalid batch output.")
        return [self._image_result(binary_score(scores[i:i+1])) for i in range(len(payloads))]

    def _image_result(self, probability):
        positive = probability >= self.threshold
        return DiseasePredictionResult(
            prediction="Pneumonia pattern" if positive else "Normal pattern",
            confidence=round(100 * (probability if positive else 1 - probability)),
            explanation="Classification of a 28 × 28 grayscale image using the pediatric PneumoniaMNIST benchmark.",
            top_contributors=[],
            recommendation="Review the benchmark result in the demo workflow.",
            decision_threshold=self.threshold,
        )

    def explain_pixels(self, pixels):
        from ai.pixel_attribution import explain_image
        return explain_image(self, pixels)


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
