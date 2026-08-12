from dataclasses import dataclass
from typing import Dict, List

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, f1_score, classification_report


@dataclass
class DiseasePredictionResult:
    prediction: str
    confidence: int
    explanation: str
    top_contributors: List[Dict[str, float]]
    recommendation: str


class StrokeRiskModel:
    def __init__(self):
        self.feature_names = [
            "age",
            "bmi",
            "systolic_bp",
            "smoking",
            "diabetes",
            "heart_disease",
            "exercise",
            "family_history",
        ]
        self.model = None
        self._train()

    def _train(self):
        X = np.array([
            [68, 31.2, 165, 1, 1, 1, 0, 1],
            [42, 24.8, 122, 0, 0, 0, 1, 0],
            [74, 33.7, 172, 1, 1, 1, 0, 1],
            [39, 22.1, 118, 0, 0, 0, 1, 0],
            [71, 30.8, 160, 1, 1, 1, 0, 1],
            [45, 27.6, 128, 0, 0, 0, 1, 0],
            [69, 34.2, 168, 1, 1, 1, 0, 1],
            [41, 25.6, 124, 0, 0, 0, 1, 0],
        ], dtype=float)
        y = np.array([1, 0, 1, 0, 1, 0, 1, 0], dtype=int)

        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)
        self.model = RandomForestClassifier(n_estimators=100, random_state=42)
        self.model.fit(X_train, y_train)

        test_pred = self.model.predict(X_test)
        self.accuracy = accuracy_score(y_test, test_pred)
        self.f1 = f1_score(y_test, test_pred, average="weighted")
        self.report = classification_report(y_test, test_pred)

    def predict(self, payload: Dict[str, float]) -> DiseasePredictionResult:
        features = np.array([[payload.get(name, 0) for name in self.feature_names]], dtype=float)
        label = int(self.model.predict(features)[0])
        probs = self.model.predict_proba(features)[0]
        confidence = int(round(max(probs) * 100))

        if label == 1:
            prediction = "High Risk"
            recommendation = "Recommend stroke-prevention review and vascular assessment."
        else:
            prediction = "Low Risk"
            recommendation = "Maintain healthy blood pressure and lifestyle habits."

        contributors = []
        for index, name in enumerate(self.feature_names):
            value = float(features[0][index])
            if value != 0:
                contributors.append({"feature": name, "value": value})

        explanation = (
            f"The model emphasized {', '.join([item['feature'] for item in contributors[:4]])} when forming this prediction."
        )

        return DiseasePredictionResult(
            prediction=prediction,
            confidence=confidence,
            explanation=explanation,
            top_contributors=contributors[:4],
            recommendation=recommendation,
        )
