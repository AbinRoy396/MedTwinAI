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


class DiabetesModel:
    def __init__(self):
        self.feature_names = [
            "glucose",
            "bmi",
            "age",
            "blood_pressure",
            "insulin",
            "pregnancies",
        ]
        self.model = None
        self._train()

    def _train(self):
        X = np.array([
            [148, 33.6, 50, 72, 0, 6],
            [85, 26.6, 31, 66, 0, 1],
            [183, 23.3, 32, 64, 0, 8],
            [89, 28.1, 21, 66, 94, 1],
            [137, 43.1, 33, 40, 168, 0],
            [116, 25.6, 30, 0, 0, 3],
            [78, 27.6, 26, 50, 88, 2],
            [115, 35.3, 29, 70, 0, 4],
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
            recommendation = "Recommend clinician review and diabetes screening."
        else:
            prediction = "Low Risk"
            recommendation = "Maintain routine monitoring."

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
