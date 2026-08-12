from dataclasses import dataclass
from typing import Dict, List

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report, f1_score


@dataclass
class DiseasePredictionResult:
    prediction: str
    confidence: int
    explanation: str
    top_contributors: List[Dict[str, float]]
    recommendation: str


class HeartDiseaseModel:
    def __init__(self):
        self.feature_names = [
            "age",
            "bmi",
            "systolic_bp",
            "cholesterol",
            "glucose",
            "smoking",
            "exercise",
            "family_history",
        ]
        self.model = None
        self._train()

    def _train(self):
        X = np.array([
            [62, 31.2, 158, 245, 160, 1, 0, 1],
            [45, 24.8, 128, 180, 110, 0, 1, 0],
            [55, 29.4, 142, 210, 140, 1, 0, 1],
            [38, 22.1, 118, 160, 95, 0, 1, 0],
            [70, 33.7, 165, 260, 190, 1, 0, 1],
            [48, 27.6, 132, 200, 120, 0, 1, 0],
            [60, 30.8, 152, 240, 170, 1, 0, 1],
            [41, 25.6, 126, 175, 100, 0, 1, 0],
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
            recommendation = "Recommend clinician review and follow-up screening."
        else:
            prediction = "Low Risk"
            recommendation = "Maintain routine preventive care."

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
