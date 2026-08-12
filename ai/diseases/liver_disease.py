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


class LiverDiseaseModel:
    def __init__(self):
        self.feature_names = [
            "age",
            "bmi",
            "alcohol_use",
            "viral_hepatitis",
            "bilirubin",
            "ast",
            "alt",
            "fatty_liver",
        ]
        self.model = None
        self._train()

    def _train(self):
        X = np.array([
            [62, 31.2, 1, 0, 1.8, 92, 74, 1],
            [35, 24.8, 0, 0, 0.8, 24, 22, 0],
            [68, 33.7, 1, 1, 2.1, 110, 88, 1],
            [39, 22.1, 0, 0, 0.9, 26, 20, 0],
            [70, 30.8, 1, 1, 2.4, 118, 94, 1],
            [41, 27.6, 0, 0, 0.7, 23, 21, 0],
            [66, 34.2, 1, 0, 1.9, 101, 77, 1],
            [37, 25.6, 0, 0, 0.8, 25, 19, 0],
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
            recommendation = "Recommend liver function testing and hepatology review."
        else:
            prediction = "Low Risk"
            recommendation = "Maintain routine liver health monitoring."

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
